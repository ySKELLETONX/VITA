"""SetPosition e natives de tarefa do jogo, executados na thread do jogo (perfil isolado).

Build e95020b2...: vtable do ped RVA 0x62f7170; slot 47 = 0x52ae150,
SetPosition(this, Vec3 alinhado a 16, mundo, física, warp). O slot 104 (0x4f621b0)
do ped local é chamado uma vez por quadro em 0x3be2840; um clone da vtable (só
para o ped local) aponta esse slot para um stub que percorre uma fila de 8 pedidos
e segue para o método original. Cada pedido só executa se o slot do pool e a
vtable do ped ainda forem os esperados. O clone fica até o jogo fechar.

Natives: handler(ctx), ctx = {args*, ret*, n_args u32, n_ret u32}; argumentos em
slots de 8 bytes; entidade = referência de 16 bytes criada por 0x2a6520(ped, out, 2)
e gravada pelo stub nos 16 primeiros bytes dos argumentos.

Não usar Frida para isto: travou (spinlock de 0x88adf0) e derrubou o título.
Stub gerado com keystone; desmontagem em docs/reverse-engineering.md.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import struct
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ped_vtable import SLOTS, VTABLE, Proc  # noqa: E402

RVA_VEHICLE_POOL = 0xABBE8C8
OBJECT_VTABLE, RVA_OBJECT_POOL = 0x633E180, 0xABBE2E8
# carro, moto, helicóptero, avião, vagão, trem/especial: o slot 46 (SetMatrix) é o mesmo em todas
VEHICLE_VTABLES = frozenset((0x6510AC0, 0x6510F50, 0x65118D0, 0x65121D0, 0x6512660, 0x6512B00))

SET_POSITION, MAKE_REF_RVA, SLOT_SET, SLOT_TICK = 0x52AE150, 0x2A6520, 47, 104
ORIG, MAKE_REF, ENTRIES, ENTRY_SIZE, N_ENTRIES, CODE, VT = 0, 8, 0x100, 0x100, 8, 0x900, 0xB00
E_FLAG, E_PED, E_SLOT, E_MASK, E_VT, E_KIND, E_WARP, E_FUNC = 0, 8, 0x10, 0x18, 0x20, 0x28, 0x2C, 0x30
E_DONE, E_SKIP, E_POSTED, E_CTX, E_RET, E_ARGS = 0x38, 0x40, 0x48, 0x50, 0x70, 0x80
MAGIC = 0x5649544154500003
OLD_MAGIC = (0x5649544154500001, 0x5649544154500002)
STUB = bytes.fromhex(
    "53565152415041514881ec880000000f114424300f114c24400f115424500f115c2460488d1dd6f7ffffbe0800000031"
    "c04887034885c0746a488b4b08488b43108b002343183b43187553488b4320483901754a837b2800488d938000000075"
    "1941b80100000041b9010000008b432c4889442420ff5330eb1d41b802000000ff1582f6ffff4883bb8000000000740e"
    "488d4b50ff5330f048ff4338eb05f048ff43404881c300010000ffce75810f104424300f104c24400f105424500f105c"
    "24604881c488000000415941585a595e5bff2529f6ffff")

# handlers de natives identificados por assinatura e posição no namespace TASK
TASK_ACHIEVE_HEADING, TASK_GO_STRAIGHT, TASK_GO_ANY_MEANS, TASK_STAND_STILL = 0x44C42E0, 0x44C5BE0, 0x44C5EF0, 0x44C84E0
SET_ENTITY_HEADING, DESTROY_ENTITY = 0x3C13B80, 0xA0B590
GET_ENTITY_HEALTH, SET_ENTITY_HEALTH = 0x3C09F50, 0x3C13BE0
# nomes do ScriptHook VI; executadas no jogo em 29/11/2026 (docs/reverse-engineering.md)
CLEAR_WANTED_LEVEL, SET_ENTITY_INVINCIBLE = 0x3E83400, 0x3C14370
# player info do ped (0x4f68b80) e campo do nível de procurado
INFO_STRIDE, INFO_TABLE, INFO_POOL, INFO_WANTED = 0xABBEECC, 0xABBEED8, 0xABBEEE8, 0x5F2C


# Cria um ped como CREATE_PED_INSIDE_VEHICLE (0x4c0cc00) faz, sem o veículo e sem registro de
# script: descritor 0x9ac2e0, fábrica 0x3b6a750, inserção no mundo 0x128ac60, limpeza.
# Aparência: variação padrão do modelo (0x5b56080, reserva 0x75f0e0) e pedido de streaming
# (0x5bafa20/0x5da07d0), como na criação do jogador (0x26738d0).
# args: +0x10 id do modelo, +0x20 matriz 4x4; ret: ped.
CREATE_FUNCS = (0x9AC2E0, 0x3B6A750, 0x128AC60, 0x50CB0E0, 0x5B56080, 0x75F0E0, 0x5BAFA20, 0x5DA07D0)
CREATE = bytes.fromhex(
    "53564881ecd8010000488b19488b7108488d4c2440488d53104c8d432048b80111111111111111ffd066c74424400100"
    "c74424440700000066c74424480600c68424a000000000c68424a400000001c68424a900000001488d8c24940000008b"
    "53104531c048b80511111111111111ffd083bc249400000000751a488d8c24940000008b53104531c048b80611111111"
    "111111ffd0488b84249400000048894608488d8c24b00100008b53104c8d84249400000041b90100000048b807111111"
    "11111111ffd0488d4c244048b80211111111111111ffd04889064885c074144889c131d24531c048b803111111111111"
    "11ffd0488b8c24700100004885c97414488d94247001000048b80411111111111111ffd048c784247001000000000000"
    "488b8c24500100004885c97406488b01ff5010488d8c24b001000048b80811111111111111ffd04881c4d80100005e5b"
    "c3")
CREATE_IMM = (31, 205, 233, 266, 103, 139, 188, 317)


def create_code(funcs) -> bytes:
    c = bytearray(CREATE)
    for off, f in zip(CREATE_IMM, funcs):
        struct.pack_into("<Q", c, off, f)
    return bytes(c)


def build(orig_vt: tuple, base: int, make_ref: int) -> bytes:
    out = bytearray(VT + 8 + SLOTS * 8)
    struct.pack_into("<2Q", out, 0, orig_vt[SLOT_TICK], make_ref)
    out[CODE:CODE + len(STUB)] = STUB
    struct.pack_into("<Q", out, VT, MAGIC)
    vt = list(orig_vt)
    vt[SLOT_TICK] = base + CODE
    struct.pack_into(f"<{SLOTS}Q", out, VT + 8, *vt)
    return bytes(out)


class Teleporter:
    def __init__(self, pid: int):
        self.p = Proc(pid)
        self.lock = threading.Lock()
        self.base = None
        self.install()

    def install(self):
        """(Re)instala no ped local atual; reutiliza um clone já presente."""
        p = self.p
        ped, orig = p.ped(), p.g.base + VTABLE
        vt = p.q(ped)
        if vt != orig:
            magic = p.q(vt - 8)
            if magic == MAGIC:
                self.base = vt - 8 - VT
                return
            if magic not in OLD_MAGIC:
                raise RuntimeError("vtable do ped local desconhecida")
        if self.base is None:
            table = struct.unpack(f"<{SLOTS}Q", p.g.read(orig, SLOTS * 8))
            if table[SLOT_SET] != p.g.base + SET_POSITION:
                raise RuntimeError("slot 47 não é SetPosition")
            self.base = p.alloc(0x1000)
            p.write(self.base, build(table, self.base, p.g.base + MAKE_REF_RVA))
        p.write(ped, struct.pack("<Q", self.base + VT + 8))

    def post(self, ped, kind, func, args: bytes, warp=0, nargs=0):
        """Enfileira; devolve (entrada, feitos, pulados) ou None (ped inválido/fila cheia)."""
        with self.lock:
            p = self.p
            self.install()
            vt = p.q(ped)
            if vt - p.g.base in VEHICLE_VTABLES:
                slot = p.g.ped_slot(ped, RVA_VEHICLE_POOL)
            elif vt == p.g.base + OBJECT_VTABLE:
                slot = p.g.ped_slot(ped, RVA_OBJECT_POOL)
            else:
                slot = p.g.ped_slot(ped) if vt in (p.g.base + VTABLE, self.base + VT + 8) else None
            if slot is None or len(args) > 0x80:
                return None
            raw = p.g.read(self.base + ENTRIES, ENTRY_SIZE * N_ENTRIES)
            for i in range(N_ENTRIES):
                flag, = struct.unpack_from("<Q", raw, i * ENTRY_SIZE)
                done, skip, posted = struct.unpack_from("<3Q", raw, i * ENTRY_SIZE + E_DONE)
                if not flag and posted == done + skip:
                    break
            else:
                return None
            e = self.base + ENTRIES + i * ENTRY_SIZE
            p.write(e + E_PED, struct.pack("<4Q2IQ", ped, slot[0], slot[1], vt, kind, warp, func))
            p.write(e + E_POSTED, struct.pack("<3Q2I", posted + 1, e + E_ARGS, e + E_RET, nargs, 0))
            p.write(e + E_ARGS, args.ljust(0x80, b"\0"))
            p.write(e + E_FLAG, struct.pack("<Q", 1))
            return e, done, skip

    def wait(self, t, timeout) -> bool:
        """True se executou; False se pulado ou ainda pendente (não é cancelado)."""
        if t is None:
            return False
        e, done, skip = t
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            d, s = struct.unpack("<2Q", self.p.g.read(e + E_DONE, 16))
            if d != done:
                return True
            if s != skip:
                return False
            time.sleep(0.005)
        return False

    def counts(self):
        raw = self.p.g.read(self.base + ENTRIES, ENTRY_SIZE * N_ENTRIES)
        v = [struct.unpack_from("<2Q", raw, i * ENTRY_SIZE + E_DONE) for i in range(N_ENTRIES)]
        return sum(x[0] for x in v), sum(x[1] for x in v)

    def place(self, ped, x, y, z, warp=False, timeout=2.0) -> bool:
        if not all(map(math.isfinite, (x, y, z))):
            return False
        t = self.post(ped, 0, self.p.g.base + SET_POSITION, struct.pack("<4f", x, y, z, 0.0), int(warp))
        return self.wait(t, timeout)

    def native(self, ped, handler, args: bytes, nargs, timeout=2.0) -> bool:
        """args sem a referência do ped (16 bytes reservados são acrescentados aqui)."""
        return self.wait(self.post(ped, 1, self.p.g.base + handler, bytes(16) + args, 0, nargs), timeout)

    def go_straight(self, ped, x, y, z, speed, heading=40000.0, ms=-1, radius=0.25, timeout=2.0):
        a = struct.pack("<4f", x, y, z, 0.0) + struct.pack("<fiIff", speed, ms, 0, radius, heading)
        return self.native(ped, TASK_GO_STRAIGHT, a.ljust(0x50, b"\0"), 12, timeout)

    def stand_still(self, ped, ms=-1, timeout=2.0):
        return self.native(ped, TASK_STAND_STILL, struct.pack("<q", ms), 3, timeout)

    def achieve_heading(self, ped, heading, ms=0, timeout=2.0):
        return self.native(ped, TASK_ACHIEVE_HEADING, struct.pack("<fIq", heading, 0, ms), 4, timeout)

    def set_heading(self, ped, rad, timeout=2.0):
        return self.native(ped, SET_ENTITY_HEADING, struct.pack("<fI", rad, 0), 3, timeout)

    def health(self, ped, timeout=0.6):
        """Vida (0 = morto), ou None se não leu a tempo."""
        return self.native_int(ped, GET_ENTITY_HEALTH, timeout)

    def native_int(self, ped, handler, timeout):
        """Retorno int32 de native que só recebe o ped, ou None se não leu a tempo."""
        t = self.post(ped, 1, self.p.g.base + handler, bytes(16), 0, 2)
        if not self.wait(t, timeout):
            return None
        return struct.unpack("<i", self.p.g.read(t[0] + E_RET, 4))[0]

    def wanted_level(self, ped):
        """Nível de procurado lido da memória; None se o ped não é de jogador.

        Não usa GET_PLAYER_WANTED_LEVEL (0x3e885a0): ela devolveu 0 com 4 estrelas na tela.
        """
        g = self.p.g
        handle, = struct.unpack("<I", g.read(ped + 0x9C, 4))
        if handle & 0x3E0000 != 0x60000:
            return None
        stride, = struct.unpack("<I", g.read(g.base + INFO_STRIDE, 4))
        at = ((handle & 0x1FFFF) * stride + 0x4A) & 0xFFFFFFFF
        index, = struct.unpack("<H", g.read(self.p.q(g.base + INFO_TABLE) + at * 2, 2))
        if index == 0xFFFF:
            return None
        first, size = struct.unpack("<2Q", g.read(self.p.q(g.base + INFO_POOL) + 0x4A0, 16))
        return struct.unpack("<I", g.read(first + index * size + INFO_WANTED, 4))[0]

    def clear_wanted(self, ped, timeout=2.0) -> bool:
        return self.native(ped, CLEAR_WANTED_LEVEL, b"", 2, timeout)

    def set_invincible(self, ped, on: bool, timeout=2.0) -> bool:
        return self.native(ped, SET_ENTITY_INVINCIBLE, struct.pack("<q", int(on)), 3, timeout)

    def heal(self, ped, health):
        """Enfileira SET_ENTITY_HEALTH (o jogo limita ao máximo do ped)."""
        return self.post(ped, 1, self.p.g.base + SET_ENTITY_HEALTH, bytes(16) + struct.pack("<q16xqq", health, 0, 0), 0, 7)

    def model_id(self, ped) -> int:
        """Id do modelo de um ped (arch+0x5c; índice nos 22 bits baixos)."""
        return struct.unpack("<I", self.p.g.read(self.p.q(ped + 0x20) + 0x5C, 4))[0]

    def helpers(self):
        if getattr(self, "create_at", None) is None:
            b = self.p.alloc(0x1000)
            self.p.write(b, create_code([self.p.g.base + f for f in CREATE_FUNCS]))
            # mov rcx,[rcx]; mov rcx,[rcx+10h]; mov rax,imm64; jmp rax
            self.p.write(b + 0x800, bytes.fromhex("488b09488b491048b8")
                         + struct.pack("<Q", self.p.g.base + DESTROY_ENTITY) + bytes.fromhex("ffe0"))
            self.create_at, self.destroy_at = b, b + 0x800

    def destroy_ped(self, ped, timeout=2.0) -> bool:
        """Marca o ped para destruição pelo jogo (caminho interno de DELETE_ENTITY)."""
        if ped == self.p.ped():
            return False
        self.helpers()
        return self.wait(self.post(ped, 1, self.destroy_at, bytes(16) + struct.pack("<Q", ped), 0, 3), timeout)

    def create_ped(self, model: int, x, y, z, heading=0.0, timeout=5.0) -> int:
        """Cria um ped e devolve o endereço (0 se falhar ou estourar o tempo)."""
        self.helpers()
        c, s = math.cos(heading), math.sin(heading)
        mat = struct.pack("<16f", c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, x, y, z, 1)
        t = self.post(self.p.ped(), 1, self.create_at, bytes(16) + struct.pack("<I12x", model) + mat, 0, 12)
        if not self.wait(t, timeout):
            return 0
        ped = self.p.q(t[0] + E_RET)
        return ped if ped and self.p.g.ped_slot(ped) else 0

    def teleport(self, x, y, z, seconds=0.0, stop=None) -> bool:
        """Posiciona e repete 5/s por `seconds`, enquanto a colisão carrega."""
        end, ok = time.monotonic() + seconds, False
        while True:
            ok = self.place(self.p.ped(), x, y, z, True) or ok
            if time.monotonic() >= end or (stop and stop.is_set()):
                return ok
            time.sleep(0.2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--to", type=float, nargs=3, required=True)
    ap.add_argument("--seconds", type=float, default=0.0)
    a = ap.parse_args()
    t = Teleporter(a.pid)
    ok = t.teleport(*a.to, a.seconds)
    time.sleep(3)
    print(json.dumps({"called": ok, "counts": t.counts(), "pos": [round(v, 3) for v in t.p.g.ped_pos()[1]]}))


if __name__ == "__main__":
    main()
