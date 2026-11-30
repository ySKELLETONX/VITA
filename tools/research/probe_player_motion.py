"""Correlaciona matrizes candidatas com o input do jogador (somente leitura).

1. Lê candidatos de tools/research/scan_upright_matrices.py (--candidates).
2. Anexa Frida ao PID, observa a saída HLE `gamepad_state` do VIctory
   (PadState: left_x +12, left_y +16) sem alterá-la e amostra as matrizes
   candidatas a cada --interval-ms.
3. Para cada candidato acumula deslocamento com analógico ativo e parado e
   alinhamento entre deslocamento e eixo forward. Grava o ranking em JSON.

Não escreve na memória do jogo; o hook é removido ao final. Quem joga precisa
andar com o personagem durante a janela (--seconds).
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time

import frida

IMAGE = "victory-image-b99f876b74d4a77f.dll"  # imagem adaptada da build e95020b2...

SCRIPT = r"""
const title = Process.enumerateModules().find(m => m.name === IMAGE);
if (!title) throw new Error('imagem do titulo nao encontrada');
function rt(a) { const o = Process.findModuleByAddress(a); if (!o || o.name.toLowerCase() !== 'victory.exe') throw new Error('owner'); }
const factoryAddress = title.base.add(0x6793f10).readPointer(); rt(factoryAddress);
const out = Memory.alloc(8); out.writePointer(ptr(0));
if (new NativeFunction(factoryAddress, 'int', ['pointer'], 'win64')(out) !== 0) throw new Error('GameInputCreate');
const obj = out.readPointer();
const curA = obj.readPointer().add(0x20).readPointer(); rt(curA);
const cur = new NativeFunction(curA, 'int', ['pointer', 'uint', 'pointer', 'pointer'], 'win64');
const rOut = Memory.alloc(8); rOut.writePointer(ptr(0));
if (cur(obj, 0x40000, ptr(0), rOut) !== 0) throw new Error('sem leitura de gamepad');
const reading = rOut.readPointer();
const method = reading.readPointer().add(0xb0).readPointer(); rt(method);
new NativeFunction(reading.readPointer().add(0x10).readPointer(), 'uint', ['pointer'], 'win64')(reading);

let lx = 0, ly = 0, stickSeen = 0;
const t0 = Date.now();
// INJECT: janelas alternadas de 3 s (ativo/parado) escrevendo left_y=1 e right_trigger=1
// somente no buffer de saida da funcao HLE; sem efeito quando INJECT=false.
function injecting() { return INJECT && Math.floor((Date.now() - t0) / 3000) % 2 === 1; }
const hook = Interceptor.attach(method, {
  onEnter(a) { this.o = a[1]; },
  onLeave(r) { if ((r.toUInt32() & 0xff) === 0 || this.o.isNull()) return;
    if (injecting()) { this.o.add(16).writeFloat(1.0); this.o.add(8).writeFloat(1.0); }
    lx = this.o.add(12).readFloat(); ly = this.o.add(16).readFloat(); stickSeen++; }
});

const addrs = CANDS.map(a => ptr(a));
const n = addrs.length;
const prev = new Array(n).fill(null);
const st = addrs.map(() => ({act: 0, idle: 0, nAct: 0, nIdle: 0, tele: 0, align: 0, alignN: 0, bad: 0}));
let samples = 0, activeSamples = 0, maxStick = 0;
function sample() {
  const mag = Math.hypot(lx, ly); if (mag > maxStick) maxStick = mag;
  const active = mag > 0.3; samples++; if (active) activeSamples++;
  for (let i = 0; i < n; i++) {
    let p, f;
    try { const b = addrs[i];
      f = [b.add(16).readFloat(), b.add(20).readFloat(), b.add(24).readFloat()];
      p = [b.add(48).readFloat(), b.add(52).readFloat(), b.add(56).readFloat()];
    } catch (e) { st[i].bad++; prev[i] = null; continue; }
    if (!p.every(Number.isFinite)) { st[i].bad++; prev[i] = null; continue; }
    const q = prev[i]; prev[i] = p; if (!q) continue;
    const dx = p[0]-q[0], dy = p[1]-q[1], d = Math.hypot(dx, dy, p[2]-q[2]);
    const s = st[i];
    if (d > 20) { s.tele++; continue; }
    if (active) { s.act += d; s.nAct++; if (d > 0.05) { s.align += (dx*f[0] + dy*f[1]) / Math.hypot(dx, dy) ; s.alignN++; } }
    else { s.idle += d; s.nIdle++; }
  }
}
const timer = setInterval(sample, INTERVAL);
setTimeout(() => {
  clearInterval(timer); hook.detach();
  const rows = [];
  for (let i = 0; i < n; i++) { const s = st[i];
    if (s.tele > 0 || s.bad > 0 || s.nAct < 3) continue;
    const ma = s.act / s.nAct, mi = s.nIdle ? s.idle / s.nIdle : 0;
    rows.push({addr: CANDS[i], meanActive: ma, meanIdle: mi, score: ma - 2*mi,
               align: s.alignN ? s.align / s.alignN : null, last: prev[i]});
  }
  rows.sort((a, b) => b.score - a.score);
  send({kind: 'done', samples, activeSamples, stickSeen, maxStick, hook_detached: true, top: rows.slice(0, 60)});
}, DURATION);
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--candidates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seconds", type=int, default=90)
    ap.add_argument("--interval-ms", type=int, default=200)
    ap.add_argument("--inject", action="store_true",
                    help="alterna 3 s com left_y=1 e right_trigger=1 na saida HLE (modifica input)")
    a = ap.parse_args()
    cands = [c["addr"] for c in json.load(open(a.candidates, encoding="utf-8"))["candidates"]]
    src = (SCRIPT.replace("IMAGE", json.dumps(IMAGE)).replace("CANDS", json.dumps(cands))
           .replace("INTERVAL", str(a.interval_ms)).replace("INJECT", "true" if a.inject else "false").replace("DURATION", str(a.seconds * 1000)))
    done = threading.Event()
    result = {}

    def on_message(msg, _data):
        if msg["type"] == "send":
            result.update(msg["payload"]); done.set()
        else:
            result["error"] = msg.get("description") or msg; done.set()

    session = frida.attach(a.pid)
    try:
        script = session.create_script(src)
        script.on("message", on_message)
        script.load()
        print(f"amostrando {len(cands)} candidatos por {a.seconds} s; ande com o personagem", flush=True)
        done.wait(a.seconds + 60)
        script.unload()
    finally:
        session.detach()
    result.update({"pid": a.pid, "candidates": len(cands), "t": time.time()})
    json.dump(result, open(a.out, "w", encoding="utf-8"), indent=1)
    if "error" in result:
        sys.exit(f"erro: {result['error']}")
    print(f"amostras {result['samples']} (ativas {result['activeSamples']}), stick max {result['maxStick']:.2f}, "
          f"leituras do pad {result['stickSeen']}")
    for r in result["top"][:10]:
        print(r["addr"], round(r["meanActive"], 3), round(r["meanIdle"], 3), r["align"], r["last"])


if __name__ == "__main__":
    main()
