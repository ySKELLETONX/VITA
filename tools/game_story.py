"""Modo história concluída no jogo em execução: conteúdos de missão e liberações.

Build e95020b2 (docs/reverse-engineering.md, "História concluída"). Somente memória de dados; não chama
natives nem altera código.

Estado por conteúdo (o mesmo FlagState do bloco Discovery 940e954d do save): a carga do bloco
(0x2f6b420) procura cada nome com 0x1522d20 numa tabela no estilo Swiss table e faz OR das flags em
objeto+0x10. Tabela: grupos em RVA 0x9e25078, número de grupos em 0x9e25070; grupo de 0xd10 bytes =
16 bytes de controle (bit 7 = livre) + 16 slots de 0xd0; slot+0 = hash do conteúdo, objeto em slot+8.
Flags observadas no save: 128 sem atividade, 256 disponível, 320 (256|64) em andamento, 1536.
Lista de conteúdos ativos: contagem em 0x9e25444, hashes u32 em 0x9e25448 (tools/story_watch.py).

Tipos de conteúdo (u32 em registro+0x1c da tabela de recursos RVA 0xa922c08), contados nesta build:
303b6e25 missões da história (104), cbde051f objetivos (102), 98eb7fe1 missões de contato (37),
9258e032 histórias paralelas (120), 042879f4 eventos de rua (1212), aef8ab2c tarefas de chegada (46).
Atividades (3e163046), corridas, imóveis e colecionáveis ficam liberados.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import struct

from game_unlocks import STORY_COMPLETE, UNLOCKED, VISIBLE, Unlocks
from read_player import Game, k32

k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                   ctypes.POINTER(ctypes.c_size_t)]

CONTENT_GROUPS, CONTENT_TABLE = 0x9E25070, 0x9E25078
ACTIVE_COUNT, ACTIVE_LIST = 0x9E25444, 0x9E25448
RESOURCES = 0xA922C08
MISSIONS_COUNT, MISSIONS = 0x7BC47B8, 0x7BC47C0
GROUP, SLOT, FLAGS = 0xD10, 0xD0, 0x18
MISSION_TYPES = {0x303B6E25: "story", 0xCBDE051F: "objective", 0x98EB7FE1: "contact",
                 0x9258E032: "side_story", 0x042879F4: "street_event", 0xAEF8AB2C: "arrival_task"}
IDLE, OFFERED = 128, 256 | 64


class Story:
    def __init__(self, game: Game):
        self.g = game
        self.h = None
        self._types: dict[int, int] | None = None

    def u32(self, a):
        return struct.unpack("<I", self.g.read(a, 4))[0]

    def u64(self, a):
        return struct.unpack("<Q", self.g.read(a, 8))[0]

    def write(self, addr: int, data: bytes):
        if self.h is None:
            self.h = k32.OpenProcess(0x0008 | 0x0020 | 0x0010 | 0x0400, False, self.g.pid)
            if not self.h:
                raise OSError("OpenProcess para escrita falhou")
        n = ctypes.c_size_t()
        if not k32.WriteProcessMemory(self.h, ctypes.c_void_p(addr), data, len(data), ctypes.byref(n)) or n.value != len(data):
            raise OSError(f"escrita falhou em {addr:#x}")

    def types(self) -> dict[int, int]:
        """hash do conteúdo -> tipo, da tabela de recursos (grupos de 16 slots, registro com id em +0x10)."""
        if self._types is None:
            b = self.g.base
            n, p = self.u32(b + RESOURCES), self.u64(b + RESOURCES + 8)
            out = {}
            for i in range(n):
                grp = self.g.read(p + i * 0x110, 0x110)
                for s in range(16):
                    if grp[s] < 0x80:
                        _, ptr = struct.unpack_from("<QQ", grp, 16 + s * 16)
                        try:
                            rec = self.g.read(ptr, 0x20)
                        except OSError:
                            continue
                        out[struct.unpack_from("<I", rec, 0x10)[0]] = struct.unpack_from("<I", rec, 0x1C)[0]
            if not out:
                raise OSError("tabela de recursos vazia")
            self._types = out
        return self._types

    def contents(self) -> list[tuple[int, int]]:
        """[(hash, endereço das flags)] de todos os conteúdos registrados."""
        b = self.g.base
        groups, table = self.u32(b + CONTENT_GROUPS), self.u64(b + CONTENT_TABLE)
        if not (0 < groups <= 4096) or not table:
            raise OSError(f"tabela de conteúdos inesperada: grupos={groups}")
        out = []
        for gi in range(groups):
            raw = self.g.read(table + gi * GROUP, GROUP)
            for s in range(16):
                if raw[s] < 0x80:
                    key, = struct.unpack_from("<I", raw, 16 + s * SLOT)
                    out.append((key, table + gi * GROUP + 16 + s * SLOT + FLAGS))
        return out

    def active(self) -> list[int]:
        b = self.g.base
        n, p = self.u32(b + ACTIVE_COUNT), self.u64(b + ACTIVE_LIST)
        return list(struct.unpack(f"<{n}I", self.g.read(p, 4 * n))) if p and 0 < n < 256 else []

    def missions(self) -> dict[int, int]:
        """Conteúdos de missão e suas flags atuais."""
        t = self.types()
        return {k: self.u32(a) for k, a in self.contents() if t.get(k) in MISSION_TYPES}

    def deactivate(self) -> list[int]:
        """Tira de todo conteúdo de missão os bits de disponível/em andamento (256|64) e deixa IDLE,
        como o save de missão concluída (int_chase = 128). Conteúdo nunca visto (0) fica como está."""
        t, changed = self.types(), []
        for k, a in self.contents():
            v = self.u32(a)
            if t.get(k) in MISSION_TYPES and v & OFFERED:
                self.write(a, struct.pack("<I", (v & ~OFFERED) | IDLE))
                changed.append(k)
        return changed

    def drop_active(self) -> list[int]:
        """Tira os conteúdos de missão da lista ativa (compacta o array e grava a nova contagem)."""
        b, t = self.g.base, self.types()
        n, p = self.u32(b + ACTIVE_COUNT), self.u64(b + ACTIVE_LIST)
        if not p or not 0 < n < 256:
            return []
        ids = list(struct.unpack(f"<{n}I", self.g.read(p, 4 * n)))
        keep = [x for x in ids if t.get(x) not in MISSION_TYPES]
        if len(keep) == n:
            return []
        if keep:
            self.write(p, struct.pack(f"<{len(keep)}I", *keep))
        self.write(b + ACTIVE_COUNT, struct.pack("<I", len(keep)))
        return [x for x in ids if x not in keep]

    def running(self) -> list[str]:
        """Missões em execução no array de telemetria (RVA 0x7bc47c0; entrada 0x20, hash em +0x10)."""
        b = self.g.base
        cap, arr = self.u32(b + MISSIONS_COUNT), self.u64(b + MISSIONS)
        out = []
        for i in range(min(cap, 32) if arr else 0):
            e = struct.unpack("<8I", self.g.read(arr + i * 0x20, 0x20))
            if any(e[:4]):
                out.append(f"{e[4]:08x}")
        return out

    def report(self) -> dict:
        t = self.types()
        m = self.missions()
        act = self.active()
        u = Unlocks(self.g)
        try:
            done = u.states().get(STORY_COMPLETE)
        except OSError:
            done = None
        return {"contents": len(self.contents()), "mission_contents": len(m), "running": self.running(),
                "mission_flags": {str(f): sum(1 for v in m.values() if v == f) for f in sorted(set(m.values()))},
                "active": [f"{x:08x}" for x in act],
                "active_missions": [f"{x:08x}" for x in act if t.get(x) in MISSION_TYPES],
                "story_complete_unlock": done}

    def complete(self, unlock: bool = True) -> dict:
        """Aplica o modo no jogo aberto: desativa conteúdos de missão, limpa a lista ativa e libera tudo.
        Idempotente; a ponte repete a cada poucos segundos (o grafo de história continua rodando)."""
        off = self.deactivate()
        dropped = self.drop_active()
        unlocked = Unlocks(self.g).set_all(UNLOCKED | VISIBLE) if unlock else 0
        return {"deactivated": [f"{x:08x}" for x in off], "dropped": [f"{x:08x}" for x in dropped],
                "unlocked": unlocked, "running": self.running()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--complete", action="store_true", help="desativa missões e libera tudo no jogo aberto")
    a = ap.parse_args()
    s = Story(Game(a.pid))
    if a.complete:
        print(json.dumps(s.complete()))
    print(json.dumps(s.report()))


if __name__ == "__main__":
    main()
