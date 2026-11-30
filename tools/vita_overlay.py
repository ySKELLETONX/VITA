"""Sobreposição de UI acima da janela do jogo (Windows, tkinter). Processo filho de vita_ui.py.

stdin: comandos JSON já validados, um por linha; stdout: acks e eventos. Sai com EOF ou quando a
janela do jogo some. Só aparece com o jogo (ou a própria sobreposição) em primeiro plano. Não
acessa a memória do jogo. Exige o jogo em janela ou tela cheia sem borda.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import os
import queue
import sys
import threading
import tkinter as tk

BG, FG, DIM, ACCENT, FIELD = "#12161c", "#f2f5f8", "#9aa7b5", "#3aa675", "#1e252e"
NOTICE = {"info": "#4a90d9", "success": "#3aa675", "warning": "#d9a13a", "error": "#d9534f"}
FONT, MARGIN = "Segoe UI", 24
GWL_EXSTYLE, LAYERED, TRANSPARENT, TOOLWINDOW, NOACTIVATE = -20, 0x80000, 0x20, 0x80, 0x8000000

u32 = ctypes.WinDLL("user32")
u32.GetForegroundWindow.restype = wt.HWND
u32.GetAncestor.restype = wt.HWND
u32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
u32.SetWindowLongW.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_long]
u32.SetForegroundWindow.argtypes = [wt.HWND]


def pid_of(hwnd):
    p = wt.DWORD()
    u32.GetWindowThreadProcessId(wt.HWND(hwnd), ctypes.byref(p))
    return p.value


def game_window(pid):
    """Maior janela visível do processo."""
    best = [0, None]

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def each(h, _):
        if pid_of(h) == pid and u32.IsWindowVisible(wt.HWND(h)):
            r = wt.RECT()
            u32.GetWindowRect(wt.HWND(h), ctypes.byref(r))
            area = (r.right - r.left) * (r.bottom - r.top)
            if area > best[0]:
                best[:] = [area, h]
        return True
    u32.EnumWindows(each, 0)
    return best[1]


def client_rect(h):
    r, p = wt.RECT(), wt.POINT(0, 0)
    u32.GetClientRect(wt.HWND(h), ctypes.byref(r))
    u32.ClientToScreen(wt.HWND(h), ctypes.byref(p))
    return p.x, p.y, r.right, r.bottom


class Panel:
    """Uma janela sem borda. Telas não interativas deixam o mouse passar."""

    def __init__(self, ov, spec):
        self.ov, self.spec, self.w = ov, spec, {}
        self.max: dict[str, float] = {}
        self.top = t = tk.Toplevel(ov.root)
        t.withdraw()
        t.overrideredirect(True)
        t.attributes("-topmost", True)
        t.attributes("-alpha", 0.92)
        t.configure(bg=BG)
        box = tk.Frame(t, bg=BG, padx=16, pady=14)
        box.pack(fill="both", expand=True)
        inner = spec["width"] - 32
        if spec.get("title"):
            tk.Label(box, text=spec["title"], bg=BG, fg=FG, font=(FONT, -20, "bold"), anchor="w", justify="left",
                     wraplength=inner).pack(fill="x", pady=(0, 8))
        for e in spec["elements"]:
            getattr(self, "add_" + e["type"])(box, e, inner)
        tk.Frame(box, bg=BG, width=inner, height=1).pack()
        t.update_idletasks()
        hwnd = u32.GetAncestor(wt.HWND(t.winfo_id()), 2) or t.winfo_id()
        self.hwnd = hwnd
        style = u32.GetWindowLongW(hwnd, GWL_EXSTYLE) | LAYERED | TOOLWINDOW
        if not spec["interactive"]:
            style |= TRANSPARENT | NOACTIVATE
        u32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
        if spec["interactive"]:
            t.bind("<Escape>", lambda _e: ov.closed(spec["id"]))
        self.visible, self.focus = False, spec["interactive"] and ov.take_focus

    def emit(self, e, kind, value=""):
        self.ov.emit(self.spec["id"], e["id"], kind, value)

    def add_text(self, box, e, inner):
        self.w[e["id"]] = tk.Label(box, text=e["text"], bg=BG, fg=e.get("color", FG), font=(FONT, -e["size"]), anchor="w",
                                   justify="left", wraplength=inner)
        self.w[e["id"]].pack(fill="x", pady=2)

    def add_progress(self, box, e, inner):
        c = self.w[e["id"]] = tk.Canvas(box, width=inner, height=12, bg=FIELD, highlightthickness=0)
        c.pack(fill="x", pady=4)
        self.max[e["id"]] = e["max"]
        c.bar = c.create_rectangle(0, 0, 0, 12, fill=e.get("color", ACCENT), width=0)
        self.set_value(e["id"], e["value"])

    def add_button(self, box, e, _inner):
        self.w[e["id"]] = tk.Button(box, text=e["text"], bg=e.get("color", ACCENT), fg="#ffffff", activebackground=FG,
                                    activeforeground=BG, relief="flat", bd=0, pady=8, font=(FONT, -16, "bold"), cursor="hand2",
                                    command=lambda: self.emit(e, "click"))
        self.w[e["id"]].pack(fill="x", pady=4)

    def add_input(self, box, e, _inner):
        if e["placeholder"]:
            tk.Label(box, text=e["placeholder"], bg=BG, fg=DIM, font=(FONT, -14), anchor="w").pack(fill="x")
        ok = (box.register(lambda new: len(new) <= e["max_length"] and new.isprintable()), "%P")
        w = self.w[e["id"]] = tk.Entry(box, validate="key", validatecommand=ok, bg=FIELD, fg=FG, insertbackground=FG, relief="flat", font=(FONT, -16))
        w.pack(fill="x", pady=4, ipady=6)
        w.submit = lambda _e=None: self.emit(e, "submit", w.get())
        w.bind("<Return>", w.submit)

    def set_value(self, i, value):
        c = self.w[i]
        c.coords(c.bar, 0, 0, max(0.0, min(1.0, value / self.max[i])) * int(c["width"]), 12)

    def place(self, rect, dy=0):
        x, y, w, h = rect
        self.top.update_idletasks()
        pw, ph = self.top.winfo_reqwidth(), self.top.winfo_reqheight()
        a = self.spec["anchor"]
        px = x + (MARGIN if "Left" in a else w - pw - MARGIN if "Right" in a else (w - pw) // 2)
        py = y + (MARGIN + dy if a.startswith("Top") else h - ph - MARGIN if a.startswith("Bottom") else (h - ph) // 2)
        # Coordenadas negativas exigem o sinal duplo do Tk.
        self.top.geometry(f"{pw}x{ph}+{px}+{py}")
        return ph

    def show(self, on):
        if on and not self.visible:
            self.top.deiconify()
            self.top.attributes("-topmost", True)
            if self.focus:
                u32.SetForegroundWindow(self.hwnd)
                self.top.focus_force()
                next((w for w in self.w.values() if isinstance(w, tk.Entry)), self.top).focus_set()
        elif not on and self.visible:
            self.top.withdraw()
        self.visible = on

    def destroy(self):
        self.top.destroy()


class Overlay:
    def __init__(self, pid=0, rect=None, out=None, take_focus=True):
        self.pid, self.fixed, self.out, self.take_focus = pid, rect, out or self.stdout, take_focus
        self.root = tk.Tk()
        self.root.withdraw()
        self.panels: dict[str, Panel] = {}
        self.notices: list[Panel] = []
        self.hwnd = None
        self.missing = 0

    @staticmethod
    def stdout(m):
        print(json.dumps(m), flush=True)

    def emit(self, screen, element, kind, value=""):
        self.out({"screen": screen, "element": element, "kind": kind, "value": value})

    def drop(self, i):
        p = self.panels.pop(i, None)
        if p:
            p.destroy()
            if p.focus and self.hwnd and not any(q.focus for q in self.panels.values()):
                u32.SetForegroundWindow(wt.HWND(self.hwnd))  # devolve o teclado ao jogo

    def closed(self, i):
        if i in self.panels:
            self.drop(i)
            self.emit(i, "", "close")

    def run(self, m):
        op = m["op"]
        if op == "show":
            new = Panel(self, m["screen"])
            old = self.panels.pop(m["screen"]["id"], None)
            self.panels[m["screen"]["id"]] = new
            if old:
                old.destroy()
        elif op == "update":
            p = self.panels[m["screen"]]
            if "text" in m:
                p.w[m["element"]].configure(text=m["text"])
            else:
                p.set_value(m["element"], m["value"])
        elif op == "hide":
            self.drop(m["id"])
        elif op == "clear":
            for i in list(self.panels):
                self.drop(i)
        elif op == "notify":
            while len(self.notices) >= 5:
                self.expire(self.notices[0])
            p = Panel(self, {"id": "notice", "anchor": "TopRight", "width": 340, "interactive": False,
                             "elements": [{"type": "text", "id": "t", "text": m["text"], "size": 16}]})
            p.top.configure(highlightthickness=2, highlightbackground=NOTICE[m["kind"]])
            self.notices.append(p)
            self.root.after(int(m["seconds"] * 1000), lambda: self.expire(p))
        self.refresh()

    def expire(self, p):
        if p in self.notices:
            self.notices.remove(p)
            p.destroy()

    def refresh(self):
        """Acompanha a janela do jogo e o primeiro plano. False quando o jogo fechou."""
        if self.fixed:
            rect, on = self.fixed, True
        else:
            if not self.hwnd or not u32.IsWindow(wt.HWND(self.hwnd)):
                self.hwnd = game_window(self.pid)
            if not self.hwnd:
                self.missing += 1
                return self.missing < 25
            self.missing = 0
            rect = client_rect(self.hwnd)
            front = u32.GetForegroundWindow()
            on = bool(front) and not u32.IsIconic(wt.HWND(self.hwnd)) and pid_of(front) in (self.pid, os.getpid()) and rect[2] > 0
        dy = 0
        for p in self.notices:
            dy += p.place(rect, dy) + 8
            p.show(on)
        for p in self.panels.values():
            p.place(rect)
            p.show(on)
        return True

    def loop(self, lines):
        def poll():
            while not lines.empty():
                line = lines.get()
                if line is None:
                    return self.root.destroy()
                m = json.loads(line)
                error = ""
                try:
                    self.run(m)
                except (KeyError, tk.TclError) as e:
                    error = type(e).__name__
                self.out({"ack": m["n"], "error": error})
            self.root.after(20, poll)

        def follow():
            if not self.refresh():
                return self.root.destroy()
            self.root.after(200, follow)
        poll()
        follow()
        self.root.mainloop()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, default=0)
    ap.add_argument("--rect", type=int, nargs=4, help="área fixa, sem jogo (testes)")
    ap.add_argument("--no-focus", action="store_true")
    a = ap.parse_args()
    try:
        u32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except AttributeError:
        pass
    for s in (sys.stdin, sys.stdout):
        s.reconfigure(encoding="utf-8")
    lines: queue.Queue = queue.Queue()

    def read():
        for line in sys.stdin:
            lines.put(line)
        lines.put(None)
    ov = Overlay(a.pid, a.rect, take_focus=not a.no_focus)
    threading.Thread(target=read, daemon=True).start()
    ov.loop(lines)


if __name__ == "__main__":
    main()
