"""Prompts de botão e menu do próprio jogo (docs/reverse-engineering.md, "Prompts de botão").

O prompt é um objeto do jogo (0xd00 bytes) criado e registrado como a engine faz em 0x22531f0 e 0x2254d90.
As natives _UI_PROMPT_* não servem: registrar exige a thread de script. Os objetos nunca são liberados:
são retirados da lista e reutilizados. O aperto é lido da memória do objeto, sem chamar o jogo.
"""
from __future__ import annotations

import struct
import threading
import time

from game_calls import ADD, OR_BYTE, STOP_IF_NULL, WRITE, GameCalls, Ref
from game_hud import clip

ALLOC, DESC, CTOR, REGISTER, UNREGISTER = 0x4F97130, 0x5A74910, 0x50ADA0, 0x50A080, 0x6AC820
SET_FLAG, SET_VISIBLE, SET_STANDARD, SET_HOLD, ADD_ACTION = 0x508870, 0x5088F0, 0x509FF0, 0x22DBB20, 0x508D50
SET_PRIORITY, SET_STRING, FIND_ACTION = 0x22DB790, 0x79E350, 0xB1B050
MANAGER, ACTIONS = 0x9E25800, 0xAB77B90                     # globais
SIZE, O_ACTION_COUNT, O_TEXT, O_TEXT_HASH, O_DIRTY = 0xD00, 0x40, 0xB50, 0xB60, 0x124
O_PRESSED, O_HANDLER, H_DONE = 0xC18, 0xC40, 0x11
PRIORITY = 3000   # o valor alto da engine (0x22532f0); os prompts comuns usam 1000 e 2000
SET_EXCLUSIVE = 0x4BD72C0   # handler SET_INPUT_EXCLUSIVE, vale um quadro
MAX_PROMPTS, EVENTS_PER_SECOND, POLL, ARM = 8, 10, 0.01, 0.4   # ARM: o jogo leva quadros até ler o botão
# INPUT_CONTEXT_A/B/X/Y/LT/RT, INTERACT_OPTION1/2 e CONTEXT/CONTEXT_SECONDARY: de toque, a pé e em veículo.
# Outras ações dos mesmos direcionais só valem depois de ~0,3 s de aperto ou só em veículo.
BUTTONS = {"a": 0x5181713D, "b": 0x3B24C470, "x": 0xE3BF959B, "y": 0xD51B784F, "lt": 0xC13A6564, "rt": 0x07B8BEAF,
           "up": 0x760A9C6F, "down": 0x84543902, "right": 0xB73BCA77, "left": 0xF19BE385}


class Prompt:
    def __init__(self, obj, hold):
        self.obj, self.hold, self.ms, self.down, self.armed, self.on_press = obj, hold, 0, False, 0.0, None


class GamePrompts:
    def __init__(self, engine, calls=None):
        self.engine, self.calls = engine, calls or GameCalls(engine)
        self.lock = self.calls.lock   # um só dono dos quadros de chamada
        self.shown: dict[str, Prompt] = {}
        self.free: list[Prompt] = []
        self.actions: dict[str, tuple[int, int]] = {}
        self.recent: list[float] = []
        self.thread, self.stopped = None, threading.Event()

    # ---- jogo --------------------------------------------------------------
    def action(self, button):
        if button not in self.actions:
            f, p = self.calls.frame(), self.engine.p
            out = f.slot()
            f.call(FIND_ACTION, p.g.base + ACTIONS, out, BUTTONS[button])
            if not self.calls.run(f):
                return None
            index, kind = struct.unpack("<HB", p.g.read(out, 8)[:3])
            if not index:
                return None
            self.actions[button] = index, kind
        return self.actions[button]

    def obtain(self, hold):
        for i, prompt in enumerate(self.free):
            if prompt.hold == hold:
                return self.free.pop(i)
        f = self.calls.frame()
        obj, desc = f.slot(), f.mem(bytes(0x200))
        f.call(ALLOC, SIZE, to=obj)
        f.call(STOP_IF_NULL, Ref(obj))
        f.call(DESC, desc)
        f.call(CTOR, Ref(obj), desc)
        f.call(SET_FLAG, Ref(obj), 0, 1)
        f.call(SET_FLAG, Ref(obj), 1, 1)
        return Prompt(self.engine.p.q(obj), hold) if self.calls.run(f) else None

    def show(self, name, text, button, hold_ms, on_press):
        """True exibido, False recusado, None sem resposta, "limit" se há prompts demais."""
        with self.lock:
            if name not in self.shown and len(self.shown) >= MAX_PROMPTS:
                return "limit"
            action = self.action(button)
            if action is None:
                return False
            if name in self.shown:
                self.hide(name)
            prompt = self.obtain(bool(hold_ms))
            if prompt is None:
                return None
            f, p, o = self.calls.frame(), self.engine.p, prompt.obj
            f.call(WRITE, o, O_ACTION_COUNT, 0)
            f.call(ADD_ACTION, o, *action)
            if not hold_ms:
                f.call(SET_STANDARD, o, 0)
            elif prompt.ms != hold_ms:
                f.call(SET_HOLD, o, hold_ms)
            f.call(SET_STRING, o + O_TEXT, f.text(clip(text)))
            f.call(WRITE, o, O_TEXT_HASH, 1)
            f.call(OR_BYTE, o, O_DIRTY, 2)
            f.call(SET_PRIORITY, o, PRIORITY)
            f.call(SET_FLAG, o, 0, 1)
            f.call(SET_VISIBLE, o, 1)
            f.call(REGISTER, Ref(p.g.base + MANAGER), o)
            # Sem resposta ele ainda pode aparecer: fica na lista para ser retirado.
            prompt.ms, prompt.down, prompt.on_press = hold_ms, True, on_press
            prompt.armed = float("inf")
            self.shown[name] = prompt
            done = self.calls.run(f)
            prompt.armed = time.monotonic() + ARM
            self.start()
            return done

    def hide(self, name):
        with self.lock:
            prompt = self.shown.get(name)
            if prompt is None:
                return True
            f = self.calls.frame()
            f.call(UNREGISTER, Ref(self.engine.p.g.base + MANAGER), prompt.obj)
            done = self.calls.run(f)
            if done:
                del self.shown[name]
                self.free.append(prompt)
            return done

    # ---- leitura -------------------------------------------------------------
    def pressed(self, prompt):
        g = self.engine.p.g
        if not prompt.hold:
            return g.read(prompt.obj + O_PRESSED, 1)[0] & 0xF != 0
        handler, = struct.unpack("<Q", g.read(prompt.obj + O_HANDLER, 8))
        return bool(handler) and g.read(handler + H_DONE, 1)[0] & 1 != 0

    def poll(self):
        """Uma leitura; devolve os avisos a chamar. O aperto que já vinha de antes não conta."""
        out = []
        for prompt in list(self.shown.values()):   # sem a trava: uma chamada lenta não pode perder apertos
            try:
                down = self.pressed(prompt)
            except OSError:
                continue
            now = time.monotonic()
            if down and not prompt.down and now >= prompt.armed:
                self.recent = [t for t in self.recent if now - t < 1]
                if len(self.recent) < EVENTS_PER_SECOND:
                    self.recent.append(now)
                    out.append(prompt.on_press)
            prompt.down = down
        return out

    def start(self):
        if self.thread is None and not self.stopped.is_set():
            self.thread = threading.Thread(target=self.loop, daemon=True)
            self.thread.start()

    def loop(self):
        while not self.stopped.wait(POLL):
            for on_press in self.poll():
                try:
                    on_press()
                except (OSError, BlockingIOError, RuntimeError):
                    pass  # fila cheia ou jogo fechando: o próximo aperto tenta de novo

    def clear(self):
        done = True
        for name in list(self.shown):
            done = self.hide(name) and done
        return done

    def close(self):
        self.stopped.set()
        self.clear()


class GameMenu:
    """Menu na caixa de ajuda do jogo, com os direcionais. Um por vez."""
    VISIBLE, SECONDS, COLOR = 8, 3600.0, "#ff74a6"
    LABELS = {"up": "Previous", "down": "Next", "right": "Select", "b": "Close"}

    def __init__(self, hud, prompts):
        self.hud, self.prompts, self.lock = hud, prompts, prompts.lock
        self.menu, self.index, self.box, self.on_event = None, 0, 0, lambda *_: None

    def lines(self):
        items = self.menu["items"]
        first = min(max(0, self.index - self.VISIBLE // 2), max(0, len(items) - self.VISIBLE))
        out = [f"<b>{safe(self.menu['title'])}</b>"]
        for i, item in enumerate(items[first:first + self.VISIBLE], first):
            t = safe(item["text"])
            out.append(f'<b><font color="{self.COLOR}">{t}</font></b>' if i == self.index else t)
        if len(items) > self.VISIBLE:
            out.append(f"{self.index + 1}/{len(items)}")
        return "\n".join(out)

    def draw(self):
        old, done = self.box, self.hud.feed("help", {"text": self.lines()}, self.SECONDS, raw=True)
        self.box = self.hud.last_id if done else 0
        if old:
            self.hud.cancel("help", old)
        return done

    def show(self, menu, labels):
        with self.lock:
            self.hide()
            self.menu, self.index = menu, 0
            done = self.draw()
            for button, action in (("up", self.up), ("down", self.down), ("right", self.select), ("b", self.closed)):
                if done is True:
                    done = self.prompts.show("menu-" + button, labels.get(button) or self.LABELS[button], button, 0, action)
            if done is not True:
                self.hide()
            else:
                threading.Thread(target=self.keep_exclusive, args=(menu,), daemon=True).start()
            return done

    def keep_exclusive(self, menu):
        """Enquanto o menu está aberto o jogo não usa os mesmos botões (o direcional abriria o celular)."""
        while self.menu is menu and not self.prompts.stopped.is_set():
            try:
                with self.lock:
                    f = self.prompts.calls.frame()
                    for button in self.LABELS:
                        f.native(SET_EXCLUSIVE, struct.pack("<QQ", 0, BUTTONS[button]))
                    done = self.prompts.calls.run(f, 1.0)
                while done is None and self.prompts.calls.waiting():   # jogo pausado: não encher a fila
                    time.sleep(0.1)
            except (OSError, BlockingIOError, RuntimeError):
                pass
            time.sleep(0.005)

    def hide(self):
        with self.lock:
            self.menu = None
            done = True
            for button in self.LABELS:
                done = self.prompts.hide("menu-" + button) and done
            if self.box:
                done = self.hud.cancel("help", self.box) and done
                self.box = 0
            return done

    def move(self, by):
        with self.lock:
            if self.menu:
                self.index = (self.index + by) % len(self.menu["items"])
                self.draw()

    def up(self):
        self.move(-1)

    def down(self):
        self.move(1)

    def select(self):
        with self.lock:
            if not self.menu:
                return
            menu, item = self.menu["id"], self.menu["items"][self.index]["id"]
        self.on_event(menu, item, "click")

    def closed(self):
        with self.lock:
            if not self.menu:
                return
            menu = self.menu["id"]
            self.hide()
        self.on_event(menu, "", "close")


def safe(text):
    """Texto do script sem marcação."""
    return clip(text).decode("utf-8")
