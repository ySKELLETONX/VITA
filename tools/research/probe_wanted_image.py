"""Read-only snapshots/diff of writable pages in this build's loaded image."""
import argparse
import ctypes
import ctypes.wintypes as wt

import numpy as np

__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from read_player import Game


class MBI(ctypes.Structure):
    _fields_ = [("base", ctypes.c_void_p), ("allocation_base", ctypes.c_void_p),
                ("allocation_protect", wt.DWORD), ("partition", wt.WORD),
                ("size", ctypes.c_size_t), ("state", wt.DWORD),
                ("protect", wt.DWORD), ("kind", wt.DWORD)]


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest="command", required=True)
s = sub.add_parser("snap")
s.add_argument("--pid", type=int, required=True)
s.add_argument("--out", required=True)
d = sub.add_parser("diff")
d.add_argument("before")
d.add_argument("after")
d.add_argument("--from-value", type=int, required=True)
d.add_argument("--to-value", type=int, required=True)
d.add_argument("--width", type=int, choices=(1, 4), default=1)
a = ap.parse_args()
if a.command == "snap":
    g = Game(a.pid)
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
    pages = {}
    addr = g.base
    while addr < g.base + 0xB000000:
        m = MBI()
        if not k.VirtualQueryEx(g.h, addr, ctypes.byref(m), ctypes.sizeof(m)):
            break
        base = m.base or 0
        nxt = base + m.size
        if nxt <= addr:
            break
        if (m.state == 0x1000 and m.kind == 0x1000000 and
                m.protect & 0xCC and not m.protect & 0x100):
            for page in range(base, nxt - 0xFFF, 0x1000):
                try:
                    pages[page] = np.frombuffer(g.read(page, 0x1000), dtype="u1")
                except OSError:
                    pass
        addr = nxt
    addresses = np.array(sorted(pages), dtype="<u8")
    data = np.stack([pages[int(p)] for p in addresses])
    np.savez_compressed(a.out, image_base=np.array([g.base], dtype="<u8"),
                        addresses=addresses, data=data)
    print(f"pid={a.pid} base={g.base:#x} pages={len(pages)} bytes={data.size}")
else:
    with np.load(a.before) as old, np.load(a.after) as new:
        if int(old["image_base"][0]) != int(new["image_base"][0]):
            raise SystemExit("image bases differ")
        image_base = int(old["image_base"][0])
        _, oi, ni = np.intersect1d(old["addresses"], new["addresses"], return_indices=True)
        x, y = old["data"][oi], new["data"][ni]
        if a.width == 4:
            x = x.view("<u4")
            y = y.view("<u4")
        page, offset = np.nonzero((x == a.from_value) & (y == a.to_value))
        for row, off in zip(page[:100], offset[:100]):
            addr = int(old["addresses"][oi[row]]) + int(off) * a.width
            print(f"{addr:#x} rva={addr-image_base:#x}")
        count = len(page)
        print(f"matches={count}")
