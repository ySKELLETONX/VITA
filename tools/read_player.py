"""Leitura externa (ReadProcessMemory) da posição do jogador local.

Build e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993; RVAs
derivados estaticamente (docs/reverse-engineering.md, "Posição do jogador"):

- 0x88b5e0 atualiza o bloco de debug PLAYER do relatório de falha do título:
  lê o ponteiro global RVA 0xab56e38 (ped local), o vetor em ped+0x70,
  converte-o com 0x4dc3790 e, se mudou, grava em RVA 0x7446540 (x, y, z) e o
  carimbo em RVA 0x7446530. O relatório decifra o formato
  "Position: <%f, %f, %f> [T:%I64u]" a partir desse bloco.

Somente leitura; não anexa depurador nem injeta código.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import struct
import time

IMAGE_PREFIX = "victory-image-b99f876b74d4a77f"
RVA_LOCAL_PED = 0xAB56E38
RVA_POS_CACHE = 0x7446540
RVA_POS_STAMP = 0x7446530
PED_POS = 0x70
RVA_PED_POOL = 0xABB6918  # cap. 600, contém o ped local
RVA_VEHICLE_POOL = 0xABBE8C8  # cap. 700

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]


class Game:
    def __init__(self, pid: int):
        self.pid = pid
        self.h = k32.OpenProcess(0x0400 | 0x0010, False, pid)
        if not self.h:
            raise OSError(f"OpenProcess: {ctypes.get_last_error()}")
        self.base = self._module_base()

    def _module_base(self) -> int:
        mods = (ctypes.c_void_p * 2048)()
        need = wt.DWORD()
        psapi.EnumProcessModulesEx(self.h, mods, ctypes.sizeof(mods), ctypes.byref(need), 3)
        name = ctypes.create_unicode_buffer(260)
        for m in mods[: need.value // ctypes.sizeof(ctypes.c_void_p)]:
            if m and psapi.GetModuleBaseNameW(self.h, ctypes.c_void_p(m), name, 260) and name.value.lower().startswith(IMAGE_PREFIX):
                return m
        raise LookupError("imagem do título não encontrada")

    def read(self, addr: int, size: int) -> bytes:
        buf = ctypes.create_string_buffer(size)
        got = ctypes.c_size_t()
        if not k32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), buf, size, ctypes.byref(got)) or got.value != size:
            raise OSError(f"leitura falhou em {addr:#x}")
        return buf.raw

    def ped(self) -> int:
        return struct.unpack("<Q", self.read(self.base + RVA_LOCAL_PED, 8))[0]

    def ped_pos(self, p: int | None = None):
        """Posição de mundo de uma entidade (ped local por padrão).

        ped+0x70 guarda floats locais x, y, z e, no 4.º dword, dois int16 de
        setor (sx baixo, sy alto). 0x4dc3790 reconstrói: mundo = local +
        setor * (32, 32, 0) (constante RVA 0x6159c90).
        """
        p = self.ped() if p is None else p
        if not p:
            return None, None
        raw = self.read(p + PED_POS, 16)
        x, y, z = struct.unpack_from("<3f", raw)
        sx, sy = struct.unpack_from("<2h", raw, 12)
        return p, (x + sx * 32.0, y + sy * 32.0, z)

    def cache(self):
        x, y, z = struct.unpack("<3f", self.read(self.base + RVA_POS_CACHE, 12))
        t = struct.unpack("<Q", self.read(self.base + RVA_POS_STAMP, 8))[0]
        return (x, y, z), t

    def peds(self, rva: int = RVA_PED_POOL):
        """Entidades ocupadas do pool de peds (RVA 0xabb6918; layout lido em 0x5404380).

        pool: +0 base, +8 stride (u32), +0xc capacidade (u32), +0x28 flags u32 por
        slot, +0x30 máscara; slot ocupado quando (flags & máscara) == máscara.
        """
        pool = struct.unpack("<Q", self.read(self.base + rva, 8))[0]
        if not pool:
            return []
        hdr = self.read(pool, 0x38)
        base, = struct.unpack_from("<Q", hdr, 0)
        stride, cap = struct.unpack_from("<II", hdr, 8)
        flags_ptr, = struct.unpack_from("<Q", hdr, 0x28)
        mask, = struct.unpack_from("<I", hdr, 0x30)
        flags = struct.unpack(f"<{cap}I", self.read(flags_ptr, cap * 4))
        return [base + i * stride for i in range(cap) if base and (flags[i] & mask) == mask]

    def ped_slot(self, p: int, rva: int = RVA_PED_POOL):
        """(endereço da flag do slot, máscara) de uma entidade do pool, ou None."""
        pool = struct.unpack("<Q", self.read(self.base + rva, 8))[0]
        if not pool:
            return None
        hdr = self.read(pool, 0x38)
        base, stride, cap = struct.unpack_from("<QII", hdr, 0)
        flags_ptr, mask = struct.unpack_from("<QI", hdr, 0x28)
        i, rest = divmod(p - base, stride) if stride else (-1, 1)
        return None if rest or not 0 <= i < cap else (flags_ptr + i * 4, mask)

    def is_real_ped(self, p: int) -> bool:
        """Ped humano completo: instância (+0x28), física (+0x38) e raio do modelo
        ([+0x20]+0x2c) próximo ao do jogador; exclui dummies e animais pequenos (inferido)."""
        model, inst, phys = struct.unpack("<QQ8xQ", self.read(p + 0x20, 32))
        mine, = struct.unpack("<Q", self.read(self.ped_pos()[0] + 0x20, 8))
        if not (model and inst and phys and mine):
            return False
        r, ref = (struct.unpack("<f", self.read(m + 0x2C, 4))[0] for m in (model, mine))
        return abs(r - ref) < 0.15

    def matrix(self, p: int):
        return struct.unpack("<16f", self.read(p + 0x40, 64))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--samples", type=int, default=5)
    ap.add_argument("--interval", type=float, default=1.0)
    a = ap.parse_args()
    g = Game(a.pid)
    print(f"base {g.base:#x}")
    for _ in range(a.samples):
        p, pos = g.ped_pos()
        c, t = g.cache()
        row = {"ped": hex(p) if p else None, "ped_pos": [round(v, 3) for v in pos] if pos else None,
               "cache": [round(v, 3) for v in c], "stamp": t}
        if p:
            m = g.matrix(p)
            row["matrix_rows"] = [[round(v, 3) for v in m[i:i + 4]] for i in range(0, 16, 4)]
        print(json.dumps(row))
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
