"""Read-only scan for 32-bit value 1 in selected private game memory.

Output is a private binary list of candidate addresses. It is only a first
filter: a second observed HUD transition and structure/code validation are
required before writing anything.
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import struct
import time
import numpy as np

__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from read_player import Game


class MBI(ctypes.Structure):
    _fields_ = [("base", ctypes.c_void_p), ("allocation_base", ctypes.c_void_p),
                ("allocation_protect", wt.DWORD), ("partition", wt.WORD),
                ("size", ctypes.c_size_t), ("state", wt.DWORD),
                ("protect", wt.DWORD), ("kind", wt.DWORD)]


ap = argparse.ArgumentParser()
ap.add_argument("--pid", type=int, required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--buckets", default="9,a,1f,7ffd")
a = ap.parse_args()
buckets = {int(x, 16) for x in a.buckets.split(",")}
g = Game(a.pid)
k = ctypes.WinDLL("kernel32", use_last_error=True)
k.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
addr = 0
regions = []
while addr < 0x800000000000:
    m = MBI()
    if not k.VirtualQueryEx(g.h, addr, ctypes.byref(m), ctypes.sizeof(m)):
        break
    base = m.base or 0
    nxt = base + m.size
    if nxt <= addr:
        break
    if (base >> 32 in buckets and m.state == 0x1000 and m.kind == 0x20000
            and m.protect & 0xCC and not m.protect & 0x100):
        regions.append((base, m.size))
    addr = nxt

count = scanned = 0
started = time.time()
with open(a.out, "wb") as out:
    for base, size in regions:
        for off in range(0, size, 0x400000):
            n = min(0x400000, size - off)
            try:
                raw = g.read(base + off, n)
            except OSError:
                continue
            scanned += len(raw)
            values = np.frombuffer(raw[:len(raw) // 4 * 4], dtype="<u4")
            offsets = np.flatnonzero(values == 1)
            if len(offsets):
                addresses = (offsets.astype("<u8") * 4 + base + off)
                out.write(addresses.tobytes())
                count += len(offsets)
print(f"pid={a.pid} regions={len(regions)} scanned_gib={scanned/2**30:.2f} "
      f"candidates={count} elapsed_s={time.time()-started:.1f} out={a.out}")
