"""Descompacta o corpo ASAV ja decifrado; nao modifica o save original.

O jogo usa LZ4 block em 0x2220a50. A entrada e o arquivo gerado por
probe_save_transform.py: cabecalho ASAV (0x170), corpo transformado, MAC (0x20).
"""
from __future__ import annotations

import argparse
import struct
from pathlib import Path


def lz4_block(data: bytes, expected: int) -> bytes:
    out = bytearray()
    p = 0
    while p < len(data):
        token = data[p]
        p += 1
        lit = token >> 4
        if lit == 15:
            while True:
                n = data[p]; p += 1; lit += n
                if n != 255: break
        if p + lit > len(data): raise ValueError(f"literal outside input at {p:#x}")
        out.extend(data[p:p + lit]); p += lit
        if p == len(data): break
        if p + 2 > len(data): raise ValueError(f"missing match offset at {p:#x}")
        distance = struct.unpack_from('<H', data, p)[0]; p += 2
        if not distance or distance > len(out): raise ValueError(f"bad match offset {distance} at {p:#x}")
        match = (token & 15) + 4
        if (token & 15) == 15:
            while True:
                n = data[p]; p += 1; match += n
                if n != 255: break
        for _ in range(match): out.append(out[-distance])
        if len(out) > expected: raise ValueError(f"output longer than {expected}")
    if len(out) != expected: raise ValueError(f"output {len(out)} != expected {expected}")
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--file', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    raw = a.file.read_bytes()
    if raw[:4] != b'ASAV': raise ValueError('expected ASAV')
    # ASAV+0x1c stores total plaintext size including the 0x170-byte header.
    unpacked = struct.unpack_from('<I', raw, 0x1c)[0] - 0x170
    packed = raw[0x170:-0x20]
    for pad in range(0, 17):
        try:
            body = lz4_block(packed[:len(packed) - pad] if pad else packed, unpacked)
        except (ValueError, IndexError):
            continue
        a.out.write_bytes(body)
        print(f'packed={len(packed)-pad} padding={pad} unpacked={len(body)} prefix={body[:32].hex()}')
        return
    raise ValueError('no valid LZ4 block with padding 0..16')


if __name__ == '__main__': main()
