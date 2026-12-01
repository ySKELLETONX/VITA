"""Desmonta funções do executável pelo RVA (só leitura, estático).

Uso: python -I tools/research/disasm_native.py <exe> <rva>[:nome] ... [--depth N] [--max N]
Segue saltos internos até ret/int3; com --depth, desmonta também os alvos de call.
"""
import argparse
import struct
import sys

import capstone


class Image:
    def __init__(self, path):
        self.f = open(path, "rb")
        head = self.f.read(0x1000)
        pe = struct.unpack_from("<I", head, 0x3C)[0]
        n, = struct.unpack_from("<H", head, pe + 6)
        opt, = struct.unpack_from("<H", head, pe + 20)
        self.sections = []
        for i in range(n):
            o = pe + 24 + opt + i * 40
            vs, va, rs, ra = struct.unpack_from("<4I", head, o + 8)
            self.sections.append((va, max(vs, rs), ra, rs))

    def read(self, rva, size):
        for va, vs, ra, rs in self.sections:
            if va <= rva < va + vs:
                if rva - va >= rs:
                    return bytes(size)
                self.f.seek(ra + rva - va)
                return self.f.read(min(size, rs - (rva - va))).ljust(size, b"\0")
        raise ValueError(hex(rva))


MD = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)


def function(img, rva, limit):
    """Instruções alcançáveis por saltos locais, em ordem de endereço, e alvos de call."""
    todo, seen, calls = [rva], {}, []
    while todo and len(seen) < limit:
        at = todo.pop()
        while at not in seen and len(seen) < limit:
            ins = next(MD.disasm(img.read(at, 16), at, 1), None)
            if ins is None:
                break
            seen[at] = ins
            direct = ins.op_str.startswith("0x")
            if ins.mnemonic == "call" and direct:
                calls.append(int(ins.op_str, 16))
            if ins.mnemonic in ("ret", "int3", "ud2"):
                break
            if ins.mnemonic == "jmp":
                if direct and abs(int(ins.op_str, 16) - rva) < 0x3000:
                    at = int(ins.op_str, 16)
                    continue
                if direct:
                    calls.append(int(ins.op_str, 16))
                break
            if ins.mnemonic.startswith("j") and direct:
                todo.append(int(ins.op_str, 16))
            at += ins.size
    return [seen[k] for k in sorted(seen)], calls


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("rva", nargs="+")
    ap.add_argument("--depth", type=int, default=0)
    ap.add_argument("--max", type=int, default=70)
    a = ap.parse_args()
    img, done = Image(a.exe), set()
    todo = [(int(r.split(":")[0], 16), r.partition(":")[2], 0) for r in a.rva]
    while todo:
        rva, name, d = todo.pop(0)
        if rva in done:
            continue
        done.add(rva)
        ins, calls = function(img, rva, a.max)
        print(f"== {rva:#x} {name} (nivel {d}, {len(ins)} instrucoes)")
        for i in ins:
            print(f"  {i.address:x}  {i.mnemonic} {i.op_str}")
        if d < a.depth:
            todo += [(c, "", d + 1) for c in calls]


if __name__ == "__main__":
    sys.exit(main())
