"""Veículos do jogo: ocupação, criação, assento e matriz (build e95020b2..., perfil isolado).

Leitura: pool RVA 0xabbe8c8; componente do ped 0x4dd7540 (+0x898 veículo, bit 5 de +0x10 =
dentro); ocupantes em 0x4eb3780(veículo)+0x84 (u32 por assento, 0x1ffff = vazio, assento 0
= motorista); tabela hash de 64 bits <-> id de modelo de 0xbf810.

Escrita, na thread do jogo pela fila de player_teleport.py: criação pela fila de pedidos
do jogo (descritor 0x5285ab0 preenchido como 0x4abe250/0x4ab8920, enfileirado por 0x7920b0,
assíncrona), assento por 0x1628870 (como CREATE_PED_INSIDE_VEHICLE, 0x4c0cc00) e SetMatrix
(slot 46, 0x506de00). Helpers gerados com keystone; ver docs/reverse-engineering.md.
"""
from __future__ import annotations

import math
import struct
import time

RVA_VEHICLE_POOL = 0xABBE8C8
SET_MATRIX, REMOVE_VEHICLE, LEAVE_SEAT, SPAWN_UP = 0x506DE00, 0x9EA7E0, 0x78D050, 40.0
CREATE_FUNCS = (0x5285AB0, 0x7920B0, 0x52858A0, 0x4D9C130, 0x5224170)
CREATE = bytes.fromhex(
    "5356574881ecc0080000488b19488b71080f57c00f114424400f114424500f114424600f114424700f11842480000000"
    "0f11842490000000488dbc24400100004883e7c031c0b9e8000000f348ab4881ef400700004889f948b8011111111111"
    "1111ffd08b4310898730060000c7873406000005000000c787380600000700000066c787440600000600c687e0060000"
    "06c6879d00000000c687c606000001c6879506000001c6877702000001c6879106000001c687960600000166c7873007"
    "000010000f1043200f1187500600000f1043300f1187600600000f1043400f1187700600000f1043500f118780060000"
    "4c8b43184d85c0741431c9418b04888984cfd8000000ffc183f90a72ee488d4c2440488d5424604989f84c8d8c248000"
    "000048b80211111111111111ffd089c048890648c7875003000016000000488d8f8002000048b80311111111111111ff"
    "d048c7875801000010000000c7874401000000000000488b8f480100004885c9740c48b80411111111111111ffd0c787"
    "400100000000000048c7874801000000000000488b8f3001000048b80511111111111111ffd0c787cc00000000000000"
    "488b8fd00000004885c9740c48b80411111111111111ffd04881c4c00800005f5e5bc3")
CREATE_IMM = ((90, 1), (292, 2), (327, 3), (372, 4), (446, 4), (412, 5))
SEAT_FUNCS = (0x1B61240, 0x1628870)
SEAT = bytes.fromhex(
    "53564883ec38488b19488b7108488b43288b002343303b4330754d488b5318488b4320483b027540488b4b1048b80111"
    "111111111111ffd04885c0742b4889c1488b5318448b433441b910000000c7442420000080bf48b80211111111111111"
    "ffd0c706010000004883c4385e5bc3")
SEAT_IMM = ((46, 1), (88, 2))

# native de tarefa (ped, veículo, velocidade, estilo, opção): cria a referência do veículo e chama.
DRIVE_FUNCS = (0x2A6520, 0x44C9430)
DRIVE = bytes.fromhex(
    "53564883ec284889ce488b19488b43508b002343583b43587539488b4b40488b4348483b01752c488d531041b8020000"
    "0048b80111111111111111ffd048837b1000740f4889f148b80211111111111111ffd04883c4285e5bc3")
DRIVE_IMM = ((51, 1), (73, 2))


def patched(code: bytes, imm, funcs, base: int) -> bytes:
    c = bytearray(code)
    for off, k in imm:
        struct.pack_into("<Q", c, off, base + funcs[k - 1])
    return bytes(c)


class Vehicles:
    """Leituras; `engine` (Teleporter) só é necessário para escrever."""

    def __init__(self, g, engine=None):
        self.g, self.engine = g, engine
        self.by_hash: dict[int, int] = {}
        self.by_id: dict[int, int] = {}
        self.code = None

    def _n(self, fmt, a):
        return struct.unpack(fmt, self.g.read(a, struct.calcsize(fmt)))[0]

    def q(self, a):
        return self._n("<Q", a)

    def u(self, a):
        return self._n("<I", a)

    # ---- leitura -----------------------------------------------------------
    def _component(self, table, k, ecs):
        n = self._n("<H", self.q(table + 0x20) + (self.u(table + 0x14) * (ecs & 0x1FFFF) + k) * 2)
        if n == 0xFFFF:
            return 0
        pools = self.q(table + 0x30)
        return n * self.q(pools + k * 16 + 8) + self.q(pools + k * 16)

    def ped_component(self, ped):
        ecs = self.u(ped + 0x9C)
        return self._component(self.g.base + 0xABBEEB8, 0x47, ecs) if ecs & 0x3E0000 == 0x60000 else 0

    def seats(self, veh):
        """Ocupantes {assento: ped} do veículo."""
        ecs = self.u(veh + 0x9C)
        t = self.g.base + 0xABBF3B0 + ((ecs >> 17) & 31) * 0x238
        k = self.g.read(t + 0x77, 1)[0] if self.u(t + 0x14) else 0xFF
        m = self._component(t, k, ecs) if k != 0xFF else 0
        if not m:
            return {}
        pool = self.q(self.g.base + 0xABB6918)
        base, stride = struct.unpack("<QI", self.g.read(pool, 12))
        occ = struct.unpack("<16I", self.g.read(m + 0x84, 64))
        return {i: base + (h & 0x1FFFF) * stride for i, h in enumerate(occ) if h != 0x1FFFF}

    def vehicle_of(self, ped):
        """(veículo, assento) do ped, ou None a pé. Assento -1: entrando/saindo."""
        c = self.ped_component(ped)
        if not c or not self.u(c + 0x10) & 0x20:
            return None
        veh = self.q(c + 0x898)
        if not veh or self.g.ped_slot(veh, RVA_VEHICLE_POOL) is None:
            return None
        return veh, next((i for i, p in self.seats(veh).items() if p == ped), -1)

    def all(self):
        return set(self.g.peds(RVA_VEHICLE_POOL))

    def load_models(self):
        """Tabela de 0xbf810: n u32 em 0x76d5cd4; baldes de 0x58 a partir de 0x76d5cd0."""
        base = self.g.base + 0x76D5CD0
        n = self.u(self.g.base + 0x76D5CD4)
        if n > 200000:
            raise ValueError("tabela de modelos inesperada")
        raw = self.g.read(base, n * 0x58 + 0x58)
        for i in range(n):
            o = i * 0x58
            cnt, = struct.unpack_from("<I", raw, o + 0xC)
            keys, = struct.unpack_from("<Q", raw, o + 0x10)
            vals, = struct.unpack_from("<Q", raw, o + 0x20)
            if not cnt or not keys or not vals:
                continue
            ks = struct.unpack(f"<{cnt}Q", self.g.read(keys, cnt * 8))
            for h, v in zip(ks, struct.unpack(f"<{cnt}I", self.g.read(vals, cnt * 4))):
                self.by_hash[h], self.by_id[v & 0x3FFFFF] = v, h

    def model_id(self, ent) -> int:
        return self.u(self.q(ent + 0x20) + 0x5C)

    def model_hash(self, ent):
        i = self.model_id(ent) & 0x3FFFFF
        if i not in self.by_id:
            self.load_models()
        return self.by_id.get(i)

    def id_of(self, h):
        if h not in self.by_hash:
            self.load_models()
        return self.by_hash.get(h)

    def matrix(self, ent):
        """(direita, frente, cima, posição de mundo)."""
        m = struct.unpack("<16f", self.g.read(ent + 0x40, 64))
        return m[0:3], m[4:7], m[8:11], self.g.ped_pos(ent)[1]

    # ---- escrita -----------------------------------------------------------
    def helpers(self):
        if self.code is None:
            p, b = self.engine.p, self.engine.p.alloc(0x1000)
            p.write(b, patched(CREATE, CREATE_IMM, CREATE_FUNCS, self.g.base))
            p.write(b + 0x400, patched(SEAT, SEAT_IMM, SEAT_FUNCS, self.g.base))
            p.write(b + 0x700, patched(DRIVE, DRIVE_IMM, DRIVE_FUNCS, self.g.base))
            # mov rcx,[rcx]; mov rcx,[rcx+10h]; xor edx,edx; mov rax,imm64; jmp rax
            p.write(b + 0x600, bytes.fromhex("488b09488b491031d248b8")
                    + struct.pack("<Q", self.g.base + REMOVE_VEHICLE) + bytes.fromhex("ffe0"))
            # rcx = [args+10h]+9ch (componente), rdx = [args+18h] (flags), r8d = 0; jmp 0x78d050
            p.write(b + 0x680, bytes.fromhex("488b09488b5118488b49108b899c0000004531c048b8")
                    + struct.pack("<Q", self.g.base + LEAVE_SEAT) + bytes.fromhex("ffe0"))
            self.specs, self.spec_next = p.alloc(0x1000), 0
            self.code = b

    def spec(self, veh):
        """Aparência: 10 hashes (cores, peças e pintura), iguais em qualquer processo; None se não houver."""
        c = self._component(self.g.base + 0xABBDFD0, 0xD, self.u(veh + 0x9C))
        return struct.unpack("<20I", self.g.read(c + 0xF8, 80))[::2] if c else None

    def request(self, model, x, y, z, heading=0.0, timeout=5.0, spec=None):
        """Enfileira a criação; id do pedido, ou None (recusado ou tempo esgotado)."""
        self.helpers()
        ptr = 0
        if spec and any(spec):
            ptr, self.spec_next = self.specs + self.spec_next * 64, (self.spec_next + 1) % 64
            self.engine.p.write(ptr, struct.pack("<10I", *spec))
        c, s = math.cos(heading), math.sin(heading)
        mat = struct.pack("<16f", c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, x, y, z, 1)
        e = self.engine
        t = e.post(e.p.ped(), 1, self.code, bytes(16) + struct.pack("<I4xQ", model, ptr) + mat, 0, 12)
        if not e.wait(t, timeout):
            return None
        rid = e.p.q(t[0] + 0x70) & 0xFFFFFFFF
        return None if rid == 0xFFFFFFFF else rid

    def near(self, model, pos, radius):
        """Veículos do modelo a até `radius` de `pos`, do mais próximo ao mais distante."""
        out = []
        for v in self.all():
            try:
                d = math.dist(self.g.ped_pos(v)[1], pos)
                if d < radius and self.model_id(v) == model:
                    out.append((d, v))
            except OSError:
                pass
        return [v for _, v in sorted(out)]

    def find_air(self, model, x, y, z):
        """Veículos do modelo no ponto de criação (o jogo reaproveita endereços)."""
        up = z + SPAWN_UP
        return {v for v in self.near(model, (x, y, up), SPAWN_UP * 0.3) if math.dist(self.g.ped_pos(v)[1][:2], (x, y)) < 3}

    def create(self, model, x, y, z, heading=0.0, timeout=10.0, spec=None):
        """Cria e espera surgir o veículo novo do modelo (0 se não surgir).

        Nasce SPAWN_UP metros acima (o jogo adia a criação se o ponto estiver ocupado), onde
        fica parado, e é posicionado em seguida.
        """
        old = self.find_air(model, x, y, z)
        if self.request(model, x, y, z + SPAWN_UP, heading, spec=spec) is None:
            return 0
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            new = self.find_air(model, x, y, z) - old
            if new:
                v = new.pop()
                c, s = math.cos(heading), math.sin(heading)
                self.set_matrix(v, (c, s, 0), (-s, c, 0), (0, 0, 1), (x, y, z), True)
                return v
            time.sleep(0.05)
        return 0

    def seat(self, ped, veh, seat, timeout=2.0) -> bool:
        """Coloca o ped direto no assento."""
        self.helpers()
        slot = self.g.ped_slot(veh, RVA_VEHICLE_POOL)
        if slot is None:
            return False
        a = bytes(16) + struct.pack("<4QIi", ped, veh, self.q(veh), slot[0], slot[1], seat)
        return self.engine.wait(self.engine.post(ped, 1, self.code + 0x400, a, 0, 6), timeout)

    def post_cruise(self, ped, veh, speed, style=0x104083):
        """Enfileira a tarefa de dirigir sem destino (0x44c9430); liga o motor e gira as rodas."""
        self.helpers()
        slot = self.g.ped_slot(veh, RVA_VEHICLE_POOL)
        if slot is None:
            return None
        a = (bytes(32) + struct.pack("<fIqq", speed, 0, style, 0)).ljust(0x40, b"\0")
        a += struct.pack("<3QI", veh, self.q(veh), slot[0], slot[1])
        return self.engine.post(ped, 1, self.code + 0x700, a, 0, 7)

    def leave(self, ped, timeout=2.0) -> bool:
        """Tira o ped do assento na hora, em pé ao lado do veículo (flag 0x10)."""
        self.helpers()
        a = bytes(16) + struct.pack("<2Q", ped, 0x10)
        return self.engine.wait(self.engine.post(ped, 1, self.code + 0x680, a, 0, 4), timeout)

    @staticmethod
    def above(pos):
        return pos[0], pos[1], pos[2] + SPAWN_UP

    def post_matrix(self, veh, right, fwd, up, pos, warp=False):
        """Enfileira SetMatrix sem esperar; None se inválido ou fila cheia."""
        if not all(math.isfinite(v) for r in (right, fwd, up, pos) for v in r):
            return None
        a = struct.pack("<16f", *right, 0, *fwd, 0, *up, 0, *pos, 0)
        return self.engine.post(veh, 0, self.g.base + SET_MATRIX, a, int(warp))

    def finished(self, ticket) -> bool:
        """O pedido já foi executado ou recusado pelo stub."""
        entry, done, skip = ticket
        return struct.unpack("<2Q", self.g.read(entry + 0x38, 16)) != (done, skip)

    def set_matrix(self, veh, right, fwd, up, pos, warp=False, timeout=2.0) -> bool:
        return self.engine.wait(self.post_matrix(veh, right, fwd, up, pos, warp), timeout)

    def destroy(self, veh, timeout=2.0) -> bool:
        """Remove um veículo (caminho interno de DELETE_VEHICLE, 0x1d291e0). Sem ocupantes."""
        self.helpers()
        a = bytes(16) + struct.pack("<Q", veh)
        return self.engine.wait(self.engine.post(veh, 1, self.code + 0x600, a, 0, 3), timeout)
