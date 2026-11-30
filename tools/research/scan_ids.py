"""Varre a memoria privada do titulo por conjuntos de hashes u32 (somente leitura).

Entrada: JSON {rotulo: [hashes]}. Agrupa ocorrencias por janela e mostra as que
juntam rotulos/valores distintos. Nao injeta codigo.
"""
from __future__ import annotations

import argparse
import collections
import ctypes
import ctypes.wintypes as wt
import json
import pickle

import numpy as np

__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from read_player import Game, k32


class MBI(ctypes.Structure):
    _fields_ = [("base", ctypes.c_ulonglong), ("abase", ctypes.c_ulonglong), ("aprot", wt.DWORD), ("part", wt.WORD),
                ("size", ctypes.c_ulonglong), ("state", wt.DWORD), ("prot", wt.DWORD), ("type", wt.DWORD)]


def regions(h):
    k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_ulonglong, ctypes.c_void_p, ctypes.c_size_t]
    a, m = 0x10000, MBI()
    while a < 0x7FFFFFFF0000 and k32.VirtualQueryEx(h, a, ctypes.byref(m), ctypes.sizeof(m)):
        if m.state == 0x1000 and (m.prot & 0xFF) in (4, 2, 8, 0x40, 0x20) and not m.prot & 0x100:
            yield m.base, m.size
        a = m.base + m.size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--window", type=int, default=0x1000)
    a = ap.parse_args()
    sets = json.load(open(a.ids))
    label = {int(v): k for k, vs in sets.items() for v in vs}
    want = np.array(sorted(label), dtype=np.uint32)
    low = np.zeros(1 << 20, dtype=bool)
    low[want & 0xFFFFF] = True
    g, hits, total, n = Game(a.pid), [], 0, ctypes.c_size_t()
    CH = 32 << 20
    buf = ctypes.create_string_buffer(CH)
    for base, size in regions(g.h):
        for off in range(0, size, CH):
            ln = min(CH, size - off)
            if not k32.ReadProcessMemory(g.h, ctypes.c_void_p(base + off), buf, ln, ctypes.byref(n)):
                continue
            total += n.value
            v = np.frombuffer(buf, dtype=np.uint32, count=n.value // 4)
            c = np.nonzero(low[v & 0xFFFFF])[0]
            c = c[np.isin(v[c], want)]
            hits += [(base + off + int(i) * 4, int(v[i])) for i in c]
    pickle.dump(hits, open(a.out, "wb"))
    print(f"{total >> 20} MiB lidos, {len(hits)} ocorrencias")
    win = collections.defaultdict(set)
    for ad, v in hits:
        win[ad // a.window].add(v)
    rank = sorted(win.items(), key=lambda x: -len(x[1]))[:60]
    for w, s in rank:
        print(hex(w * a.window), len(s), dict(collections.Counter(label[x] for x in s)))


if __name__ == "__main__":
    main()
