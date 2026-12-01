"""Diz se uma função alcança, por calls diretos, quem depende da thread de script corrente.

Uso: python -I -B tools/research/script_context_check.py <exe> <rva>[:nome] ... [--depth N]

Chamar um handler assim fora da VM de script derruba o jogo: PAUSE_CLOCK (0x3cd53c0) caiu em
0x29974e8 em 30/11/2026, porque 0xa54d90 devolveu nulo. Só calls e saltos diretos são seguidos:
"nada encontrado" não prova ausência (chamadas virtuais ficam de fora).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from disasm_native import Image, function  # noqa: E402

CONTEXT = {0xA54D90: "thread de script corrente", 0x4F61E80: "id do script corrente"}


def reach(img, rva, depth, limit=400):
    """Caminhos (lista de RVAs) até CONTEXT, em largura."""
    todo, seen, found = [(rva, [rva])], {rva}, []
    while todo:
        at, path = todo.pop(0)
        if at in CONTEXT:
            found.append(path)
            continue
        if len(path) > depth:
            continue
        for c in function(img, at, limit)[1]:
            if c not in seen:
                seen.add(c)
                todo.append((c, path + [c]))
    return found, len(seen)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("rva", nargs="+")
    ap.add_argument("--depth", type=int, default=3)
    a = ap.parse_args()
    img = Image(a.exe)
    for r in a.rva:
        rva, _, name = r.partition(":")
        found, n = reach(img, int(rva, 16), a.depth)
        print(f"{rva} {name}: {n} funcoes vistas; " + ("sem dependencia encontrada" if not found else "; ".join(
            " -> ".join(map(hex, p)) + f" ({CONTEXT[p[-1]]})" for p in found)))


if __name__ == "__main__":
    main()
