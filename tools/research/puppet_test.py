"""Experimento: mover um ped existente escrevendo a transformação em ped+0x70.

ESCREVE na memória do jogo (WriteProcessMemory). Use somente em perfil isolado.
Escolhe o ped não-jogador mais próximo, mantém-no em (jogador + offset) por
--seconds gravando a cada --period-ms, e restaura o valor original se pedido.
Saída: JSON com o ped escolhido e leituras de verificação.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import math
import struct
import sys
import time

sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from read_player import PED_POS, Game, k32  # noqa: E402

k32.OpenProcess.restype = wt.HANDLE
k32.WriteProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]


def encode(world, raw_old: bytes) -> bytes:
    """Mantém o setor atual quando possível; senão escolhe o setor mais próximo."""
    sx, sy = struct.unpack_from("<2h", raw_old, 12)
    lx, ly = world[0] - sx * 32.0, world[1] - sy * 32.0
    if abs(lx) > 64 or abs(ly) > 64:
        sx, sy = int(round(world[0] / 32.0)), int(round(world[1] / 32.0))
        lx, ly = world[0] - sx * 32.0, world[1] - sy * 32.0
    return struct.pack("<3f2h", lx, ly, world[2], sx, sy)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--offset", type=float, nargs=3, default=[2.0, 2.0, 0.0])
    ap.add_argument("--seconds", type=float, default=6)
    ap.add_argument("--period-ms", type=int, default=16)
    ap.add_argument("--ped", help="endereço de um ped específico")
    ap.add_argument("--restore", action="store_true")
    ap.add_argument("--forward", type=float, default=0.0, help="metros à frente do jogador (linha +0x50 da matriz)")
    a = ap.parse_args()

    g = Game(a.pid)
    wh = k32.OpenProcess(0x0008 | 0x0020 | 0x0010 | 0x0400, False, a.pid)  # VM_OPERATION|VM_WRITE|VM_READ|QUERY
    me, mypos = g.ped_pos()
    peds = [p for p in g.peds() if p != me]
    ranked = sorted(((math.dist(g.ped_pos(p)[1], mypos), p) for p in peds))
    target = int(a.ped, 16) if a.ped else ranked[0][1]
    old = g.read(target + PED_POS, 16)
    before = g.ped_pos(target)[1]
    t0 = time.time(); writes = 0
    while time.time() - t0 < a.seconds:
        _, mypos = g.ped_pos(me)
        fx, fy = struct.unpack("<2f", g.read(me + 0x50, 8))
        dst = (mypos[0] + a.offset[0] + fx * a.forward, mypos[1] + a.offset[1] + fy * a.forward, mypos[2] + a.offset[2])
        data = encode(dst, g.read(target + PED_POS, 16))
        n = ctypes.c_size_t()
        k32.WriteProcessMemory(wh, ctypes.c_void_p(target + PED_POS), data, 16, ctypes.byref(n))
        writes += 1
        time.sleep(a.period_ms / 1000)
    after_write = g.ped_pos(target)[1]
    time.sleep(0.5)
    after_idle = g.ped_pos(target)[1]
    if a.restore:
        n = ctypes.c_size_t()
        k32.WriteProcessMemory(wh, ctypes.c_void_p(target + PED_POS), old, 16, ctypes.byref(n))
    print(json.dumps({
        "local_ped": hex(me), "peds_in_pool": len(peds) + 1,
        "nearest": [[round(d, 1), hex(p)] for d, p in ranked[:5]],
        "target": hex(target), "before": before, "player": mypos,
        "after_writes": after_write, "after_500ms_idle": after_idle, "writes": writes,
        "restored": a.restore,
    }, default=lambda v: [round(x, 3) for x in v]))


if __name__ == "__main__":
    main()
