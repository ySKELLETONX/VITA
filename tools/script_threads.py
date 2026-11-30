"""Lista threads da VM de scripts {id, thread, programa, hash, codigo, tamanho} (somente leitura)."""
import json
import struct
import sys

from read_player import Game

RVA_CAP, RVA_TAB = 0x98C1840, 0x98C1848


def threads(g):
    cap = struct.unpack("<I", g.read(g.base + RVA_CAP, 4))[0]
    tab = struct.unpack("<Q", g.read(g.base + RVA_TAB, 8))[0]
    out = []
    raw = g.read(tab, cap * 16)
    for i in range(cap):
        tid, _, th = struct.unpack_from("<IIQ", raw, i * 16)
        if not th:
            continue
        try:
            prog = struct.unpack("<Q", g.read(th + 0x270, 8))[0]
            hd = g.read(prog, 0x100)
        except OSError:
            continue
        nn, size = struct.unpack_from("<II", hd, 0xB8)
        out.append({"id": tid, "thread": th, "prog": prog, "hash": f"{struct.unpack_from('<I', hd, 0x10)[0]:08x}",
                    "code": struct.unpack_from("<Q", hd, 0xE8)[0], "size": size, "natives": nn})
    return out


if __name__ == "__main__":
    for r in threads(Game(int(sys.argv[1]))):
        print(json.dumps(r))
