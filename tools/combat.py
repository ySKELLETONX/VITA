"""Arma na mão e dano entre jogadores (protocolo v8, build e95020b2...).

A arma do jogador local é lida por GET_CURRENT_PED_WEAPON (0x4a82950). Para o clone de outro
jogador, a coleção que entrega a arma é dada por 0x4a87ea0 (weapons_e95020b2.json, lido no jogo em
30/11/2026: só as armas que uma coleção conhecida entrega). Dano: quem atira informa a vida que o
clone perdeu no jogo dele; o servidor confere sala, distância e limite, e o jogo do alvo aplica.
"""
from __future__ import annotations

import json
import os
import struct

IS_SHOOTING, SHOOT_AT = 0x4BD1930, 0x4BDBE60
GET_CURRENT_WEAPON, GIVE_COLLECTION, SET_CURRENT_WEAPON, DAMAGE_PED = 0x4A82950, 0x4A87EA0, 0x4A8ECA0, 0x4BD88B0
UNARMED, LOADOUT = 0x5595784F, 0x066532DD
READ_PERIOD, GIVE_RETRY = 0.5, 4.0
FIRE_READ, FIRE_HOLD, FIRE_EVERY, FIRE_RANGE = 0.1, 0.3, 0.25, 40.0


def load_table(path=None):
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "weapons_e95020b2.json")
    with open(path, encoding="utf-8") as f:
        return {int(k, 16): int(v, 16) for k, v in json.load(f)["weapon_to_collection"].items()}


class Combat:
    def __init__(self, engine, table=None):
        self.e, self.g = engine, engine.p.g
        self.table = load_table() if table is None else table
        self.buffer = None
        self.weapon = None            # hash da arma local
        self.read_at = -1e9
        self.given: dict[int, tuple] = {}   # clone -> (arma, quando)
        self.fired_at = self.fire_read = -1e9
        self.fire_ticket = None             # leitura de IS_PED_SHOOTING ainda na fila
        self.shot: dict[int, float] = {}    # clone -> último disparo reproduzido

    def current(self, ped, timeout=0.4):
        """Hash da arma na mão, ou None se não leu a tempo."""
        p = self.e.p
        if self.buffer is None:
            self.buffer = p.alloc(0x1000)
        p.write(self.buffer, bytes(16))
        a = bytes(16) + struct.pack("<Qqq", self.buffer, 0, 1)
        if not self.e.wait(self.e.post(ped, 1, self.g.base + GET_CURRENT_WEAPON, a, 0, 5), timeout):
            return None
        return struct.unpack("<I", self.g.read(self.buffer, 4))[0]

    def update(self, now):
        if now - self.read_at >= READ_PERIOD:
            self.read_at = now
            w = self.current(self.g.ped())
            if w is not None:
                self.weapon = w
        return self.weapon

    def shooting(self, now) -> bool:
        """O jogador local atirou há pouco. Não bloqueia: lê o resultado do pedido anterior."""
        if self.fire_ticket is not None:
            entry, done, skip = self.fire_ticket
            d, s = struct.unpack("<2Q", self.g.read(entry + 0x38, 16))
            if (d, s) != (done, skip):
                if d != done and struct.unpack("<I", self.g.read(entry + 0x70, 4))[0] & 0xFF:
                    self.fired_at = now
                self.fire_ticket = None
        if self.fire_ticket is None and now - self.fire_read >= FIRE_READ and self.weapon not in (None, UNARMED):
            self.fire_read = now
            self.fire_ticket = self.e.post(self.g.ped(), 1, self.g.base + IS_SHOOTING, bytes(16), 0, 2)
        return now - self.fired_at < FIRE_HOLD

    def fire(self, clone, at, now):
        """Disparo do clone (--clone-shots). Em dois ensaios diretos não feriu; num terceiro a vida do jogador
        caiu por causa não identificada, por isso fica desligado por padrão."""
        if now - self.shot.get(clone, -1e9) >= FIRE_EVERY and clone in self.given and self.given[clone][0] != UNARMED:
            a = struct.pack("<3fI", *at, 0) + struct.pack("<qfIqfI", 1, 1.0, 0, 0, 1.0, 0)
            if self.e.post(clone, 1, self.g.base + SHOOT_AT, bytes(16) + a, 0, 8) is not None:
                self.shot[clone] = now

    def arm(self, clone, weapon: int, now):
        """Deixa o clone com a arma do jogador; armas sem coleção conhecida viram mãos vazias."""
        if weapon != UNARMED and weapon not in self.table:
            weapon = UNARMED
        had, at = self.given.get(clone, (UNARMED, -1e9))
        if had == weapon or now - at < GIVE_RETRY / 4:
            return
        if weapon == UNARMED:
            a = struct.pack("<6q", UNARMED, 1, 0, 0, 0, 4)
            t = self.e.post(clone, 1, self.g.base + SET_CURRENT_WEAPON, bytes(16) + a, 0, 8)
        else:
            a = struct.pack("<qq", self.table[weapon], LOADOUT)
            t = self.e.post(clone, 1, self.g.base + GIVE_COLLECTION, bytes(16) + a, 0, 4)
        if t is not None:
            self.given[clone] = (weapon, now)

    def forget(self, clone):
        self.given.pop(clone, None)
        self.shot.pop(clone, None)

    def hurt(self, amount: int):
        """Aplica no jogador local o dano que outro cliente informou."""
        a = struct.pack("<qq16xqq", max(1, min(10000, amount)), 0, 1, -1)
        return self.e.post(self.g.ped(), 1, self.g.base + DAMAGE_PED, bytes(16) + a, 0, 8) is not None
