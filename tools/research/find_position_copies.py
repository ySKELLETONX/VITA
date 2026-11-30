"""Procura cópias da posição do jogador local na memória (somente leitura).

Lê a posição atual via read_player (ped+0x70, local + setor) e varre regiões
privadas RW procurando pares float32 consecutivos (x, y) dentro de --tol
metros, tanto em coordenadas de mundo quanto locais (sem o setor). Para cada
ocorrência registra o float seguinte (z) e o deslocamento dentro da região.
Usado para localizar a cópia autoritativa (física) que move o jogador.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from read_player import Game  # noqa: E402
from scan_upright_matrices import read, regions  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tol", type=float, default=0.75)
    a = ap.parse_args()
    g = Game(a.pid)
    ped, (wx, wy, wz) = g.ped_pos()
    raw = g.read(ped + 0x70, 16)
    lx, ly = np.frombuffer(raw[:8], dtype=np.float32)
    targets = {"world": (wx, wy), "local": (float(lx), float(ly))}
    hits = []
    for base, size in regions(g.h, 512 << 20):
        for off in range(0, size, 64 << 20):
            chunk = min(64 << 20, size - off)
            data = read(g.h, base + off, chunk)
            if not data:
                continue
            f = np.frombuffer(data[: len(data) // 4 * 4], dtype=np.float32)
            for kind, (tx, ty) in targets.items():
                with np.errstate(invalid="ignore"):
                    m = (np.abs(f[:-2] - tx) < a.tol) & (np.abs(f[1:-1] - ty) < a.tol)
                for i in np.nonzero(m)[0]:
                    hits.append({"kind": kind, "addr": hex(base + off + int(i) * 4),
                                 "xyz": [round(float(f[i]), 3), round(float(f[i + 1]), 3), round(float(f[i + 2]), 3)],
                                 "rel_ped": (base + off + int(i) * 4) - ped})
    json.dump({"ped": hex(ped), "world": [wx, wy, wz], "local": targets["local"], "hits": hits}, open(a.out, "w"), indent=1)
    print(f"ped {ped:#x} world ({wx:.2f},{wy:.2f},{wz:.2f}) local ({lx:.2f},{ly:.2f}); {len(hits)} ocorrências")
    for h in hits[:40]:
        print(h["kind"], h["addr"], h["xyz"], "rel_ped" if abs(h["rel_ped"]) < 0x4000 else "", hex(h["rel_ped"]) if abs(h["rel_ped"]) < 0x4000 else "")


if __name__ == "__main__":
    main()
