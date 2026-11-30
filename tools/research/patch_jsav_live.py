"""Substitui o JSAV descompactado na saida do LZ4 do titulo (nao toca no save em disco).

Build e95020b2...: 0x2220a50 = LZ4 block decode (src, dst, srcSize, dstCap).
So troca quando o resultado e identico (tamanho e conteudo) ao --original, e o
substituto tem o mesmo tamanho. Sessao Frida unica, nunca desanexada enquanto o
jogo roda. Use exclusivamente no perfil isolado. --dry-run so registra.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import time
from pathlib import Path

import frida

JS = r"""
const t = Process.enumerateModules().find(m => m.name.startsWith('victory-image-b99f876b74d4a77f'));
recv('cfg', (m, data) => {
  const dry = m.dry, n = m.size;
  const orig = Memory.alloc(n), repl = Memory.alloc(n);
  orig.writeByteArray(data.slice(0, n)); repl.writeByteArray(data.slice(n));
  const memcmp = new NativeFunction(Process.getModuleByName('ntdll.dll').getExportByName('memcmp'),
                                    'int', ['pointer', 'pointer', 'size_t']);
  Interceptor.attach(t.base.add(0x2220a50), {
    onEnter(a) { this.dst = a[1]; this.src = a[2].toUInt32(); this.cap = a[3].toUInt32(); },
    onLeave(r) {
      const ret = r.toInt32();
      if (ret < 64 || this.dst.readU32() !== 0x5641534a) return;   // "JSAV"
      const same = ret === n && memcmp(this.dst, orig, n) === 0;
      if (m.dump) send({kind: 'dump', ret: ret}, this.dst.readByteArray(ret));
      if (same && !dry) Memory.copy(this.dst, repl, n);
      send({kind: 'jsav', ret: ret, cap: this.cap, src: this.src, same: same, replaced: same && !dry});
    }
  });
  // Inicio de missao (telemetria): ecx=hash, rdx=GUID. Guarda a pilha para atribuir o script chamador.
  Interceptor.attach(t.base.add(0x1907680), {
    onEnter(a) {
      const sp = this.context.rsp, u = [];
      for (let i = 0; i < 1200; i++) { try { u.push(sp.add(i * 8).readU64().toString(16)); } catch (e) { break; } }
      send({kind: 'mission', hash: a[0].toUInt32().toString(16), start: a[2].toUInt32() & 255,
            guid: [0, 4, 8, 12].map(o => a[1].add(o).readU32().toString(16)),
            bt: Thread.backtrace(this.context, Backtracer.ACCURATE).slice(0, 10).map(p => p.sub(t.base).toString()),
            stack: u});
    }
  });
  send({kind: 'ready'});
});
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--original", type=Path, required=True)
    ap.add_argument("--patched", type=Path, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--dump", help="prefixo: grava cada JSAV descompactado (antes da troca) em PREFIXO.TAMANHO.bin")
    a = ap.parse_args()
    o, p = a.original.read_bytes(), a.patched.read_bytes()
    if len(o) != len(p):
        raise SystemExit("tamanhos diferentes")
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x00100000, False, a.pid)
    if not h:
        raise OSError(a.pid)
    with open(a.out, "a", encoding="utf-8") as f:
        def on(msg, data):
            if a.dump and data is not None:
                Path(f"{a.dump}.{msg['payload']['ret']}.bin").write_bytes(data)
            q = msg["payload"] if msg["type"] == "send" else {"kind": "error", "error": msg.get("description")}
            q["t"] = round(time.time(), 2)
            f.write(json.dumps(q) + "\n")
            f.flush()
            print(json.dumps(q), flush=True)

        s = frida.attach(a.pid)
        sc = s.create_script(JS)
        sc.on("message", on)
        sc.load()
        sc.post({"type": "cfg", "dry": a.dry_run, "size": len(o), "dump": bool(a.dump)}, o + p)
        while k.WaitForSingleObject(h, 1000) == 0x102:
            pass


if __name__ == "__main__":
    main()
