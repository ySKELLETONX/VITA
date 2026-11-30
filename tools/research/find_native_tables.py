"""Procura, no heap do jogo, arrays de ponteiros para código do título (somente leitura).

Hipótese: ao carregar um programa de script, a VM traduz os hashes de natives
(programa+0xb0, contagem em programa+0xb8) para ponteiros de handler. Esses
arrays aparecem como sequências de qwords que apontam para a .text da imagem
adaptada. Lista sequências com comprimento em --lengths (ou >= --min).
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

TEXT_RVA, TEXT_SIZE = 0x1000, 0x6000000  # cobre a .text da build (RVA < 0x6100000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--lengths", type=int, nargs="*", default=[])
    ap.add_argument("--min", type=int, default=100)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    g = Game(a.pid)
    lo, hi = g.base + TEXT_RVA, g.base + TEXT_RVA + TEXT_SIZE
    found = []
    for base, size in regions(g.h, 1 << 30):
        for off in range(0, size, 64 << 20):
            chunk = min(64 << 20, size - off)
            data = read(g.h, base + off, chunk)
            if not data:
                continue
            q = np.frombuffer(data[: len(data) // 8 * 8], dtype=np.uint64)
            ok = (q >= lo) & (q < hi)
            d = np.diff(np.concatenate(([0], ok.astype(np.int8), [0])))
            starts = np.nonzero(d == 1)[0]; ends = np.nonzero(d == -1)[0]
            for s, e in zip(starts, ends):
                n = int(e - s)
                if n >= a.min or n in a.lengths:
                    first = [hex(int(v) - g.base) for v in q[s:s + 4]]
                    found.append({"addr": hex(base + off + int(s) * 8), "len": n, "first_rva": first})
    found.sort(key=lambda r: -r["len"])
    json.dump({"pid": a.pid, "base": hex(g.base), "tables": found}, open(a.out, "w"), indent=1)
    for r in found[:40]:
        print(r["addr"], r["len"], r["first_rva"])
    print(f"{len(found)} sequências")


if __name__ == "__main__":
    main()
