"""Gera docs/developers/natives-data.js: índice das natives da build e95020b2 por análise estática.

Uso: python tools/build_native_reference.py <game_scarlett_master.exe>

Lê apenas o executável (conferido por SHA-256) e tools/natives_e95020b2.json; nada é executado.
Um handler só entra se tiver o padrão completo: `cmp dword [rcx+0x10],0; js` e, no ramo do js,
a gravação do próprio hash. Argumentos e retorno são inferidos do que o handler lê e grava:
são um limite inferior (um argumento que o handler não lê não aparece) e não têm nome.

Tipos: i int32, b bool, f float, q 64 bits, v Vector3, x 16 bytes (referência de entidade OU
Vector3), s estrutura; referência resolvida como P CPed, V CVehicle, E CEntity, D CDynamicEntity,
O CObject, F fwEntity, U classe 0x830b8272 (sem nome), R entidade sem classe conferida.
Retorno: n nenhum observado, i, b, f, q, x, ? (forma não reconhecida).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import sys

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

SHA = "e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993"
# Rotinas que resolvem a referência (0x4372d0) e conferem a classe pela vtable: joaat(nome) em
# mov edx. 0x9cec50b6 = CObject e 0x9423cddb = fwEntity batem com o nome; 0x830b8272 não tem nome.
RESOLVERS = {0x526E340: "P", 0xD35050: "V", 0x350170: "E", 0x7BA630: "D", 0x133BBD0: "O", 0xC51680: "F",
             0x445650: "U", 0x445600: "U", 0x4372D0: "R"}
CLASSES = "PVEDOFUR"
MAX_DEPTH = 4
MOVES = ("mov", "vmovaps", "vmovups", "movaps")
VECTOR_OPS = ("vaddps", "vsubps", "vmulps", "vdivps", "vdpps", "vmaxps", "vminps", "vcmpps", "vshufps", "vpermilps",
              "vmovshdup", "vinsertps", "vblendps", "vfmadd213ps", "vfmadd231ps", "vroundps", "vextractps")
VOLATILE = ("rax", "rcx", "rdx", "r8", "r9", "r10", "r11")
GAP = 0x10000  # handlers mais distantes que isso ficam em grupos diferentes
MIN_GROUP = 100
HERE = os.path.dirname(os.path.abspath(__file__))
WIDE = {}
for _r in "abcd":
    WIDE.update({f"e{_r}x": f"r{_r}x", f"{_r}x": f"r{_r}x", f"{_r}l": f"r{_r}x", f"{_r}h": f"r{_r}x"})
for _r in ("si", "di", "bp", "sp"):
    WIDE.update({f"e{_r}": f"r{_r}", _r: f"r{_r}", f"{_r}l": f"r{_r}"})
for _i in range(8, 16):
    WIDE.update({f"r{_i}{s}": f"r{_i}" for s in "dwb"})
MEM = re.compile(r"(byte|word|dword|qword|xmmword|ymmword) ptr \[(\w+)(?: ([+-]) (0x[0-9a-f]+|\d+))?\]")
LEA = re.compile(r"(\w+), \[(\w+)(?: \+ (0x[0-9a-f]+|\d+))?\]$")


def wide(r):
    if r.startswith("ymm"):
        return "x" + r[1:]
    return WIDE.get(r, r)


class Image:
    def __init__(self, path):
        with open(path, "rb") as f:
            self.d = f.read()
        if hashlib.sha256(self.d).hexdigest() != SHA:
            raise SystemExit("executável de outra build")
        u = lambda fmt, o: struct.unpack_from(fmt, self.d, o)
        pe, = u("<I", 0x3C)
        n, = u("<H", pe + 6)
        opt, = u("<H", pe + 20)
        self.secs = [u("<IIII", pe + 24 + opt + 40 * i + 8) for i in range(n)]  # vsize, rva, rawsize, raw
        rva, size = u("<II", pe + 24 + 112 + 8 * 3)
        o = self.off(rva)
        self.ends = {}
        for i in range(0, size, 12):
            a, b, _ = u("<III", o + i)
            self.ends[a] = b
        self.md = Cs(CS_ARCH_X86, CS_MODE_64)
        self.cache = {}

    def off(self, rva):
        for vs, a, rs, raw in self.secs:
            if a <= rva < a + min(vs, rs):
                return rva - a + raw
        raise ValueError(hex(rva))

    def code(self, rva, limit=0x100):
        size = min(self.ends.get(rva, rva + limit) - rva, 0x4000)
        o = self.off(rva)
        return [(x.address, x.mnemonic, x.op_str) for x in self.md.disasm(self.d[o:o + size], rva)]

    def kinds(self, rva, depth=0):
        """Uso de cada ponteiro recebido (rcx, rdx, r8, r9): classe de entidade ou "v" (vetor).

        Segue a rotina em linha reta, inclusive a cópia dos 16 bytes para a pilha dela e as
        rotinas chamadas com o ponteiro ou a cópia. Só conta uma classe quando o próprio dado
        chega a um resolvedor; vetor, quando é lido ou operado como floats.
        """
        key = rva, depth
        if key in self.cache:
            return self.cache[key]
        self.cache[key] = out = {}
        try:
            code = self.code(rva)
        except ValueError:
            return out
        if code and code[0][1] == "jmp" and re.fullmatch(r"0x[0-9a-f]+", code[0][2]):
            if depth < MAX_DEPTH:
                out.update(self.kinds(int(code[0][2], 16), depth + 1))
            return out
        regs = {r: ("ptr", r) for r in ("rcx", "rdx", "r8", "r9")}
        stack = {}

        def origin(reg):
            v = regs.get(reg)
            if v and v[0] == "ptr":
                return v[1]
            return stack.get(v[1]) if v and v[0] == "sp" else None

        for _, m, o in code[:120]:
            ops = o.split(", ")
            if m == "ret" or (m == "jmp" and not o.startswith("0x")):
                break
            if m in ("call", "jmp"):
                target = int(o, 16) if o.startswith("0x") else 0
                if m == "jmp" and rva <= target < rva + 0x4000:
                    break
                sub = {"rcx": RESOLVERS[target]} if target in RESOLVERS else                     self.kinds(target, depth + 1) if target and depth < MAX_DEPTH else {}
                for r, cls in sub.items():
                    a = origin(r)
                    if a and (a not in out or out[a] == "v"):
                        out[a] = cls
                if m == "jmp":
                    break
                for r in list(regs):
                    if r in VOLATILE or re.fullmatch(r"xmm[0-5]", r):
                        regs.pop(r)
                continue
            mem = MEM.search(o)
            load = None
            if m == "lea":
                x = LEA.match(o)
                regs.pop(wide(ops[0]), None)
                if x and x[2] == "rsp":
                    regs[wide(ops[0])] = ("sp", int(x[3] or "0", 0))
                continue
            if mem:
                base, disp = regs.get(mem[2]), int(mem[4] or "0", 0)
                store = mem.start() == 0 and m not in ("cmp", "test", "vucomiss", "vcomiss", "push")
                if base and base[0] == "ptr" and not store:
                    if (m in VECTOR_OPS and mem[1] == "xmmword") or (m.endswith("ss") and disp in (4, 8)):
                        out.setdefault(base[1], "v")
                    elif disp == 0 and mem[1] in ("qword", "xmmword") and m in ("mov", "vmovups", "vmovaps", "vmovsd", "vmovq"):
                        load = ("val", base[1])
                if store and (mem[2] == "rsp" or (base and base[0] == "sp")):
                    at = disp + (base[1] if base and base[0] == "sp" else 0)
                    s = regs.get(wide(ops[-1]))
                    stack.pop(at, None)
                    if s and s[0] == "val":
                        stack[at] = s[1]
            if m in VECTOR_OPS:
                for r in ops[1:]:
                    s = regs.get(wide(r))
                    if s and s[0] == "val":
                        out.setdefault(s[1], "v")
            if m in ("cmp", "test", "push") or "[" in ops[0]:
                continue
            src = regs.get(wide(ops[1])) if m in MOVES and len(ops) == 2 and "[" not in o else None
            dst = wide(ops[0])
            regs.pop(dst, None)
            if load or src:
                regs[dst] = load or src
        return out


def analyse(img, rva, want):
    """(argumentos {slot: tipo}, retorno) ou None se o padrão de native não estiver presente."""
    code = img.code(rva)
    js = next((i for i, c in enumerate(code[:16]) if c[1] == "js"), None)
    if js is None or code[js - 1][1] not in ("cmp", "mov") or not any(
            m == "cmp" and o == "dword ptr [rcx + 0x10], 0" for _, m, o in code[:js]):
        return None
    tail = int(code[js][2], 16)
    t = next((i for i, c in enumerate(code) if c[0] == tail), None)
    if t is None or not any(m == "movabs" and int(o.split(", ")[1], 0) & (2**64 - 1) == want
                            for _, m, o in code[t:t + 14]):
        return None
    t_end = next((i for i in range(t, len(code)) if code[i][1] == "jmp"), len(code) - 1)
    code = [c for i, c in enumerate(code) if not t <= i <= t_end]

    regs = {"rcx": ("ctx",)}
    stack, args, hi, ret = {}, {}, set(), "n"

    def add(slot, kind):
        args.setdefault(slot, set()).add(kind)

    def stack_slot(reg):
        v = regs.get(reg)
        return stack.get(v[1]) if v and v[0] == "sp" else None

    for k, (_, m, o) in enumerate(code):
        ops = o.split(", ")
        mem = MEM.search(o)
        load = None
        if m == "call" or (m == "jmp" and o.startswith("0x") and not code[0][0] <= int(o, 16) < code[0][0] + 0x4000):
            target = int(o, 16) if o.startswith("0x") else 0
            kinds = {"rcx": RESOLVERS[target]} if target in RESOLVERS else img.kinds(target) if target else {}
            for r, cls in kinds.items():
                s = stack_slot(r)
                if s is not None:
                    add(s, cls)
                elif regs.get(r) == ("args",) and cls != "v":
                    add(0, cls)  # passou o próprio vetor de argumentos
            for r in list(regs):
                if r in VOLATILE or re.fullmatch(r"xmm[0-5]", r):
                    regs.pop(r)
            continue
        if m == "lea":
            x = LEA.match(o)
            dst = wide(ops[0])
            regs.pop(dst, None)
            if x and x[2] == "rsp":
                regs[dst] = ("sp", int(x[3] or "0", 0))
            elif x and regs.get(x[2], ("",))[0] == "args":
                add(int(x[3] or "0", 0) // 8, "s")
            continue
        if mem:
            size, base, sign, disp = mem[1], mem[2], mem[3], int(mem[4] or "0", 0)
            v = regs.get(base)
            store = mem.start() == 0 and m not in ("cmp", "test", "vucomiss", "vcomiss", "push")
            if v and v[0] == "ctx" and m == "mov" and size == "qword" and not store and disp in (0, 8):
                load = ("args",) if disp == 0 else ("ret",)
            elif v and v[0] == "args" and sign != "-":
                slot, part = disp // 8, disp % 8
                if store:
                    add(slot, "s")  # parâmetro de saída
                elif part:
                    hi.add(slot)
                    add(slot, "f" if m.endswith("ss") or "ps" in m else "s")
                elif size == "ymmword":
                    add(slot, "s")
                elif size == "xmmword":
                    add(slot, "x")
                    load = ("slot", slot)
                elif m in ("vmovss", "movss") or m.endswith("ss") or m == "vinsertps" or (size == "dword" and "xmm" in o):
                    add(slot, "f")
                elif "xmm" in o:
                    add(slot, "2")  # dois floats empacotados
                elif size == "qword":
                    add(slot, "q")
                    load = ("slot", slot)
                elif m == "cmp" and ops[-1] == "0":
                    add(slot, "b" if any(c[1] in ("setne", "sete") for c in code[k + 1:k + 8]) else "i")
                else:
                    add(slot, "i")
                    load = ("int", slot)
            elif v and v[0] == "ret" and store and disp == 0:
                src = ops[-1]
                prev = [c for c in code[max(0, k - 4):k]]
                if size == "xmmword":
                    ret = "x"
                elif src.startswith("xmm"):
                    ret = "f" if size == "dword" else "?"
                elif size == "dword":
                    ret = "i"
                elif any(c[1] == "movzx" and re.search(r", \w*[lb]$", c[2]) for c in prev):
                    ret = "b"
                elif any(c[1] in ("cdqe", "movsxd") for c in prev):
                    ret = "i"
                else:
                    ret = "q"
            elif v and v[0] == "ret":
                ret = "?" if ret == "n" else ret
            if store and (base == "rsp" or (v and v[0] == "sp")):
                at = disp + (v[1] if v and v[0] == "sp" else 0)
                s = regs.get(wide(ops[-1]))
                stack.pop(at, None)
                if s and s[0] == "slot":
                    stack[at] = s[1]
        if m == "test" and len(ops) == 2 and ops[0] == ops[1]:
            s = regs.get(wide(ops[0]))
            if s and s[0] == "int" and any(c[1] in ("setne", "sete") for c in code[k + 1:k + 5]):
                args[s[1]] = {"b"}
            continue
        if m in VECTOR_OPS:
            for r in ops[1:]:
                s = regs.get(wide(r))
                if s and s[0] == "slot":
                    add(s[1], "v")
        if m in ("cmp", "push", "vzeroupper") or not ops or "[" in ops[0]:
            continue
        dst = wide(ops[0])
        src = regs.get(wide(ops[1])) if m in MOVES and len(ops) == 2 and "[" not in o else None
        regs.pop(dst, None)
        if load or src:
            regs[dst] = load or src

    out, slot, top = [], 0, max(args, default=-1)
    while slot <= top:
        kinds = args.get(slot, set())
        cls = next((c for c in CLASSES if c in kinds), None)
        if "s" in kinds:
            out.append("s")
            return "".join(out), ret  # daí em diante não dá para separar os argumentos
        if slot in hi or "2" in kinds or (not cls and "v" in kinds):  # floats nos 4 bytes altos: só vetor
            out.append("v")
            slot += 2
        elif cls or "x" in kinds:
            out.append(cls or "x")
            slot += 2
        else:
            out.append("_" if not kinds else "b" if kinds == {"b"} else "f" if kinds == {"f"} else
                       "q" if "q" in kinds else "i")
            slot += 1
    return "".join(out), ret


def main():
    img = Image(sys.argv[1])
    with open(os.path.join(HERE, "natives_e95020b2.json"), encoding="utf-8") as f:
        table = {int(h, 16): int(r, 16) for h, r in json.load(f)["handlers"].items()}
    rows, rejected = [], 0
    for h, rva in sorted(table.items(), key=lambda x: x[1]):
        a = analyse(img, rva, h) if rva in img.ends else None
        if a is None:
            rejected += 1
        else:
            rows.append((h, rva, *a))
    groups, last = [], None
    for h, rva, a, r in rows:
        if last is None or rva - last > GAP:
            groups.append([])
        groups[-1].append((h, rva, a, r))
        last = rva
    big = [g for g in groups if len(g) >= MIN_GROUP]
    small = [x for g in groups if len(g) < MIN_GROUP for x in g]
    out = [{"first": f"{g[0][1]:x}", "last": f"{g[-1][1]:x}",
            "rows": [[f"{h:016x}", f"{rva:x}", a, r] for h, rva, a, r in g]} for g in big]
    out.append({"other": True, "rows": [[f"{h:016x}", f"{rva:x}", a, r] for h, rva, a, r in small]})
    data = {"build": SHA, "total": len(rows), "rejected": rejected, "groups": out}
    path = os.path.join(HERE, "..", "docs", "developers", "natives-data.js")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("// Gerado por tools/build_native_reference.py; não editar.\nwindow.VITA_NATIVES = ")
        f.write(json.dumps(data, separators=(",", ":")).replace('],["', '],\n["') + ";\n")
    print(json.dumps({k: data[k] for k in ("total", "rejected")}), [len(g["rows"]) for g in out])


if __name__ == "__main__":
    main()
