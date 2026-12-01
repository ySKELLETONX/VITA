"""Mundo do jogo: hora, clima, vento, densidade, polícia e limpeza de área (build e95020b2...).

Natives com handler desmontado em docs/reverse-engineering.md ("Mundo compartilhado"); só
recebem valores (nenhuma entidade, salvo SET_DISABLE_WANTED, que recebe o ped):

- hora: 0x3cd69a0(h, m, s, avisar); relógio lido da memória; a pausa grava o byte que PAUSE_CLOCK
  grava (0x29974e0). PAUSE_CLOCK em si exige uma thread de script e derrubou o jogo em 30/11/2026;
- clima: 0x3e920d0(tipo, fixar, aplicar, transição, segundos, bool, bool); estado lido da memória;
- vento: mínimo, máximo e direção da ficha do clima ativo (0x6e7820, 0x1d90740); SET_WIND_SPEED
  0x3e921a0 não teve efeito;
- polícia: 0x3e91860(ped, desligar) grava o bit 5 de info+0x14 do jogador;
- área: 0x3e82f40(centro, raio, opções).

O limite de procurado é restaurado pelo jogo: um trecho nativo, encadeado no método por quadro
do stub do Teleporter, grava os globais a cada quadro enquanto ligado.
"""
from __future__ import annotations

import math
import struct

SET_CLOCK_TIME = 0x3CD69A0
SET_WEATHER, CLEAR_PERSIST = 0x3E920D0, 0x3E83470
DISABLE_WANTED, CLEAR_AREA, SET_MAX_WANTED = 0x3E91860, 0x3E82F40, 0x3E90B70
# globais lidos (destinos rip-relativos dos próprios handlers)
CLOCK_HOURS = 0x3CE3136 + 0x6E79C9A
CLOCK_PAUSED = 0x29974E6 + 0x6948B4B
WEATHER_PREV, WEATHER_NEXT = 0x3EAF0F6 + 0x6C9709A, 0x3EAF10D + 0x6C97087
WEATHER_LIST, WEATHER_BLEND = 0x3EAF0FD + 0x6C96DBB, 0x3EAF11F + 0x6C97079
WEATHER_COUNT = 0x1CD523E + 0x8E70C42
WEATHER_ALIAS_COUNT, WEATHER_ALIAS = 0x1CD5216 + 0x8E70CBE, 0x1CD5222 + 0x8E70CB6
# Fatores de densidade multiplicados nos leitores (0x513f300, 0x4f566a0, 0x4ed4f00, 0xe9f40,
# 0x4ea85a0) que o jogo não repõe; os das natives *_THIS_FRAME voltam a 1 antes da leitura.
DENSITY = {"vehicles": 0xA4A7D40, "parked": 0xA4A7D3C, "peds": 0x6DD5870, "scenario": 0x6DD5878, "ambient": 0x6DD58A0}
# nível e score máximos de procurado (0x582f080), que o jogo restaura; gravados a cada quadro
MAX_LEVEL, MAX_SCORE = 0x582F08C + 0x47F1640, 0x582F09D + 0x47F162B
FRAME = (MAX_LEVEL, MAX_SCORE)
# vento vivo: direção x, y, z e velocidade, recalculados a cada quadro (0x6e7880)
WIND_LIVE = 0x9FEFFC0
MAGIC, OLD_MAGIC = 0x56495441574F524E, (0x56495441574F524C, 0x56495441574F524D)
# tabela: +0 método original, +8 magic, +0x10 quadros, +0x18 ligado, +0x20 n x{endereço u64, valor u32, usar u32}
CLEAR_FLAGS = {"pedestrians": 0x1, "vehicles": 0x2}


def frame_code(table: int) -> bytes:
    """Executado por quadro antes do método original; preserva rax, rcx, rdx e flags."""
    c = bytearray(bytes.fromhex("9c505152"))             # pushfq; push rax; push rcx; push rdx
    c += b"\x48\xb8" + struct.pack("<Q", table)           # mov rax, tabela
    c += bytes.fromhex("48ff4010")                        # inc qword [rax+10h]
    c += bytes.fromhex("83781800")                        # cmp dword [rax+18h],0
    body = bytearray()
    for i in range(len(FRAME)):
        o = 0x20 + i * 16
        body += bytes([0x83, 0x78, o + 12, 0])            # cmp dword [rax+o+12],0
        body += bytes.fromhex("7409")                     # je +9
        body += bytes([0x48, 0x8B, 0x48, o])              # mov rcx,[rax+o]
        body += bytes([0x8B, 0x50, o + 8])                # mov edx,[rax+o+8]
        body += bytes.fromhex("8911")                     # mov [rcx],edx
    c += bytes([0x74, len(body)]) + body                  # je fim
    c += bytes.fromhex("5a59589d")                        # pop rdx; pop rcx; pop rax; popfq
    c += bytes.fromhex("ff2500000000") + struct.pack("<Q", 0)  # jmp [rip]: original, gravado ao instalar
    return bytes(c)


class WorldEngine:
    """Chamadas e leituras; `engine` é o player_teleport.Teleporter da mesma instância."""

    def __init__(self, engine):
        self.e, self.g = engine, engine.p.g
        self.table = None
        self.thunk = None
        self.held: dict[int, int] = {}
        self.wind_saved: dict[int, bytes] = {}             # ficha de clima -> vento do jogo
        self.max_wanted = None                             # (nível, score) do jogo, para devolver

    # ---- leitura -----------------------------------------------------------
    def _n(self, fmt, rva):
        return struct.unpack(fmt, self.g.read(self.g.base + rva, struct.calcsize(fmt)))[0]

    def clock(self):
        """(hora, minuto, segundo) do relógio do jogo."""
        h, m, s = struct.unpack("<3i", self.g.read(self.g.base + CLOCK_HOURS, 12))
        return h, m, s

    def weather(self):
        """(tipo anterior, tipo seguinte, mistura 0..1); hashes u32."""
        lst = self._n("<Q", WEATHER_LIST)
        n = self._n("<I", WEATHER_COUNT)
        out = []
        for rva in (WEATHER_PREV, WEATHER_NEXT):
            i = self._n("<I", rva)
            out.append(struct.unpack("<I", self.g.read(lst + i * 0x38, 4))[0] if lst and i < n < 1000 else None)
        return out[0], out[1], self._n("<f", WEATHER_BLEND)

    def weather_types(self):
        lst, n = self._n("<Q", WEATHER_LIST), self._n("<I", WEATHER_COUNT)
        return [struct.unpack("<I", self.g.read(lst + i * 0x38, 4))[0] for i in range(n)] if n < 1000 else []

    def density(self):
        return {k: self._n("<f", v) for k, v in DENSITY.items()}

    # ---- chamadas ----------------------------------------------------------
    def call(self, handler, args: bytes, nargs, timeout=2.0) -> bool:
        """Native sem entidade: um salto tira a referência que o stub põe nos 16 primeiros bytes."""
        from vita_engine_api import THUNK
        p = self.e.p
        if self.thunk is None:
            self.thunk = p.alloc(0x1000)
            p.write(self.thunk, THUNK)
        t = self.e.post(p.ped(), 1, self.thunk, bytes(16) + struct.pack("<Q", p.g.base + handler) + args, 0, nargs)
        return self.e.wait(t, timeout)

    def call_value(self, handler, args: bytes, nargs, timeout=2.0):
        """Como call(), devolvendo o retorno (u64) ou None."""
        from vita_engine_api import THUNK
        p = self.e.p
        if self.thunk is None:
            self.thunk = p.alloc(0x1000)
            p.write(self.thunk, THUNK)
        t = self.e.post(p.ped(), 1, self.thunk, bytes(16) + struct.pack("<Q", p.g.base + handler) + args, 0, nargs)
        return p.q(t[0] + 0x70) if self.e.wait(t, timeout) else None

    def resolve_weather(self, kind: int) -> int:
        """Tipo real de um apelido ("sunny" -> tipo da lista); o próprio hash se não for apelido."""
        n, table = self._n("<I", WEATHER_ALIAS_COUNT), self._n("<Q", WEATHER_ALIAS)
        lst, total = self._n("<Q", WEATHER_LIST), self._n("<I", WEATHER_COUNT)
        if n > 1000 or not table:
            return kind
        raw = self.g.read(table, n * 8)
        for i in range(n):
            h, index = struct.unpack_from("<2I", raw, i * 8)
            if h == kind:                          # como em 0x1cd5210: o índice substitui a busca
                return struct.unpack("<I", self.g.read(lst + index * 0x38, 4))[0] if index < total else index
        return kind

    def set_clock(self, h, m, s) -> bool:
        return self.call(SET_CLOCK_TIME, struct.pack("<4q", h, m, s, 0), 4)

    def pause_clock(self, on: bool) -> bool:
        self.e.p.write(self.g.base + CLOCK_PAUSED, bytes([int(on)]))
        return True

    def clock_paused(self) -> int:
        return self.g.read(self.g.base + CLOCK_PAUSED, 1)[0]

    def set_weather(self, kind: int, seconds=0.0) -> bool:
        """Na hora e fixado (seconds=0), ou transição de `seconds`."""
        blend = seconds > 0
        a = struct.pack("<4qfIqq", kind, 1, 1, int(blend), seconds if blend else 0.0, 0, 0, 1)
        return self.call(SET_WEATHER, a, 7)

    def release_weather(self) -> bool:
        return self.call(CLEAR_PERSIST, b"", 0)

    def _wind_cards(self):
        """Fichas (+0x28 do tipo) dos climas anterior e seguinte; +8 mínimo, +0xc máximo, +0x10 graus."""
        lst, n = self._n("<Q", WEATHER_LIST), self._n("<I", WEATHER_COUNT)
        index = {self._n("<I", rva) for rva in (WEATHER_PREV, WEATHER_NEXT)}
        return {self.e.p.q(lst + i * 0x38 + 0x28) for i in index if lst and i < n < 1000} - {0}

    def set_wind(self, speed, degrees) -> bool:
        """Velocidade e de onde o vento sopra (bússola). Repetir: vale para o clima ativo."""
        want = struct.pack("<3f", speed, speed, degrees)
        for card in self._wind_cards():
            now = self.g.read(card + 8, 12)
            if now != want:
                self.wind_saved.setdefault(card, now)
                self.e.p.write(card + 8, want)
        return True

    def wind(self):
        """(velocidade, direção x, y para onde sopra) em vigor."""
        x, y, _, v = struct.unpack("<4f", self.g.read(self.g.base + WIND_LIVE, 16))
        return v, x, y

    def release_wind(self) -> bool:
        for card, original in self.wind_saved.items():
            self.e.p.write(card + 8, original)
        self.wind_saved.clear()
        return True

    def disable_wanted(self, on: bool) -> bool:
        return self.e.native(self.e.p.ped(), DISABLE_WANTED, struct.pack("<q", int(on)), 3)

    def clear_area(self, x, y, z, radius, kinds) -> bool:
        flags = 0
        for k in kinds:
            flags |= CLEAR_FLAGS[k]
        return self.call(CLEAR_AREA, struct.pack("<3fI", x, y, z, 0) + struct.pack("<fIq", radius, 0, flags), 4)

    # ---- por quadro --------------------------------------------------------
    def install(self):
        """Encadeia o trecho por quadro no slot usado pelo Teleporter (uma vez por processo)."""
        p, base = self.e.p, self.e.base
        if self.table is not None:
            return
        cur = p.q(base)                                    # método que o stub chama no fim
        if not self.g.base <= cur < self.g.base + 0x10000000:
            t = p.q(cur - 0x18)                            # já instalado por outra ponte neste processo
            if p.q(t + 8) == MAGIC:
                self.table = t
                return
            if p.q(t + 8) not in OLD_MAGIC:
                raise RuntimeError("método por quadro desconhecido")
            cur = p.q(t)                                   # versão anterior: troca pela atual
        mem = p.alloc(0x1000)
        p.write(mem, struct.pack("<3QII", cur, MAGIC, 0, 0, 0))
        for i, rva in enumerate(FRAME):
            p.write(mem + 0x20 + i * 16, struct.pack("<QII", self.g.base + rva, 0, 0))
        at = mem + 0x200
        code = frame_code(mem)
        p.write(at - 0x18, struct.pack("<Q", mem))
        p.write(at, code[:-8] + struct.pack("<Q", cur))
        p.write(base, struct.pack("<Q", at))               # troca atômica de um ponteiro alinhado
        self.table = mem

    def frames(self):
        return self.e.p.q(self.table + 0x10) if self.table else 0

    def hold(self, values: dict, drop=()):
        """Acrescenta {rva: u32} aos gravados a cada quadro e retira os de `drop`."""
        self.install()
        for rva in drop:
            self.held.pop(rva, None)
        self.held.update(values)
        p = self.e.p
        for i, rva in enumerate(FRAME):
            p.write(self.table + 0x20 + i * 16 + 8, struct.pack("<II", self.held.get(rva, 0), int(rva in self.held)))
        p.write(self.table + 0x18, struct.pack("<I", int(bool(self.held))))

    def cap_wanted(self, level: int | None) -> bool:
        """Mantém o nível máximo de procurado (0 a 5); None devolve ao jogo."""
        if level is None:
            if self.max_wanted is not None:
                self.hold({}, (MAX_LEVEL, MAX_SCORE))
                self.e.p.write(self.g.base + MAX_LEVEL, struct.pack("<I", self.max_wanted[0]))
                self.e.p.write(self.g.base + MAX_SCORE, struct.pack("<I", self.max_wanted[1]))
                self.max_wanted = None
            return True
        if self.max_wanted is None:
            self.max_wanted = self._n("<I", MAX_LEVEL), self._n("<I", MAX_SCORE)
        self.hold({}, (MAX_LEVEL, MAX_SCORE))                                    # senão o score lido seria o retido
        self.e.p.write(self.g.base + MAX_SCORE, struct.pack("<I", 0xFFFFFFFF))
        if not self.call(SET_MAX_WANTED, struct.pack("<q", level), 1):
            return False
        score = self._n("<I", MAX_SCORE)
        if score == 0xFFFFFFFF:
            return False
        self.hold({MAX_LEVEL: level, MAX_SCORE: score if level else 0})
        return True

    def set_density(self, values: dict):
        """{nome: 0..1}; nomes ausentes voltam a 1 (valor do jogo)."""
        for k, rva in DENSITY.items():
            self.e.p.write(self.g.base + rva, struct.pack("<f", float(values.get(k, 1.0))))
