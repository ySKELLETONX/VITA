"""native.call: chamada de natives conferida pelo catálogo da build (native_catalog_e95020b2.json).

O servidor só manda hash e valores. Quantidade, tipo e ordem dos argumentos são os do catálogo;
referência de entidade é feita pelo próprio jogo (0x2a6520) e nunca vem do servidor; ponteiros só os
de saída, para memória desta ponte. São recusadas: natives que alcançam a thread de script, as que
derrubaram o jogo num ensaio, e as que pedem estrutura, texto de script ou mais de 16 bytes de retorno.
"""
from __future__ import annotations

import json
import math
import os
import struct

# args do stub: +0 referência da entidade do pedido, +0x10 handler, +0x18 argumentos da native.
# mov rax,[rcx]; mov rdx,[rax+10h]; add rax,18h; mov [rcx],rax; jmp rdx
THUNK = bytes.fromhex("488b01488b50104883c018488901ffe2")
# Devolve a referência de 16 bytes gravada pelo stub:
# mov rax,[rcx]; mov rdx,[rcx+8]; movups xmm0,[rax]; movups [rdx],xmm0; ret
COPY_REF = bytes.fromhex("488b01488b51080f10000f1102c3")
COPY_AT, OUT_AT, OUT_FRAME, OUT_FRAMES = 0x40, 0x100, 0x100, 8   # no bloco alocado no jogo
THREAD, CRASHED = 1, 2
ENTITY, MAX_REFS, MAX_ARGS = "PVOE", 256, 12
OUTS = {"I": "<i", "H": "<I", "B": "<i", "F": "<f", "W": "<3f"}
HERE = os.path.dirname(os.path.abspath(__file__))


class NativeError(Exception):
    """str(e) é o código devolvido ao servidor."""


def load():
    """{hash: [rva, nome, namespace, confiança, tipos, retorno, opções, parâmetros, dedução]}"""
    with open(os.path.join(HERE, "native_catalog_e95020b2.json"), encoding="utf-8") as f:
        return {int(k, 16): v for k, v in json.load(f)["natives"].items()}


def refusal(entry):
    """Motivo fixo para nunca chamar a native, ou ''."""
    sig, ret, flags = entry[4:7]
    if flags & THREAD:
        return "needs_script_thread"
    if flags & CRASHED:
        return "known_crash"
    return "unsupported_native" if set(sig) & set("psA") or ret in "XA" else ""


def number(v, lo, hi):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not lo <= v <= hi:
        raise NativeError("invalid_command")
    return v


def integer(t, v):
    if t == "q":
        if isinstance(v, str):  # 64 bits viajam como texto hexadecimal
            try:
                v = int(v, 16)
            except ValueError:
                raise NativeError("invalid_command") from None
        lo, hi = -2**63, 2**64 - 1
    else:
        lo, hi = (0, 1) if t == "b" else (-2**31, 2**32 - 1)
    if not isinstance(v, int):
        raise NativeError("invalid_command")
    number(v, lo, hi)
    return struct.pack("<Q", v % 2**64)


class Args:
    """Codifica os argumentos de uma native conforme os tipos do catálogo."""

    def __init__(self, refs, entity, reference, out_base):
        """refs: {id: (16 bytes, classe)}; entity(arg) -> (endereço, classe); reference(endereço) -> 16 bytes."""
        self.refs, self.entity, self.reference, self.out_base = refs, entity, reference, out_base

    def encode(self, sig, values):
        """(bytes, endereço da entidade que vai no próprio pedido ou None, tipos de saída)."""
        want = [(t, a.get("t"), a.get("v")) if isinstance(a, dict) else None for t, a in zip(sig, values)]
        if len(values) != len(sig) or None in want:
            raise NativeError("invalid_command")
        outs = [t for t in sig if t in OUTS]
        plain = [self.value(t, kind, v, outs) if t not in ENTITY else None for t, kind, v in want]
        found = [self.find(t, kind, v) if t in ENTITY else None for t, kind, v in want]
        # Só depois de tudo conferido o jogo é chamado para fazer referências.
        out, first, n = b"", None, 0
        for i, t in enumerate(sig):
            if t in ENTITY:
                raw, address = found[i]
                if raw is None and i == 0:  # o stub faz a referência e chama na mesma hora
                    first, raw = address, bytes(16)
                out += raw if raw is not None else self.reference(address)
            elif t in OUTS:
                out += struct.pack("<Q", self.out_base + 0x10 * n)
                n += 1
            else:
                out += plain[i]
        return out, first, outs

    @staticmethod
    def value(t, kind, v, outs):
        if t in OUTS:
            if kind != "out" or len(outs) > 12:
                raise NativeError("invalid_command")
            return b""
        if t == "v" and kind == "vec3" and isinstance(v, list) and len(v) == 3:
            return struct.pack("<4f", *(number(x, -3e38, 3e38) for x in v), 0)
        if t == "f" and kind in ("float", "int"):
            return struct.pack("<fI", number(v, -3e38, 3e38), 0)
        if t in "ihbq" and kind in ("int", "long"):
            return integer(t, v)
        raise NativeError("invalid_command")

    def find(self, t, kind, v):
        """(referência pronta ou None, endereço)."""
        if kind == "null":
            return bytes(16), 0
        if kind == "ref":
            if not isinstance(v, int) or v not in self.refs:
                raise NativeError("invalid_handle")
            raw, cls = self.refs[v]
            if t != "E" and cls not in ("E", t):
                raise NativeError("wrong_entity_type")
            return raw, 0
        if kind not in ("local_ped", "entity"):
            raise NativeError("invalid_command")
        address, cls = self.entity(kind, v)
        if t not in ("E", cls):
            raise NativeError("wrong_entity_type")
        return None, address


def decode(ret, raw):
    """Campos do resultado a partir dos 16 bytes de retorno (referências ficam com quem chama)."""
    if ret == "v":
        v = struct.unpack_from("<3f", raw)
        if not all(map(math.isfinite, v)):
            raise NativeError("invalid_result")
        return {"vec": list(v)}
    return {} if ret == "n" or ret in ENTITY else {"raw": f"{struct.unpack_from('<Q', raw)[0]:016x}"}


def decode_out(t, raw):
    v = struct.unpack_from(OUTS[t], raw)
    if t in "FW" and not all(map(math.isfinite, v)):
        raise NativeError("invalid_result")
    return list(v) if t == "W" else v[0]
