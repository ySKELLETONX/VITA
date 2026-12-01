"""Operações ui.* do protocolo v7: validação e processo da sobreposição (vita_overlay.py).

ui.notify não usa a sobreposição: sai no HUD do jogo (game_hud.py).

A sobreposição é uma janela do Windows acima do jogo; não lê nem escreve a memória dele.
Roda em processo próprio: se falhar, a ponte continua e as operações devolvem ui_unavailable.
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import threading
import time

ANCHORS = ("TopLeft", "Top", "TopRight", "Left", "Center", "Right", "BottomLeft", "Bottom", "BottomRight")
NOTICES = ("info", "success", "warning", "error")
HUD_STYLES = {"toast": ("title", "text"), "ticker": ("text",), "help": ("text",), "big": ("title", "text", "detail"),
              "badge": ("text",), "alert": ("text",), "notice": ("text",), "corner": ("text",), "panel": ("title", "text"),
              "score": ("text", "detail")}
HUD_COLOR = ("toast", "ticker", "help", "corner", "panel", "score")   # os demais mostram a marcação
MAX_ITEMS = 32
MAX_SCREENS, MAX_ELEMENTS, EVENTS_PER_SECOND, ACK_TIMEOUT = 8, 24, 10, 5.0
HERE = os.path.dirname(os.path.abspath(__file__))


class UiError(Exception):
    """str(e) é o código devolvido ao servidor."""


def bad():
    raise UiError("invalid_command")


def ident(v):
    return v if isinstance(v, str) and re.fullmatch(r"[a-z0-9_-]{1,32}", v) else bad()


def text(v, limit, empty=False):
    if not isinstance(v, str) or len(v) > limit or not (v or empty):
        bad()
    return v if not any((ord(c) < 32 and c != "\n") or 127 <= ord(c) < 160 for c in v) else bad()


def number(v, lo, hi):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not lo <= v <= hi:
        bad()
    return v


def color(v):
    return v if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) else bad()


def element(e):
    if not isinstance(e, dict):
        bad()
    kind, out = e.get("type"), {"type": e.get("type"), "id": ident(e.get("id"))}
    if kind == "text":
        out.update(text=text(e.get("text"), 300), size=int(number(e.get("size", 16), 10, 40)))
    elif kind == "progress":
        out.update(value=number(e.get("value"), -1e9, 1e9), max=number(e.get("max", 100), 1e-6, 1e9))
    elif kind == "button":
        out.update(text=text(e.get("text"), 60))
    elif kind == "input":
        out.update(placeholder=text(e.get("placeholder", ""), 60, True), max_length=int(number(e.get("max_length", 64), 1, 120)))
    else:
        bad()
    if e.get("color") is not None:
        out["color"] = color(e["color"])
    return out


def screen(a):
    """Definição validada de uma tela; só campos conhecidos passam."""
    items = a.get("elements")
    interactive = a.get("interactive", False)
    if not isinstance(items, list) or len(items) > MAX_ELEMENTS or not isinstance(interactive, bool) or a.get("anchor") not in ANCHORS:
        bad()
    out = {"id": ident(a.get("id")), "anchor": a["anchor"], "width": int(number(a.get("width", 360), 120, 900)),
           "interactive": interactive, "elements": [element(e) for e in items]}
    if a.get("title") is not None:
        out["title"] = text(a["title"], 80)
    ids = [e["id"] for e in out["elements"]]
    if len(set(ids)) != len(ids) or (not interactive and any(e["type"] in ("button", "input") for e in out["elements"])):
        bad()
    return out


def notice(a):
    """(texto, segundos) de um ui.notify."""
    if a.get("kind") not in NOTICES:
        bad()
    return text(a.get("text"), 200), number(a.get("seconds", 5), 1, 30)


def hud_message(a):
    """(estilo, textos, segundos) de um ui.message."""
    style, fields = a.get("style"), HUD_STYLES.get(a.get("style"))
    if fields is None or any(a.get(k) is not None and k not in fields for k in ("title", "detail")):
        bad()
    texts = {k: text(a[k], 300 if k == "text" else 80) for k in fields if a.get(k) is not None}
    if "text" not in texts:
        bad()
    extra = {}
    if a.get("icon") is not None:
        extra["icon"] = name(a["icon"]) if style == "toast" else bad()
    if a.get("color") is not None:
        extra["color"] = color(a["color"]) if style in HUD_COLOR else bad()
    if (a.get("amount") is None) != (style != "score"):
        bad()
    if style == "score":
        extra["amount"] = int(number(a["amount"], -999_999_999, 999_999_999))
    return style, texts, number(a.get("seconds", 5), 1, 30), extra


def name(v):
    """Nome de textura ou ícone do jogo."""
    return v if isinstance(v, str) and re.fullmatch(r"[a-z0-9_]{1,64}", v) else bad()


def hud_prompt(a, buttons):
    """(id, texto, botão, ms) de um ui.prompt; ms 0 = toque."""
    hold = number(a.get("hold", 0), 0, 10_000)
    if a.get("button") not in buttons or (hold and hold < 100):
        bad()
    return ident(a.get("id")), text(a.get("text"), 60), a["button"], int(hold)


def hud_menu(a):
    """(menu, rótulos dos botões) de um ui.menu."""
    items = a.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_ITEMS or not all(isinstance(i, dict) for i in items):
        bad()
    items = [{"id": ident(i.get("id")), "text": text(i.get("text"), 40)} for i in items]
    if len({i["id"] for i in items}) != len(items):
        bad()
    labels = a.get("labels") or {}
    if not isinstance(labels, dict) or any(k not in ("up", "down", "right", "b") for k in labels):
        bad()
    return ({"id": ident(a.get("id")), "title": text(a.get("title"), 40), "items": items},
            {k: text(v, 30) for k, v in labels.items()})


class UiProcess:
    """Inicia vita_overlay.py sob demanda. on_event(dict) é chamado em thread própria."""

    def __init__(self, pid, argv=None):
        # Empacotada (vita_bridge.exe), a sobreposição é o próprio executável.
        program = [sys.executable, "--overlay"] if getattr(sys, "frozen", False) else \
            [sys.executable, "-u", os.path.join(HERE, "vita_overlay.py")]
        self.argv = argv or [*program, "--pid", str(pid)]
        self.on_event = lambda e: None
        self.proc, self.lock, self.cond = None, threading.Lock(), threading.Condition()
        self.acks: dict[int, str] = {}
        self.n, self.closed, self.recent = 0, False, []
        self.shown: dict[str, dict] = {}
        self.ops = {"ui.show": self.show, "ui.update": self.update, "ui.hide": self.hide, "ui.clear": self.clear}

    # ---- operações ---------------------------------------------------------
    def show(self, a):
        s = screen(a)
        if s["id"] not in self.shown and len(self.shown) >= MAX_SCREENS:
            raise UiError("limit")
        self.call({"op": "show", "screen": s})
        self.shown[s["id"]] = {e["id"]: e for e in s["elements"]}

    def update(self, a):
        e = self.shown.get(ident(a.get("screen")), {}).get(ident(a.get("element")))
        if e is None:
            raise UiError("unknown_element")
        out = {"op": "update", "screen": a["screen"], "element": a["element"]}
        if e["type"] in ("text", "button") and "text" in a:
            out["text"] = text(a["text"], 300 if e["type"] == "text" else 60)
        elif e["type"] == "progress" and "value" in a:
            out["value"] = number(a["value"], -1e9, 1e9)
        else:
            bad()
        self.call(out)

    def hide(self, a):
        i = ident(a.get("id"))
        if self.shown.pop(i, None) is not None:
            self.call({"op": "hide", "id": i})

    def clear(self, _a):
        if self.shown:
            self.shown.clear()
            self.call({"op": "clear"})

    # ---- processo ----------------------------------------------------------
    def call(self, m):
        with self.lock:
            if self.closed:
                raise UiError("ui_unavailable")
            if self.proc is None or self.proc.poll() is not None:
                self.shown = {} if self.proc else self.shown  # reiniciou: as telas antigas sumiram
                if m["op"] in ("update", "hide", "clear") and self.proc:
                    raise UiError("ui_unavailable")
                self.start()
            self.n += 1
            m = {**m, "n": self.n}
            try:
                self.proc.stdin.write(json.dumps(m) + "\n")
                self.proc.stdin.flush()
            except OSError:
                raise UiError("ui_unavailable") from None
            end = time.monotonic() + ACK_TIMEOUT
            with self.cond:
                while self.n not in self.acks:
                    left = end - time.monotonic()
                    if left <= 0 or self.proc.poll() is not None:
                        raise UiError("ui_unavailable")
                    self.cond.wait(min(left, 0.2))
                error = self.acks.pop(self.n)
            if error:
                raise UiError("ui_failed")

    def start(self):
        try:
            self.proc = subprocess.Popen(self.argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError:
            raise UiError("ui_unavailable") from None
        threading.Thread(target=self.read, args=(self.proc,), daemon=True).start()

    def read(self, proc):
        for line in proc.stdout:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if "ack" in m:
                with self.cond:
                    if m["ack"] == self.n:  # um ack atrasado não serve a outro pedido
                        self.acks = {m["ack"]: m.get("error", "")}
                    self.cond.notify_all()
            elif "kind" in m and not self.closed:
                if m["kind"] == "close":
                    self.shown.pop(m["screen"], None)
                now = time.monotonic()
                self.recent = [t for t in self.recent if now - t < 1]
                if len(self.recent) < EVENTS_PER_SECOND or m["kind"] == "close":
                    self.recent.append(now)
                    self.on_event({k: m[k] for k in ("screen", "element", "kind", "value")})

    def close(self):
        self.closed = True
        p, self.proc = self.proc, None
        if p and p.poll() is None:
            try:
                p.stdin.close()
                p.wait(3)
            except (OSError, subprocess.TimeoutExpired):
                p.kill()
