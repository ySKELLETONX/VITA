"""Estado de liberações (unlocks) do jogo, lido e escrito na tabela do gerenciador.

Build e95020b2 (docs/reverse-engineering.md, "História concluída"). As natives UNLOCK_IS_UNLOCKED
(0x44cb870), UNLOCK_IS_VISIBLE, _UNLOCK_IS_NEW e _UNLOCK_IS_LOOTABLE chamam 0x93e920, que testa um
bit do byte de estado da entrada encontrada por 0x93e950 no gerenciador apontado por RVA 0xa922f90:
  gerenciador +0x00 capacidade (potência de 2), +0x08 entradas de 16 bytes {u32 hash, _, u64 -> estado},
  +0x28 trava. Bits do estado: 1 novo, 2 liberado, 4 visível, 0x10 coletável.
O save guarda o mesmo conjunto no bloco 6df5d2cf (UnlockItemHashArray + UnlockItemPackedDataArray).
"""
from __future__ import annotations

import argparse
import ctypes
import json
import struct

from read_player import Game, k32

k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                   ctypes.POINTER(ctypes.c_size_t)]

MANAGER = 0xA922F90
NEW, UNLOCKED, VISIBLE, LOOTABLE = 1, 2, 4, 0x10


def joaat(s: str) -> int:
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xFFFFFFFF
        h = (h + (h << 10)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF
    h ^= h >> 11
    return (h + (h << 15)) & 0xFFFFFFFF


STORY_COMPLETE = joaat("unlock_flow_story000_story_complete")


class Unlocks:
    def __init__(self, game: Game):
        self.g = game
        self.h = None

    def write(self, addr: int, data: bytes):
        if self.h is None:
            self.h = k32.OpenProcess(0x0008 | 0x0020 | 0x0010 | 0x0400, False, self.g.pid)
            if not self.h:
                raise OSError("OpenProcess para escrita falhou")
        n = ctypes.c_size_t()
        if not k32.WriteProcessMemory(self.h, ctypes.c_void_p(addr), data, len(data), ctypes.byref(n)) or n.value != len(data):
            raise OSError(f"escrita falhou em {addr:#x}")

    def entries(self) -> list[tuple[int, int]]:
        """[(hash, endereço do byte de estado)] de todas as entradas ocupadas."""
        g = self.g
        mgr = struct.unpack("<Q", g.read(g.base + MANAGER, 8))[0]
        cap, = struct.unpack("<I", g.read(mgr, 4))
        arr = struct.unpack("<Q", g.read(mgr + 8, 8))[0]
        if not (0 < cap <= 1 << 16) or not arr:
            raise OSError(f"tabela de unlocks inesperada: cap={cap} arr={arr:#x}")
        raw = g.read(arr, cap * 16)
        out = []
        for i in range(cap):
            h, _, p = struct.unpack_from("<IIQ", raw, i * 16)
            if h and p:
                out.append((h, p))
        return out

    def states(self) -> dict[int, int]:
        return {h: self.g.read(p, 1)[0] for h, p in self.entries()}

    def set_all(self, bits: int = UNLOCKED | VISIBLE, only: set[int] | None = None) -> int:
        """Acrescenta bits ao estado (OR); devolve quantas entradas mudaram. Não limpa bits."""
        n = 0
        for h, p in self.entries():
            if only is not None and h not in only:
                continue
            v = self.g.read(p, 1)[0]
            if v | bits != v:
                self.write(p, bytes([v | bits]))
                n += 1
        return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--unlock-all", action="store_true", help="marca todas como liberadas e visíveis")
    a = ap.parse_args()
    u = Unlocks(Game(a.pid))
    if a.unlock_all:
        print(json.dumps({"changed": u.set_all()}))
    s = u.states()
    count = {k: sum(1 for v in s.values() if v & k) for k in (NEW, UNLOCKED, VISIBLE, LOOTABLE)}
    print(json.dumps({"entries": len(s), "new": count[NEW], "unlocked": count[UNLOCKED], "visible": count[VISIBLE],
                      "lootable": count[LOOTABLE], "story_complete": s.get(STORY_COMPLETE)}))


if __name__ == "__main__":
    main()
