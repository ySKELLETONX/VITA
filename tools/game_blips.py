"""Ícones (blips) no mapa do próprio jogo (docs/reverse-engineering.md, "Blips").

Criados por 0xc1c150(gerente, estilo, posição), como a engine faz; as natives BLIP_ADD_* exigem a thread de
script. O nome aceita texto livre. Existem só no jogo deste jogador e são removidos no fim da sessão.
"""
from __future__ import annotations

import struct

from game_calls import READ, STOP_IF_NULL, GameCalls, Ref
from game_hud import clip, joaat

NEW, COPY, MANAGER, ADD, FIND, REMOVE = 0x4F97130, 0x5F40560, 0xC1A840, 0xC1C150, 0xC1A850, 0x1F13D0
SET_SPRITE, NAME_NEW, SET_NAME, NAME_FREE = 0xC1BA00, 0x375E010, 0xC1B770, 0xC1B950
SET_COORDS, SET_SCALE = 0x44C28C0, 0x44BCE30     # handlers SET_BLIP_COORDS e SET_BLIP_SCALE
POINT_VTABLE, POINT_FLAGS, O_ID = 0x66E0090, 0x168, 0x140
STYLES = ("friendly", "objective", "companion", "mission", "neutral")   # vistos no radar
MAX_BLIPS = 64


class GameBlips:
    def __init__(self, engine, calls=None):
        self.engine, self.calls = engine, calls or GameCalls(engine)
        self.blips: dict[int, int] = {}   # handle -> id do jogo
        self.next = 0

    def change(self, f, blip, name=None, sprite=None):
        if sprite:
            f.call(SET_SPRITE, Ref(blip), joaat(sprite), 0)
        if name:
            obj = f.mem(bytes(32))
            f.call(NAME_NEW, obj, f.text(clip(name)), 1)
            f.call(SET_NAME, Ref(blip), obj)
            f.call(NAME_FREE, obj)

    def create(self, style, pos, name=None, sprite=None, scale=None):
        """Handle, False se o jogo recusou, None sem resposta."""
        with self.calls.lock:
            f, p = self.calls.frame(), self.engine.p
            point, blip, mgr, ident = f.slot(), f.slot(), f.slot(), f.slot()
            f.call(NEW, 0x20, to=point)
            f.call(STOP_IF_NULL, Ref(point))
            f.call(COPY, Ref(point), f.mem(struct.pack("<QHHI4f", p.g.base + POINT_VTABLE, POINT_FLAGS, 0, 0, *pos, 0)), 0x20)
            f.call(MANAGER, to=mgr)
            f.call(ADD, Ref(mgr), joaat("blip_style_" + style), point, to=blip)
            f.call(STOP_IF_NULL, Ref(blip))
            f.call(READ, Ref(blip), O_ID, to=ident)
            self.change(f, blip, name, sprite)
            done = self.calls.run(f)
            if not done:
                return done
            self.next += 1
            self.blips[self.next] = p.q(ident) & 0xFFFFFFFF
        if scale is not None:
            self.update(self.next, scale=scale)
        return self.next

    def update(self, handle, pos=None, name=None, sprite=None, scale=None):
        """True, False se o blip não existe mais, None sem resposta."""
        ident = self.blips[handle]
        with self.calls.lock:
            f = self.calls.frame()
            mgr, blip = f.slot(), f.slot()
            f.call(MANAGER, to=mgr)
            f.call(FIND, Ref(mgr), ident, to=blip)
            f.call(STOP_IF_NULL, Ref(blip))
            self.change(f, blip, name, sprite)
            if pos is not None:
                f.native(SET_COORDS, struct.pack("<Q4f", ident, *pos, 0))
            if scale is not None:
                f.native(SET_SCALE, struct.pack("<QfI", ident, scale, 0))
            return self.calls.run(f)

    def delete(self, handle):
        with self.calls.lock:
            f = self.calls.frame()
            mgr = f.slot()
            f.call(MANAGER, to=mgr)
            f.call(REMOVE, Ref(mgr), self.blips[handle])
            done = self.calls.run(f)
            if done:
                del self.blips[handle]
            return done

    def clear(self):
        for handle in list(self.blips):
            self.delete(handle)
