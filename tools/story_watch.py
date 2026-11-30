"""Observa externamente missao ativa, conteudo ativo e posicao (somente leitura).

Build e95020b2...: lista de conteudo ativo em RVA 0x9e25444 (contagem) e
0x9e25448 (hashes u32); array de telemetria de missao RVA 0x7bc47b8/0x7bc47c0.
"""
from __future__ import annotations

import argparse
import json
import struct
import time

from read_player import Game


def u32(g, a):
    return struct.unpack("<I", g.read(a, 4))[0]


def u64(g, a):
    return struct.unpack("<Q", g.read(a, 8))[0]


def state(g):
    b, out = g.base, {}
    cap, arr = u32(g, b + 0x7BC47B8), u64(g, b + 0x7BC47C0)
    out["missions"] = []
    for i in range(min(cap, 32) if arr else 0):
        e = struct.unpack("<8I", g.read(arr + i * 0x20, 0x20))
        if any(e[:4]):
            out["missions"].append([f"{e[4]:08x}", f"{e[6]:08x}"])
    n, p = u32(g, b + 0x9E25444), u64(g, b + 0x9E25448)
    out["content"] = [f"{x:08x}" for x in struct.unpack(f"<{n}I", g.read(p, 4 * n))] if p and 0 < n < 256 else []
    ped, pos = g.ped_pos()
    out["pos"] = [round(v, 1) for v in pos] if pos else None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--interval", type=float, default=3)
    ap.add_argument("--minutes", type=float, default=10)
    a = ap.parse_args()
    g, last, t0 = Game(a.pid), None, time.time()
    while time.time() - t0 < a.minutes * 60:
        try:
            s = state(g)
        except OSError as e:
            s = {"error": str(e)}
        if s != last:
            print(json.dumps({"t": round(time.time() - t0, 1), **s}), flush=True)
            last = s
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
