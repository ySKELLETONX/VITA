"""Clone da vtable do ped local com stubs nativos (sem Frida; perfil isolado).

Nenhum byte de código do título é alterado: copia a vtable para memória nova e
troca só o ponteiro do ped local. --probe conta chamadas por slot, com a última
thread e o último endereço de retorno. A memória nunca é liberada: o ponteiro
original é reposto com --restore, mas stubs em execução continuam válidos.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from read_player import Game, RVA_LOCAL_PED  # noqa: E402

k = ctypes.WinDLL("kernel32", use_last_error=True)
k.OpenProcess.restype = wt.HANDLE
k.VirtualAllocEx.restype = ctypes.c_void_p
k.VirtualAllocEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k.WriteProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
VTABLE, SLOTS = 0x62F7170, 125


class Proc:
    def __init__(self, pid):
        self.g = Game(pid)
        self.h = k.OpenProcess(0x8 | 0x10 | 0x20 | 0x400, False, pid)
        if not self.h:
            raise OSError("OpenProcess")

    def q(self, a):
        return struct.unpack("<Q", self.g.read(a, 8))[0]

    def write(self, a, data):
        n = ctypes.c_size_t()
        if not k.WriteProcessMemory(self.h, a, data, len(data), ctypes.byref(n)) or n.value != len(data):
            raise OSError(f"escrita {a:#x}")

    def alloc(self, size):
        a = k.VirtualAllocEx(self.h, None, size, 0x3000, 0x40)
        if not a:
            raise OSError("VirtualAllocEx")
        return a

    def ped(self):
        return self.q(self.g.base + RVA_LOCAL_PED)


def probe_image(base, orig):
    """Uma pagina por conjunto: dados (32 bytes/slot) e stubs (64 bytes/slot)."""
    data, code, vt = base + 0x100, base + 0x100 + SLOTS * 32, base + 0x100 + SLOTS * 96
    out = bytearray(0x100 + SLOTS * 96 + 8 + SLOTS * 8 + 64)
    for i, fn in enumerate(orig):
        d, c = data + i * 32, code + i * 64
        struct.pack_into("<4Q", out, d - base, fn, 0, 0, 0)
        s = bytearray()

        def rip(op, target, imm=0):
            s.extend(op)
            s.extend(struct.pack("<i", target - (c + len(s) + 4 + imm)))
        s += b"\x48\x8b\x04\x24"                       # mov rax,[rsp]
        rip(b"\x48\x89\x05", d + 16)                   # mov [ret],rax
        s += b"\x65\x8b\x04\x25\x48\x00\x00\x00"       # mov eax,gs:[48h]
        rip(b"\x89\x05", d + 24)                       # mov [tid],eax
        rip(b"\xf0\x48\xff\x05", d + 8)                # lock inc [cnt]
        rip(b"\xff\x25", d)                            # jmp [orig]
        out[c - base:c - base + len(s)] = s
        struct.pack_into("<Q", out, vt - base + 8 + i * 8, c)
    return bytes(out), data, vt + 8


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--seconds", type=float, default=5)
    a = ap.parse_args()
    p = Proc(a.pid)
    ped, orig_vt = p.ped(), p.g.base + VTABLE
    if p.q(ped) != orig_vt:
        raise SystemExit("vtable inesperada")
    orig = struct.unpack(f"<{SLOTS}Q", p.g.read(orig_vt, SLOTS * 8))
    base = p.alloc(0x8000)
    img, data, vt = probe_image(base, orig)
    p.write(base, img)
    p.write(ped, struct.pack("<Q", vt))
    time.sleep(a.seconds)
    raw = p.g.read(data, SLOTS * 32)
    p.write(ped, struct.pack("<Q", orig_vt))
    for i in range(SLOTS):
        fn, n, ret, tid = struct.unpack_from("<4Q", raw, i * 32)
        if n:
            print(f"slot {i:3d} {fn - p.g.base:#x} {n / a.seconds:8.1f}/s ret {ret - p.g.base:#x} tid {tid}")


if __name__ == "__main__":
    main()
