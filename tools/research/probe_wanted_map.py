"""Read-only summary of private committed regions near the live game's heap."""
import argparse
import ctypes
import ctypes.wintypes as wt
from collections import defaultdict


class MBI(ctypes.Structure):
    _fields_ = [("base", ctypes.c_void_p), ("allocation_base", ctypes.c_void_p),
                ("allocation_protect", wt.DWORD), ("partition", wt.WORD),
                ("size", ctypes.c_size_t), ("state", wt.DWORD),
                ("protect", wt.DWORD), ("kind", wt.DWORD)]


ap = argparse.ArgumentParser()
ap.add_argument("--pid", type=int, required=True)
a = ap.parse_args()
k = ctypes.WinDLL("kernel32", use_last_error=True)
k.OpenProcess.restype = wt.HANDLE
k.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
h = k.OpenProcess(0x0400 | 0x0010, False, a.pid)
if not h:
    raise OSError(ctypes.get_last_error())
totals = defaultdict(lambda: [0, 0])
large = []
image_rw = []
addr = 0
while addr < 0x800000000000:
    m = MBI()
    if not k.VirtualQueryEx(h, addr, ctypes.byref(m), ctypes.sizeof(m)):
        break
    base = m.base or 0
    nxt = base + m.size
    if nxt <= addr:
        break
    if m.state == 0x1000 and m.kind == 0x20000 and not m.protect & 0x100:
        bucket = base >> 32
        totals[bucket][0] += m.size
        totals[bucket][1] += 1
        if 0x800000000 <= base < 0xB00000000 and m.size >= 0x100000:
            large.append((base, m.size, m.protect))
    if m.state == 0x1000 and m.kind == 0x1000000 and m.protect & 0xCC:
        image_rw.append((base, m.size, m.protect))
    addr = nxt
print("private committed by 4GiB bucket:")
for bucket, (size, count) in sorted(totals.items(), key=lambda x: -x[1][0])[:20]:
    print(f"{bucket:#x}: {size/2**30:.2f} GiB in {count} regions")
print("large regions near ped:")
for base, size, protect in sorted(large, key=lambda x: -x[1])[:30]:
    print(f"{base:#x} {size/2**20:.1f} MiB protect={protect:#x}")
print("writable image regions:")
for base, size, protect in sorted(image_rw, key=lambda x: -x[1])[:30]:
    print(f"{base:#x} {size/2**20:.1f} MiB protect={protect:#x}")
