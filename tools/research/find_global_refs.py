"""Instruções com operando rip-relativo a um ou mais globais (varredura estática da seção de código).

Uso: python -I -B tools/research/find_global_refs.py <exe> <rva> ...
"""
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from disasm_native import MD, Image  # noqa: E402


def refs(img, targets):
    out = []
    for va, vs, ra, rs in img.sections:
        if rs < 0x100000:
            continue
        img.f.seek(ra)
        raw = np.frombuffer(img.f.read(rs), dtype=np.uint8)
        for shift in range(4):
            d = raw[shift:shift + (len(raw) - shift) // 4 * 4].view("<i4").astype(np.int64)
            at = va + shift + np.arange(len(d), dtype=np.int64) * 4 + 4
            for t in targets:
                for extra in (0, 1, 4):  # imediato depois do deslocamento
                    for i in np.nonzero(d + at + extra == t)[0]:
                        out.append((t, int(at[i]) - 4))
    return sorted(set(out))


def instruction(img, disp, target):
    """Instrução que contém o deslocamento em `disp` e aponta para `target`."""
    for back in range(8, 1, -1):
        ins = next(MD.disasm(img.read(disp - back, 16), disp - back, 1), None)
        if ins and ins.address < disp < ins.address + ins.size and "rip" in ins.op_str:
            s = ins.op_str.split("rip", 1)[1].split("]")[0].replace(" ", "")
            if s and ins.address + ins.size + int(s, 16) == target:
                return ins
    return None


def main():
    img = Image(sys.argv[1])
    for t, disp in refs(img, [int(x, 16) for x in sys.argv[2:]]):
        ins = instruction(img, disp, t)
        if ins:
            print(f"{t:#x}  {ins.address:x}  {ins.mnemonic} {ins.op_str}")


if __name__ == "__main__":
    main()
