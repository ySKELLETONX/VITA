"""Registra usos da decifra de bloco AES do título (RVA 0x216200a).

Build e95020b2...: tabelas AES em .rdata (Te0 RVA 0x5fc1b20, S-box inversa
0x5fc3b50); 0x21612ed cifra um bloco e 0x216200a decifra um bloco
(rcx = chaves de rodada, rdx = entrada, r8 = saída). Para cada par
(endereço de retorno, ponteiro de chaves de rodada) registra a contagem e, na
primeira ocorrência, 256 bytes das chaves de rodada e o primeiro bloco
(entrada/saída). O hook não é removido enquanto o jogo roda: desanexar hooks
em funções quentes derrubou o título nesta sessão.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import time

import frida

JS = r"""
const t = Process.enumerateModules().find(m => m.name.startsWith('victory-image-b99f876b74d4a77f'));
const seen = new Map();
Interceptor.attach(t.base.add(0x216200a), {
  onEnter(a) { this.rk = a[0]; this.inp = a[1]; this.out = a[2]; this.ret = this.returnAddress; },
  onLeave() {
    const key = this.ret.toString() + '|' + this.rk.toString();
    let e = seen.get(key);
    if (e) { e.n++; return; }
    e = {n: 1}; seen.set(key, e);
    let rk = null, inp = null, out = null;
    try { rk = Array.from(new Uint8Array(this.rk.readByteArray(256))); } catch (x) {}
    try { inp = Array.from(new Uint8Array(this.inp.readByteArray(16))); out = Array.from(new Uint8Array(this.out.readByteArray(16))); } catch (x) {}
    send({kind: 'new', ret: '0x' + this.ret.sub(t.base).toString(16), rk_ptr: this.rk.toString(), rk, inp, out});
  }
});
setInterval(() => {
  const c = {}; for (const [k, v] of seen) c[k] = v.n; send({kind: 'counts', c});
}, 15000);
send({kind: 'ready'});
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    log = open(a.out, "a", encoding="utf-8")

    def on(msg, _):
        p = msg.get("payload") if msg["type"] == "send" else {"kind": "error", "error": msg.get("description")}
        p["t"] = round(time.time(), 1)
        log.write(json.dumps(p) + "\n"); log.flush()
        if p["kind"] != "counts":
            print(json.dumps({k: v for k, v in p.items() if k not in ("rk",)}), flush=True)

    # os.kill(pid, 0) does not probe process existence on Windows: it raises
    # OSError and used to detach this hook immediately after "ready".
    handle = ctypes.windll.kernel32.OpenProcess(0x00100000, False, a.pid)
    if not handle:
        raise OSError(f"cannot open process {a.pid}")
    try:
        s = frida.attach(a.pid)
        sc = s.create_script(JS); sc.on("message", on); sc.load()
        while ctypes.windll.kernel32.WaitForSingleObject(handle, 1000) == 0x102:
            pass
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


if __name__ == "__main__":
    main()
