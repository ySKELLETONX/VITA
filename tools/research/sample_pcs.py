"""Amostrador externo de PC (sem injeção) para localizar código quente do título.

Para cada amostra: Toolhelp32 enumera as threads do processo; cada thread é
suspensa por microssegundos (SuspendThread), o RIP é lido (GetThreadContext,
CONTEXT_CONTROL) e a thread é retomada. Conta amostras por função (limites da
.pdata do executável original). Não escreve memória, não instala hooks.

Uso: python -B tools/research/sample_pcs.py --pid N --samples 200 [--top 30]
"""
from __future__ import annotations

import argparse
import bisect
import collections
import ctypes
import ctypes.wintypes as wt
import os
import struct
import sys
import time

import pefile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from read_player import Game  # noqa: E402

EXE = os.environ.get("VITA_GAME_EXE") or sys.exit("defina VITA_GAME_EXE com o caminho do executável do jogo")
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
TH32CS_SNAPTHREAD = 0x4
THREAD_ACCESS = 0x0002 | 0x0008 | 0x0040  # SUSPEND_RESUME | GET_CONTEXT | QUERY_INFORMATION
CONTEXT_AMD64_CONTROL = 0x100001


class THREADENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ThreadID", wt.DWORD),
                ("th32OwnerProcessID", wt.DWORD), ("tpBasePri", wt.LONG), ("tpDeltaPri", wt.LONG), ("dwFlags", wt.DWORD)]


class CONTEXT(ctypes.Structure):  # x64 CONTEXT, alinhado a 16
    _fields_ = [("raw", ctypes.c_byte * 1232)]


k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
k32.OpenThread.restype = wt.HANDLE


def threads(pid):
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
    te = THREADENTRY32(); te.dwSize = ctypes.sizeof(te); out = []
    ok = k32.Thread32First(snap, ctypes.byref(te))
    while ok:
        if te.th32OwnerProcessID == pid:
            out.append(te.th32ThreadID)
        ok = k32.Thread32Next(snap, ctypes.byref(te))
    k32.CloseHandle(snap)
    return out


def rip_of(tid, buf):
    h = k32.OpenThread(THREAD_ACCESS, False, tid)
    if not h:
        return None
    try:
        if k32.SuspendThread(h) == 0xFFFFFFFF:
            return None
        try:
            ctypes.memset(buf, 0, 1232)
            struct.pack_into("<I", buf, 0x30, CONTEXT_AMD64_CONTROL)  # ContextFlags
            if not k32.GetThreadContext(h, buf):
                return None
            return struct.unpack_from("<Q", buf, 0xF8)[0]  # Rip
        finally:
            k32.ResumeThread(h)
    finally:
        k32.CloseHandle(h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--samples", type=int, default=200)
    ap.add_argument("--interval", type=float, default=0.02)
    ap.add_argument("--top", type=int, default=30)
    a = ap.parse_args()
    g = Game(a.pid)
    pe = pefile.PE(EXE, fast_load=True)
    pd = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".pdata"][0]
    raw = pe.get_data(pd.VirtualAddress, pd.Misc_VirtualSize)
    funcs = sorted(set(struct.unpack_from("<II", raw, i) for i in range(0, len(raw) - 11, 12)))
    starts = [f[0] for f in funcs]
    buf = (ctypes.c_byte * (1232 + 16))()
    aligned = ctypes.addressof(buf) + (-ctypes.addressof(buf) % 16)
    ctx = (ctypes.c_byte * 1232).from_address(aligned)
    hits = collections.Counter(); per_thread = collections.defaultdict(collections.Counter); total = 0
    for _ in range(a.samples):
        for tid in threads(a.pid):
            rip = rip_of(tid, ctx)
            if rip is None or not (g.base <= rip < g.base + 0xC000000):
                continue
            rva = rip - g.base
            i = bisect.bisect_right(starts, rva) - 1
            key = funcs[i][0] if i >= 0 and funcs[i][0] <= rva < funcs[i][1] else rva & ~0xFFF
            hits[key] += 1; per_thread[key][tid] += 1; total += 1
        time.sleep(a.interval)
    print(f"amostras no título: {total}")
    for f, n in hits.most_common(a.top):
        size = next((e - s for s, e in funcs if s == f), 0)
        print(f"{f:#x} size {size:6d}  {n:5d}  threads {dict(per_thread[f].most_common(3))}")


if __name__ == "__main__":
    main()
