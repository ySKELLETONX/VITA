"""Piloto automático do prólogo pelo mecanismo do próprio jogo "Pular checkpoint".

Observado em 27/11/2026 (build e95020b2...): ao falhar um trecho do prólogo o
jogo mostra "FRACASSOU" com as opções Repetir checkpoint (A), Pular checkpoint
(X) e Reiniciar missão (Y). Apertar X avançou para o trecho seguinte.

Este script:
- injeta input somente no buffer de saída da função HLE `gamepad_state` do
  VIctory (PadState: buttons +0, left_trigger +4, right_trigger +8,
  left_x +12, left_y +16), sem natives nem escrita em estado do jogo;
- dirige com acelerador/analógico e direção alternada até ocorrer uma falha;
- detecta a tela de falha pelo texto vermelho no centro da janela e aperta X;
- grava capturas periódicas e registra mudanças nos saves do perfil.

Use somente num perfil isolado (o progresso do perfil muda).
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import os
import time
from pathlib import Path

import frida
from PIL import Image

IMAGE = "victory-image-b99f876b74d4a77f.dll"
X_BUTTON = 0x10
A_BUTTON = 0x04

JS = r"""
const title = Process.enumerateModules().find(m => m.name === '%IMAGE%');
const fa = title.base.add(0x6793f10).readPointer();
const out = Memory.alloc(8); out.writePointer(ptr(0));
new NativeFunction(fa,'int',['pointer'],'win64')(out); const obj = out.readPointer();
const cur = new NativeFunction(obj.readPointer().add(0x20).readPointer(),'int',['pointer','uint','pointer','pointer'],'win64');
const ro = Memory.alloc(8); ro.writePointer(ptr(0)); cur(obj,0x40000,ptr(0),ro); const rd = ro.readPointer();
const method = rd.readPointer().add(0xb0).readPointer();
new NativeFunction(rd.readPointer().add(0x10).readPointer(),'uint',['pointer'],'win64')(rd);
let st = null;
const h = Interceptor.attach(method, { onEnter(a){this.o=a[1];}, onLeave(r){
  if (st === null || (r.toUInt32()&0xff)===0 || this.o.isNull()) return;
  this.o.writeU32(st.b); this.o.add(4).writeFloat(st.lt); this.o.add(8).writeFloat(st.rt);
  this.o.add(12).writeFloat(st.lx); this.o.add(16).writeFloat(st.ly);
  this.o.add(20).writeFloat(st.rx); this.o.add(24).writeFloat(st.ry);
}});
rpc.exports = {
  set(b, lt, rt, lx, ly, rx, ry) { st = {b, lt, rt, lx, ly, rx: rx || 0, ry: ry || 0}; },
  release() { st = null; },
  detach() { st = null; h.detach(); return true; },
};
"""


class RECT(ctypes.Structure):
    _fields_ = [("l", wt.LONG), ("t", wt.LONG), ("r", wt.LONG), ("b", wt.LONG)]


def window_of(pid: int):
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(hwnd):
            n = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, n, 256)
            if n.value.startswith("Americas"):
                found.append(hwnd)
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else None


def grab(hwnd):
    """Captura o conteúdo da janela via PrintWindow (funciona com a janela encoberta)."""
    u = ctypes.windll.user32; g = ctypes.windll.gdi32
    r = wt.RECT(); u.GetClientRect(hwnd, ctypes.byref(r)); w, h = r.right, r.bottom
    if w <= 0 or h <= 0:
        return None
    hdc = u.GetDC(hwnd); mdc = g.CreateCompatibleDC(hdc); bmp = g.CreateCompatibleBitmap(hdc, w, h); g.SelectObject(mdc, bmp)
    u.PrintWindow(hwnd, mdc, 3)  # PW_CLIENTONLY | PW_RENDERFULLCONTENT

    class BIH(ctypes.Structure):
        _fields_ = [("s", wt.DWORD), ("w", wt.LONG), ("h", wt.LONG), ("p", wt.WORD), ("b", wt.WORD), ("c", wt.DWORD),
                    ("si", wt.DWORD), ("x", wt.LONG), ("y", wt.LONG), ("u", wt.DWORD), ("i", wt.DWORD)]
    bi = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0); buf = ctypes.create_string_buffer(w * h * 4)
    g.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    g.DeleteObject(bmp); g.DeleteDC(mdc); u.ReleaseDC(hwnd, hdc)
    return Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB")


def failed(img) -> bool:
    w, h = img.size
    band = img.crop((int(w * 0.25), int(h * 0.36), int(w * 0.75), int(h * 0.52))).resize((200, 40))
    px = list(band.getdata())
    red = sum(1 for r, g, b in px if r > 170 and g < 90 and b < 100)
    dark = sum(1 for r, g, b in px if r + g + b < 60)
    return red > 0.04 * len(px) and dark > 0.4 * len(px)


def route_steer(img):
    """Direção para a rota rosa do minimapa (o minimapa gira com o jogador).

    Geometria medida numa janela 1834x1032: caixa x 3%-18%, y 82%-97%; seta do
    jogador em (9,9% da largura, 93,3% da altura). Retorna lx em [-1, 1] ou None.
    """
    w, h = img.size
    ax, ay = int(w * 0.0987), int(h * 0.933)
    box = (int(w * 0.02), int(h * 0.815), int(w * 0.18), int(h * 0.97))
    mm = img.crop(box)
    px = mm.load(); mw, mh = mm.size
    sx = sy = n = 0
    bx = bn = 0
    for y in range(0, mh, 2):
        for x in range(0, mw, 2):
            r, g, b = px[x, y]
            if r > 200 and 60 < g < 160 and b > 120:
                dx, dy = x + box[0] - ax, y + box[1] - ay
                d = (dx * dx + dy * dy) ** 0.5
                if 12 < d < 90 and dy < 8:
                    sx += dx / d; sy += dy / d; n += 1
                elif 12 < d < 120:
                    bx += dx; bn += 1
    if n < 3:
        if bn >= 3:  # rota só atrás: virar totalmente para o lado dela
            return 1.0 if bx >= 0 else -1.0
        return None
    import math
    ang = math.degrees(math.atan2(sx, -sy))  # 0 = em frente, + = direita
    return max(-1.0, min(1.0, ang / 45.0))


def saves_state(root: Path):
    out = {}
    for m in root.rglob("manifest"):
        out[str(m.parent.relative_to(root))] = m.stat().st_mtime
    return out


import subprocess
import unicodedata

LB, RB, A_BTN, B_BTN, Y_BTN, MENU = 0x400, 0x800, 0x04, 0x08, 0x20, 0x01


def norm(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


class Ocr:
    def __init__(self):
        script = str(Path(__file__).with_name("ocr_server.ps1"))
        self.p = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1)

    def read(self, path: str) -> str:
        self.p.stdin.write(path + "\n"); self.p.stdin.flush()
        lines = []
        while True:
            line = self.p.stdout.readline()
            if not line or line.strip() == "<<END>>":
                break
            lines.append(line.strip())
        return "\n".join(lines)

    def close(self):
        try:
            self.p.stdin.close(); self.p.wait(5)
        except Exception:
            self.p.kill()


def letterbox(img) -> bool:
    """Cinemática: faixas pretas no topo e na base."""
    w, h = img.size
    def dark(y0, y1):
        band = img.crop((0, int(h * y0), w, int(h * y1))).resize((64, 4))
        return all(r + g + b < 30 for r, g, b in band.getdata())
    return dark(0.0, 0.04) and dark(0.96, 1.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--profile", required=True, help="raiz do perfil isolado (contém data/<title>/saves)")
    ap.add_argument("--minutes", type=float, default=20)
    ap.add_argument("--shots", required=True)
    a = ap.parse_args()

    shots = Path(a.shots); shots.mkdir(parents=True, exist_ok=True)
    saves_root = Path(a.profile) / "data" / "7952987A" / "saves"
    log = open(shots / "autopilot.jsonl", "a", encoding="utf-8")

    def event(**kw):
        kw["t"] = round(time.time(), 1)
        log.write(json.dumps(kw, ensure_ascii=False) + "\n"); log.flush()
        print(json.dumps(kw, ensure_ascii=False), flush=True)

    hwnd = window_of(a.pid)
    if not hwnd:
        raise SystemExit("janela do jogo não encontrada")
    session = frida.attach(a.pid)
    script = session.create_script(JS.replace("%IMAGE%", IMAGE))
    script.load()
    api = script.exports_sync
    ocr = Ocr()
    frames = shots / "_ocr"; frames.mkdir(exist_ok=True)
    frame_n = 0

    def press(buttons, secs=0.4, lt=0.0, rt=0.0, lx=0.0, ly=0.0):
        api.set(buttons, lt, rt, lx, ly); time.sleep(secs); api.release(); time.sleep(0.3)

    before = saves_state(saves_root)
    t0 = time.time(); last_shot = 0.0; fails = 0; steer = 1.0; last_steer = t0
    last_hint = ""; hint_since = t0; probe = 0
    probes = [(A_BTN, 0.4), (X_BUTTON, 0.4), (Y_BTN, 1.2), (RB, 0.4), (B_BTN, 0.4), (LB, 2.0)]
    try:
        while time.time() - t0 < a.minutes * 60:
            img = grab(hwnd)
            if img is None:
                event(kind="window_gone"); break
            now = time.time()
            if now - last_shot > 30:
                img.resize((img.width // 2, img.height // 2)).save(shots / f"{int(now - t0):05d}.png"); last_shot = now
            if failed(img):
                fails += 1
                img.resize((img.width // 2, img.height // 2)).save(shots / f"fail-{fails:03d}.png")
                event(kind="fail_screen", n=fails)
                api.release(); time.sleep(1.0); press(X_BUTTON)
                event(kind="pressed_skip_checkpoint"); time.sleep(10)
                continue
            if letterbox(img):
                api.release(); time.sleep(1.0)
                continue
            w, h = img.size
            # Um arquivo por quadro: o OCR pode manter o anterior aberto por um instante.
            frame_n += 1
            frame_path = str(frames / f"{frame_n:06d}.png")
            img.crop((int(w * 0.2), int(h * 0.86), int(w * 0.8), h)).save(frame_path)
            hint = norm(ocr.read(frame_path))
            for old in frames.glob("*.png"):
                if old.name < f"{frame_n - 5:06d}.png":
                    try:
                        old.unlink()
                    except OSError:
                        pass
            if hint != last_hint:
                last_hint, hint_since, probe = hint, now, 0
                if hint:
                    event(kind="hint", text=hint)
            action = None
            if "inventario" in hint:
                action = "hold_lb"; api.set(LB, 0, 0, 0, 0); time.sleep(2.2); api.release()
            elif "binocul" in hint or ("selecionar" in hint and "use" in hint):
                action = "wheel_binoculars"
                # Observado: com LB mantido, analógico direito para baixo-direita seleciona BINÓCULOS.
                api.set(LB, 0, 0, 0, 0); time.sleep(1.2)
                api.set(LB, 0, 0, 0, 0, 0.7, -0.7); time.sleep(1.5)
                api.set(LB, 0, 0, 0, 0); time.sleep(0.2); api.release()
            elif "observar" in hint or "mirar" in hint:
                action = "hold_lt"; api.set(0, 1.0, 0, 0, 0); time.sleep(4); api.release()
            elif hint and now - hint_since > 8:
                b, secs = probes[probe % len(probes)]; probe += 1
                action = f"probe_{b:#x}"; press(b, secs)
            if action:
                event(kind="action", action=action)
                continue
            s = route_steer(img)
            if s is None:
                if now - last_steer > 6:
                    steer = -steer; last_steer = now
                lx, throttle = 0.3 * steer, 0.5
            else:
                lx, throttle = s, (0.6 if abs(s) > 0.6 else 0.9)
            api.set(0, 0.0, throttle, lx, throttle)
            cur = saves_state(saves_root)
            if cur != before:
                event(kind="saves_changed", changed=sorted(k for k in cur if before.get(k) != cur[k]))
                before = cur
            time.sleep(0.3)
    finally:
        try:
            api.detach()
        except Exception:
            pass
        session.detach(); ocr.close()
        event(kind="stopped", fails=fails, hook_detached=True)


if __name__ == "__main__":
    main()
