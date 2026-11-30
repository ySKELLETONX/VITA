"""Observa o bloco de globais dos scripts e correlaciona com a missão (somente leitura).

Interpretador `0x3de2550` (build e95020b2...): após escrever, confere se o
destino está em [base, base+0x1fffff] com base = [RVA 0xabce178] e marca o
bitmap de páginas sujas [RVA 0xabce1f8] (1 byte por 512 bytes). Este script lê
o bloco inteiro a cada --interval s, registra o hash de missão/estágio ativo
(array RVA 0x7bc47c0, contagem 0x7bc47b8, entradas 0x20, campos em +0x10/+0x18)
e grava as diferenças (deslocamento, valor antigo, valor novo) por amostra.
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from read_player import Game  # noqa: E402

RVA_GLOBALS, GLOBALS_SIZE = 0xABCE178, 0x200000
RVA_MISSIONS, RVA_MISSION_COUNT = 0x7BC47C0, 0x7BC47B8


def mission(g: Game):
    n = struct.unpack("<I", g.read(g.base + RVA_MISSION_COUNT, 4))[0]
    arr = struct.unpack("<Q", g.read(g.base + RVA_MISSIONS, 8))[0]
    out = []
    for i in range(min(n, 32)):
        e = struct.unpack("<8I", g.read(arr + i * 0x20, 0x20))
        if any(e[:4]):
            out.append({"mission": hex(e[4]), "stage": hex(e[6])})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--interval", type=float, default=5)
    ap.add_argument("--minutes", type=float, default=10)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    g = Game(a.pid)
    base = struct.unpack("<Q", g.read(g.base + RVA_GLOBALS, 8))[0]
    prev = np.frombuffer(g.read(base, GLOBALS_SIZE), dtype=np.uint32).copy()
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(json.dumps({"kind": "start", "globals": hex(base), "t": time.time(), "mission": mission(g)}) + "\n")
        t0 = time.time()
        while time.time() - t0 < a.minutes * 60:
            time.sleep(a.interval)
            try:
                cur = np.frombuffer(g.read(base, GLOBALS_SIZE), dtype=np.uint32).copy()
                m = mission(g)
                _, pos = g.ped_pos()
            except OSError:
                f.write(json.dumps({"kind": "read_failed", "t": time.time()}) + "\n"); break
            idx = np.nonzero(cur != prev)[0]
            rec = {"kind": "sample", "t": round(time.time() - t0, 1), "mission": m,
                   "player": [round(v, 1) for v in pos] if pos else None, "changed": int(idx.size),
                   "diff": [[int(i) * 4, int(prev[i]), int(cur[i])] for i in idx[:400]]}
            f.write(json.dumps(rec) + "\n"); f.flush()
            print(f"t={rec['t']:6.1f} mudaram {idx.size:5d} dwords; missão {m}", flush=True)
            prev = cur


if __name__ == "__main__":
    main()
