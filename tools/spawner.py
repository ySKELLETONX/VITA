"""Criação assíncrona de peds e objetos pelas filas do próprio jogo, com streaming do modelo.

Build e95020b2... As filas são as mesmas das natives de criação assíncrona (ped 0x4bc8cf0 ->
0x115b2f0 -> 0xc4ff40; objeto 0x4c129c0 -> 0x4c217d0 -> 0x1276fa0), sem o objeto Task nem a thread
de script que elas exigem: descritor preenchido como lá e três funções próprias no lugar das delas
(criado, falhou, ainda é válido). Executado no jogo em 30/11/2026: docs/reverse-engineering.md,
"Mundo compartilhado". Helpers gerados com keystone.
"""
from __future__ import annotations

import math
import struct

OBJECT_POOL, OBJECT_SET_MATRIX = 0xABBE2E8, 0x5270110
SET_VISIBLE, SET_COLLISION, FREEZE = 0x3C14F80, 0x3C134D0, 0x3C08A00
IS_MODEL_A_PED, IS_MODEL_A_VEHICLE = 0x44604E0, 0x4460540
TASK_WANDER = 0x44CA780
MODEL_HIDE, MODEL_UNHIDE = 0x3C06BC0, 0x3C11140

OBJECT = bytes.fromhex(
    "5356574881ecc0010000488b19488b71084889cf488d4c2440488b531041b80500000048b80111111111111111ffd0c6"
    "84248000000000c78424a400000000000000808c24d100000001c78424ac000000000000008a8424d200000024f60c08"
    "888424d20000000f1043200f114424400f1043300f114424500f1043400f114424600f1043500f11442470488d43184c"
    "8b53684c8b5b704889842400010000488b536048899424080100004c899424100100004c899c24180100004889842420"
    "0100004c899c24280100004c899424300100004c899c24380100004889842440010000488b537848899424480100004c"
    "899424500100004c899c24580100000f57c00f118424600100000f11842470010000488d8424600100004889442420488d"
    "4c2440488d9424000100004c8d8424200100004c8d8c244001000048b80211111111111111ffd089c04889064881c4c0"
    "0100005f5e5bc3")
OBJECT_FUNCS, OBJECT_IMM = (0x86E840, 0x1276FA0), (37, 318)
PED = bytes.fromhex(
    "5356574881ec00030000488b19488b7108488d8c2400010000488d53104c8d432048b80111111111111111ffd066c784"
    "24000100000100c784240401000007000000c684240801000006c684246001000000c684246101000001c68424620100"
    "000066c78424630100000101c684246d01000001c684247301000001c784245402000000000000c68424580200000048"
    "8d43184c8b53684c8b5b704889442460488b536048895424684c895424704c895c247848898424800000004c899c2488"
    "0000004c899424900000004c899c249800000048898424a0000000488b537848899424a80000004c899424b00000004c"
    "899c24b80000000f57c00f118424c00000000f118424d000000066c74424200100488d8424c00000004889442428488d"
    "4c2460488d9424800000004c8d8424a00000004c8d8c240001000048b80211111111111111ffd089c04889064881c400"
    "0300005f5e5bc3")
PED_FUNCS, PED_IMM = (0x9AC2E0, 0xC4FF40), (35, 317)
CREATED = bytes.fromhex("488b01488950084c8900c3")      # mov rax,[rcx]; mov [rax+8],rdx; mov [rax],r8; ret
COPY = bytes.fromhex("4885c97406488b02488901c3")       # test rcx,rcx; je fim; mov rax,[rdx]; mov [rcx],rax; ret
NOTHING, VALID = b"\xc3", b"\xb0\x01\xc3"
SLOTS = 64


def patched(code, imm, funcs, base):
    c = bytearray(code)
    for off, f in zip(imm, funcs):
        struct.pack_into("<Q", c, off, base + f)
    return bytes(c)


def rotation_rows(q):
    """(direita, frente, cima) de um quaternion (x, y, z, w)."""
    x, y, z, w = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)),
            (2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)),
            (2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)))


def rows_rotation(r, f, u):
    """Quaternion das linhas (direita, frente, cima)."""
    t = r[0] + f[1] + u[2]
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = ((f[2] - u[1]) / s, (u[0] - r[2]) / s, (r[1] - f[0]) / s, s / 4)
    elif r[0] > f[1] and r[0] > u[2]:
        s = math.sqrt(1 + r[0] - f[1] - u[2]) * 2
        q = (s / 4, (r[1] + f[0]) / s, (u[0] + r[2]) / s, (f[2] - u[1]) / s)
    elif f[1] > u[2]:
        s = math.sqrt(1 + f[1] - r[0] - u[2]) * 2
        q = ((r[1] + f[0]) / s, s / 4, (f[2] + u[1]) / s, (u[0] - r[2]) / s)
    else:
        s = math.sqrt(1 + u[2] - r[0] - f[1]) * 2
        q = ((u[0] + r[2]) / s, (f[2] + u[1]) / s, s / 4, (r[1] - f[0]) / s)
    n = math.sqrt(sum(v * v for v in q)) or 1.0
    return tuple(v / n for v in q)


def heading_of(q):
    """Graus de bússola (0 = +y, 90 = +x) da frente do quaternion."""
    f = rotation_rows(q)[1]
    return math.degrees(math.atan2(f[0], f[1]))


class Spawner:
    def __init__(self, engine, vehicles):
        self.e, self.v, self.g = engine, vehicles, engine.p.g
        self.code = None
        self.free = list(range(SLOTS))
        self.kinds: dict[tuple, bool] = {}

    def install(self):
        if self.code is None:
            p = self.e.p
            b = p.alloc(0x2000)
            p.write(b, patched(OBJECT, OBJECT_IMM, OBJECT_FUNCS, self.g.base))
            p.write(b + 0x200, patched(PED, PED_IMM, PED_FUNCS, self.g.base))
            for off, c in ((0x400, CREATED), (0x440, COPY), (0x480, NOTHING), (0x4C0, VALID)):
                p.write(b + off, c)
            self.code = b

    def model_is(self, native, model: int, world):
        """IS_MODEL_A_PED/IS_MODEL_A_VEHICLE, com resposta guardada; None se o jogo não respondeu."""
        key = (native, model)
        if key not in self.kinds:
            r = world.call_value(native, struct.pack("<Q", model), 1)
            if r is None:
                return None
            self.kinds[key] = bool(r & 0xFF)
        return self.kinds[key]

    def _request(self, code, model, pos, q):
        self.install()
        if not self.free or not all(map(math.isfinite, (*pos, *q))):
            return None
        slot = self.free.pop()
        res = self.code + 0x1000 + slot * 16
        self.e.p.write(res, bytes(16))
        r, f, u = rotation_rows(q)
        mat = struct.pack("<16f", *r, 0, *f, 0, *u, 0, *pos, 1)
        cb = struct.pack("<4Q", self.code + 0x400, self.code + 0x440, self.code + 0x480, self.code + 0x4C0)
        t = self.e.post(self.e.p.ped(), 1, code, bytes(16) + struct.pack("<2Q", model, res) + mat + cb, 0, 0)
        if t is None:
            self.free.append(slot)
            return None
        return slot

    def object(self, model: int, pos, q):
        """Pedido (número) ou None se a fila está cheia; acompanhe com poll()."""
        self.install()
        return self._request(self.code, model, pos, q)

    def ped(self, model_id: int, pos, q):
        self.install()
        return self._request(self.code + 0x200, model_id, pos, q)

    def poll(self, slot) -> int:
        """Entidade criada (e o pedido é liberado), ou 0 enquanto não há."""
        e, = struct.unpack("<Q", self.g.read(self.code + 0x1000 + slot * 16, 8))
        if e:
            self.free.append(slot)
        return e

    def abandon(self, slot):
        """Pedido vencido: o jogo ainda pode responder nele, então o slot nunca é reutilizado."""

    def objects(self):
        return set(self.g.peds(OBJECT_POOL))

    def object_matrix(self, ent, pos, q, warp=True):
        r, f, u = rotation_rows(q)
        a = struct.pack("<16f", *r, 0, *f, 0, *u, 0, *pos, 0)
        return self.e.post(ent, 0, self.g.base + OBJECT_SET_MATRIX, a, int(warp))

    def flag(self, ent, native, *values, timeout=0.0):
        return self.e.native(ent, native, struct.pack(f"<{len(values)}q", *map(int, values)), 2 + len(values), timeout)
