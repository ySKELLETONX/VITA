"""Captura a janela do jogo (PrintWindow) sem exigir foco."""
import argparse
import ctypes
import ctypes.wintypes as wt

from PIL import Image

from prologue_autopilot import RECT, window_of

ap = argparse.ArgumentParser()
ap.add_argument("--pid", type=int, required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
u, g = ctypes.windll.user32, ctypes.windll.gdi32
for f in (u.GetDC, g.CreateCompatibleDC, g.CreateCompatibleBitmap, g.SelectObject):
    f.restype = ctypes.c_void_p
u.SetProcessDPIAware()
w = window_of(a.pid)
h = wt.HWND(w[0] if isinstance(w, (list, tuple)) else w)
r = RECT()
u.GetClientRect(h, ctypes.byref(r))
W, H = r.r, r.b
dc = ctypes.c_void_p(u.GetDC(h))
m = ctypes.c_void_p(g.CreateCompatibleDC(dc))
b = ctypes.c_void_p(g.CreateCompatibleBitmap(dc, W, H))
g.SelectObject(m, b)
u.PrintWindow(h, m, 3)
hdr = (ctypes.c_uint32 * 10)(40, W, (-H) & 0xFFFFFFFF, 1 | (32 << 16), 0, 0, 0, 0, 0, 0)
buf = ctypes.create_string_buffer(W * H * 4)
g.GetDIBits(m, b, 0, H, buf, hdr, 0)
Image.frombuffer("RGB", (W, H), buf, "raw", "BGRX", 0, 1).resize((1280, 720)).save(a.out)
print(W, H, a.out)
