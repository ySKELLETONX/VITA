"""Rastreia a leitura de saves pelo título através da HLE XGameSave do VIctory.

Intercepta, no victory.exe (runtime próprio, com PDB), `read_result` e
`read_blobs` de victory_hle::modules::xgamesave. Na saída, percorre a tabela
de blobs {nome*, tamanho, dados*} (entradas de 24 bytes), grava uma cópia de
cada blob, arma MemoryAccessMonitor nas páginas de dados (o primeiro acesso do
título revela a rotina que consome o blob) e relê o buffer após --reread s para
ver se foi decifrado no lugar. Não altera o código do título.

Uso: lança o jogo antes e passe --pid assim que o processo existir.
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import os
import time
from collections import Counter

import frida

JS = r"""
const title = () => Process.enumerateModules().find(m => m.name.startsWith('victory-image-b99f876b74d4a77f'));
// RVAs no victory.exe (build diag de 27/11, resolvidos pelo PDB com dbghelp):
// read_result 0x1cb2e0, read_blobs 0x1ca460.
const host = Process.getModuleByName('victory.exe');
function sym(name) { return host.base.add({read_result: 0x1cb2e0, read_blobs: 0x1ca460}[name]); }
const BLOB = 24;
const watched = [];
function report(kind, out, n) {
  // Lê e envia tudo antes de proteger qualquer página (o próprio acesso dispararia o monitor).
  const entries = [];
  for (let i = 0; i < n; i++) {
    const e = out.add(i * BLOB);
    entries.push({name: e.readPointer().readCString(), size: e.add(8).readU32(), data: e.add(16).readPointer()});
  }
  for (const w of entries) {
    try {
      send({kind, name: w.name, size: w.size, data: w.data.toString(), caller: this_caller},
           w.data.readByteArray(Math.min(w.size, 1 << 20)));
      watched.push(w);
    } catch (err) { send({kind: 'read_error', name: w.name, error: String(err)}); }
  }
  const ranges = entries.filter(w => w.name !== 'Save Game Header').map(w => ({base: w.data, size: Math.max(1, Math.min(w.size, 0x10000))}));
  if (!ranges.length) return;
  try {
    MemoryAccessMonitor.enable(ranges, {
      onAccess(d) {
        const t = title(); const m = Process.findModuleByAddress(d.from);
        send({kind: 'access', name: entries.filter(w => w.name !== 'Save Game Header')[d.rangeIndex].name,
              from: d.from.toString(), mod: m ? m.name : null,
              rva: (m && t && m.name === t.name) ? '0x' + d.from.sub(t.base).toString(16) : null,
              address: d.address.toString(), op: d.operation});
      }
    });
  } catch (err) { send({kind: 'monitor_error', error: String(err)}); }
}
let this_caller = null;
const rr = sym('read_result');
Interceptor.attach(rr, {
  onEnter(a) { this.out = a[3]; this.count = a[4]; this.caller = this.returnAddress; },
  onLeave(r) {
    if (r.toInt32() < 0 || this.out.isNull() || this.count.isNull()) return;
    const t = title(); this_caller = t ? '0x' + this.caller.sub(t.base).toString(16) : this.caller.toString();
    report('read_result', this.out, this.count.readU32());
  }
});
const rb = sym('read_blobs');
Interceptor.attach(rb, {
  onEnter(a) { this.out = a[5]; this.count = a[3]; this.caller = this.returnAddress; },
  onLeave(r) {
    if (r.toInt32() < 0 || this.out.isNull() || this.count.isNull()) return;
    const t = title(); this_caller = t ? '0x' + this.caller.sub(t.base).toString(16) : this.caller.toString();
    report('read_blobs', this.out, this.count.readU32());
  }
});
rpc.exports = {
  reread() {
    try { MemoryAccessMonitor.disable(); } catch (e) {}
    return watched.map(w => ({name: w.name, data: w.data.toString(), size: w.size,
      bytes: Array.from(new Uint8Array(w.data.readByteArray(Math.min(w.size, 1 << 20))))}));
  }
};
send({kind: 'ready', read_result: rr.toString(), read_blobs: rb.toString()});
"""


def entropy(b: bytes) -> float:
    c = Counter(b)
    return -sum(v / len(b) * math.log2(v / len(b)) for v in c.values()) if b else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--seconds", type=float, default=600)
    ap.add_argument("--out", required=True, help="diretório para blobs e log")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    log = open(os.path.join(a.out, "trace.jsonl"), "a", encoding="utf-8")
    seen = []

    def on_message(msg, data):
        p = msg.get("payload") if msg["type"] == "send" else {"kind": "error", "error": msg.get("description")}
        if data and p.get("name"):
            fn = os.path.join(a.out, f"{len(seen):02d}-{p['name'].replace('~', '_')}.enc")
            open(fn, "wb").write(data); p["saved"] = fn; p["entropy"] = round(entropy(data), 3); seen.append(p)
        p["t"] = round(time.time(), 2)
        log.write(json.dumps(p, ensure_ascii=False) + "\n"); log.flush()
        print(json.dumps(p, ensure_ascii=False), flush=True)

    s = frida.attach(a.pid)
    sc = s.create_script(JS)
    sc.on("message", on_message)
    sc.load()
    t0 = time.time(); reread_count = 0; last_new = None
    try:
        while time.time() - t0 < a.seconds:
            time.sleep(1)
            if len(seen) != reread_count and last_new is None:
                last_new = time.time()
            if last_new and time.time() - last_new > 10:
                reread_count = len(seen); last_new = None
                for w in sc.exports_sync.reread():
                    b = bytes(w["bytes"])
                    fn = os.path.join(a.out, f"after-{w['name'].replace('~', '_')}.bin")
                    open(fn, "wb").write(b)
                    on_message({"type": "send", "payload": {"kind": "reread", "name": None, "blob": w["name"],
                                                            "entropy": round(entropy(b), 3), "file": fn}}, None)
                pass
    finally:
        try:
            sc.unload()
        except Exception:
            pass
        s.detach()


if __name__ == "__main__":
    main()
