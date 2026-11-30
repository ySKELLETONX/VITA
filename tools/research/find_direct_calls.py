"""Lista CALL rel32 para RVAs especificados no executavel original."""
import argparse
import struct

import pefile


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("target", nargs="+", type=lambda s: int(s, 0))
    a = ap.parse_args()
    p = pefile.PE(a.exe, fast_load=True)
    raw = p.__data__
    targets = set(a.target)
    for sec in p.sections:
        if not sec.Characteristics & 0x20000000:
            continue
        b = raw[sec.PointerToRawData:sec.PointerToRawData + sec.SizeOfRawData]
        i = b.find(b"\xe8")
        while i >= 0 and i + 5 <= len(b):
            dst = sec.VirtualAddress + i + 5 + struct.unpack_from("<i", b, i + 1)[0]
            if dst in targets:
                print(f"{sec.VirtualAddress + i:#x} -> {dst:#x}")
            i = b.find(b"\xe8", i + 1)


if __name__ == "__main__":
    main()
