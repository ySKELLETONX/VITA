"""Decifra/cifra corpos de save usando a rotina do próprio título como oráculo.

Build e95020b2...: o objeto de criptografia de saves é o singleton
[RVA 0x79f7530]; método +0x40 (RVA 0x28d4530) decifra no lugar um span
{ptr u64, len u32, total u32}; método +0x38 (RVA 0x28d4480) cifra. A chave
interna é obtida pelo próprio título (0x28d4620(5)). Os 0x20 bytes finais do
blob são um código de autenticação calculado sobre o trecho cifrado.

Opera sobre CÓPIAS em memória alocada pelo Frida; não altera o arquivo de
save nem o estado do jogo além do contexto interno do objeto de criptografia.
"""
from __future__ import annotations

import argparse
import math
import time
from collections import Counter

import frida

JS = r"""
const t = Process.enumerateModules().find(m => m.name.startsWith('victory-image-b99f876b74d4a77f'));
const obj = t.base.add(0x79f7530).readPointer();
const decrypt = new NativeFunction(t.base.add(0x28d4530), 'uint8', ['pointer', 'pointer'], 'win64');
const encrypt = new NativeFunction(t.base.add(0x28d4480), 'uint8', ['pointer', 'pointer'], 'win64');
rpc.exports = {
  run(mode, hex, start, len, total) {
    const bytes = new Uint8Array(hex.match(/../g).map(h => parseInt(h, 16)));
    const buf = Memory.alloc(bytes.length + 64);
    buf.writeByteArray(bytes.buffer);
    const span = Memory.alloc(16);
    span.writePointer(buf.add(start)); span.add(8).writeU32(len); span.add(12).writeU32(total);
    const ok = (mode === 'enc' ? encrypt : decrypt)(obj, span);
    return {ok, out: Array.from(new Uint8Array(buf.readByteArray(bytes.length)))};
  }
};
"""


def entropy(b: bytes) -> float:
    c = Counter(b)
    return -sum(v / len(b) * math.log2(v / len(b)) for v in c.values()) if b else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--header", type=lambda v: int(v, 0), default=0x170)
    ap.add_argument("--mac", type=lambda v: int(v, 0), default=0x20)
    a = ap.parse_args()
    raw = open(a.file, "rb").read()
    s = frida.attach(a.pid)
    sc = s.create_script(JS); sc.load()
    try:
        n = len(raw)
        variants = {
            "hdr..-mac": (a.header, n - a.header - a.mac, n - a.header),
            "hdr..end": (a.header, n - a.header, n - a.header),
            "0..-mac": (0, n - a.mac, n),
        }
        for name, (start, length, total) in variants.items():
            r = sc.exports_sync.run("dec", raw.hex(), start, length, total)
            out = bytes(r["out"])
            body = out[start:start + length]
            print(f"{name}: ok={r['ok']} entropia {entropy(body):.3f} início {body[:32].hex()}")
            open(f"{a.out}.{name.replace('.', '_')}.bin", "wb").write(out)
    finally:
        sc.unload(); s.detach()


if __name__ == "__main__":
    main()
