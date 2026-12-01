"""Lista de chamadas a funções do jogo, executada de uma vez na thread do jogo (build e95020b2...).

Cada passo: {u64 função, u64 a0..a4, u32 indiretos, u32 0, u64 destino}, 0x40 bytes. Bit i de `indiretos`:
o argumento i é lido do endereço dado (os quatro primeiros). O retorno vai para `destino`, se houver.
Funções 1 a 5 são próprias: gravar u32 em a0+a1, OU de um byte em a0+a1, parar se a0 for nulo, ler u64 de
a0+a1 e somar a0+a1. Tudo roda com o mutex dos handlers de native (0xaad44e0). ret: passos executados.
"""
from __future__ import annotations

import struct
import threading

MUTEX, LOCK, UNLOCK = 0xAAD44E0, 0x4B40, 0x4D9DAB0
WRITE, OR_BYTE, STOP_IF_NULL, READ, ADD = 1, 2, 3, 4, 5
FRAME, FRAMES, FRAMES_AT, DATA_AT, STEP, MAX_STEPS = 0x2000, 8, 0x1000, 0x1000, 0x40, 0x40
CODE = ("535657415441554883ec40488b19488b710848c70600000000488b7b10448b631848b9{mutex}48b8{lock}ffd04585e40f84"
        "a7000000488b4f08488b57104c8b47184c8b4f20488b4728448b573041f6c2017403488b0941f6c2027403488b1241f6c20474"
        "034d8b0041f6c20874034d8b094889442420488b074883f810733a83f801741683f802741783f803741883f804742083f80574"
        "15eb2d44890411eb2744080411eb214885c97431eb1a488d0411eb08488b0411eb02ffd04c8b57384d85d274034989024883c7"
        "4041ffcc41bd0100000048ff06e950ffffff48b9{mutex}48b8{unlock}ffd04883c440415d415c5f5e5bc3")


def code(base: int) -> bytes:
    return bytes.fromhex(CODE.format(**{k: struct.pack("<Q", base + v).hex()
                                        for k, v in (("mutex", MUTEX), ("lock", LOCK), ("unlock", UNLOCK))}))


class Ref(int):
    """Endereço cujo conteúdo (u64) é o argumento."""


class Frame:
    """Dados e passos de um pedido. Os endereços valem até o quadro ser reutilizado, 8 pedidos depois."""

    def __init__(self, base, at):
        self.base, self.at, self.data, self.steps = base, at, bytearray(), []

    def mem(self, data: bytes) -> int:
        self.data += bytes(-len(self.data) % 16)
        at = self.at + DATA_AT + len(self.data)
        self.data += data
        if len(self.data) > FRAME - DATA_AT:
            raise ValueError("dados demais")
        return at

    def text(self, data: bytes) -> int:
        return self.mem(data + b"\0")

    def slot(self) -> int:
        return self.mem(bytes(8))

    def call(self, fn: int, *args, to=0):
        if len(self.steps) >= MAX_STEPS:
            raise ValueError("passos demais")
        mask = sum(1 << i for i, a in enumerate(args[:4]) if isinstance(a, Ref))
        values = [int(a) & (2**64 - 1) for a in args] + [0] * (5 - len(args))
        self.steps.append(struct.pack("<6QI4xQ", fn if fn < 16 else self.base + fn, *values, mask, to))

    def native(self, handler: int, args: bytes) -> int:
        """Handler de native (recebe o contexto); devolve o endereço do retorno."""
        a, r = self.mem(args), self.mem(bytes(16))
        self.call(handler, self.mem(struct.pack("<QQII", a, r, len(args) // 8, 1)))
        return r


class GameCalls:
    def __init__(self, engine):
        self.engine, self.block, self.n, self.lock = engine, None, 0, threading.RLock()
        self.late: dict[int, tuple] = {}   # quadro -> pedido que não respondeu a tempo

    def frame(self) -> Frame:
        p = self.engine.p
        if self.block is None:
            block = p.alloc(FRAMES_AT + FRAME * FRAMES)
            p.write(block, code(p.g.base))
            self.block = block
        self.waiting()
        for _ in range(FRAMES):
            self.n = (self.n + 1) % FRAMES
            if self.n not in self.late:
                return Frame(p.g.base, self.block + FRAMES_AT + FRAME * self.n)
        raise BlockingIOError  # o jogo está parado: todos os quadros ainda vão ser lidos

    def waiting(self):
        """Pedidos atrasados que o jogo ainda vai executar. O quadro deles não pode ser reescrito."""
        for n, (entry, done, skip) in list(self.late.items()):
            if struct.unpack("<2Q", self.engine.p.g.read(entry + 0x38, 24)[:16]) != (done, skip):
                del self.late[n]
        return len(self.late)

    def run(self, f: Frame, timeout=5.0):
        """True se todos os passos rodaram, False se parou antes, None sem resposta (pode rodar depois)."""
        p = self.engine.p
        p.write(f.at + DATA_AT, bytes(f.data) or b"\0")
        p.write(f.at, b"".join(f.steps))
        t = self.engine.post(p.ped(), 1, self.block, bytes(16) + struct.pack("<QQ", f.at, len(f.steps)), 0, 4)
        if t is None:
            raise BlockingIOError  # fila do jogo cheia
        if not self.engine.wait(t, timeout):
            self.late[(f.at - self.block - FRAMES_AT) // FRAME] = t
            return None
        return p.q(t[0] + 0x70) == len(f.steps)
