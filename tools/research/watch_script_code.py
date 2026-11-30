"""Observa quem lê o bytecode dos programas de script (somente leitura).

Localiza as threads pela tabela (RVA 0x98c1840/0x98c1848), obtém
thread+0x270 -> programa, programa+0xe8 -> código e programa+0xb8 (n.º natives,
tamanho do código). Usa MemoryAccessMonitor do Frida (proteção de página, um
disparo por página) em N páginas de código de cada programa, rearmando por
--rounds ciclos, e agrupa os endereços de instrução ("from") por RVA.

Uma sessão Frida única; sem hooks inline e sem escrita.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import struct
import sys
import time

import frida

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from read_player import Game  # noqa: E402

JS = r"""
const title = Process.enumerateModules().find(m => m.name.startsWith('victory-image-b99f876b74d4a77f'));
let hits = [];
rpc.exports = {
  watch(ranges, ms) {
    return new Promise(resolve => {
      hits = [];
      MemoryAccessMonitor.enable(ranges.map(r => ({base: ptr(r[0]), size: r[1]})), {
        onAccess(d) {
          const m = Process.findModuleByAddress(d.from);
          hits.push({rva: m && m.name === title.name ? d.from.sub(title.base).toUInt32() : -1,
                     mod: m ? m.name : null, addr: d.address.toString(), range: d.rangeIndex,
                     tid: Process.getCurrentThreadId()});
        }
      });
      setTimeout(() => { MemoryAccessMonitor.disable(); resolve(hits); }, ms);
    });
  }
};
"""


def programs(g: Game):
    q = lambda a: struct.unpack("<Q", g.read(a, 8))[0]
    d = lambda a: struct.unpack("<I", g.read(a, 4))[0]
    cap, tab = d(g.base + 0x98C1840), q(g.base + 0x98C1848)
    out = {}
    for i in range(cap):
        e = g.read(tab + i * 16, 16)
        tid, = struct.unpack_from("<I", e); th, = struct.unpack_from("<Q", e, 8)
        if tid and th:
            p = q(th + 0x270)
            if p and p not in out:
                n_nat, code_len = struct.unpack("<II", g.read(p + 0xB8, 8))
                out[p] = {"hash": d(p + 0x10), "code": q(p + 0xE8), "code_len": code_len, "natives": n_nat}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--pages", type=int, default=24)
    ap.add_argument("--rounds", type=int, default=20)
    ap.add_argument("--round-ms", type=int, default=3000)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    g = Game(a.pid)
    progs = programs(g)
    ranges, labels = [], []
    for p, info in progs.items():
        start = info["code"] & ~0xFFF
        span = max(1, (info["code"] + info["code_len"] - start) // 0x1000)
        step = max(1, span // a.pages)
        for k in range(0, span, step):
            ranges.append([hex(start + k * 0x1000), 0x1000]); labels.append(hex(info["hash"]))
    print("programas:", {hex(v["hash"]): (hex(p), v["code_len"], v["natives"]) for p, v in progs.items()})
    print("páginas monitoradas:", len(ranges))
    s = frida.attach(a.pid)
    sc = s.create_script(JS.replace("victory-image-b99f876b74d4a77f", "victory-image-b99f876b74d4a77f"))
    sc.load()
    by_rva = collections.Counter(); per_prog = collections.defaultdict(collections.Counter); threads = collections.Counter()
    try:
        for r in range(a.rounds):
            hits = sc.exports_sync.watch(ranges, a.round_ms)
            for h in hits:
                key = hex(h["rva"]) if h["rva"] >= 0 else str(h["mod"])
                by_rva[key] += 1; per_prog[labels[h["range"]]][key] += 1; threads[h["tid"]] += 1
            print(f"ciclo {r + 1}: {len(hits)} acessos; mais comuns {by_rva.most_common(4)}", flush=True)
    finally:
        sc.unload(); s.detach()
    doc = {"programs": {hex(p): {k: (hex(v) if isinstance(v, int) and k in ('hash', 'code') else v) for k, v in i.items()}
                        for p, i in progs.items()},
           "by_rva": by_rva.most_common(), "per_program": {k: v.most_common(10) for k, v in per_prog.items()},
           "threads": threads.most_common(10)}
    json.dump(doc, open(a.out, "w"), indent=1)
    print(json.dumps(doc["per_program"], indent=1)); print("threads", doc["threads"])


if __name__ == "__main__":
    main()
