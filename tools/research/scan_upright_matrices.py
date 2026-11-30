"""Varredura somente leitura de matrizes 4x4 "em pé" na memória de um processo.

Procura, em regiões privadas de leitura/escrita, sequências de 16 floats
alinhadas a 16 bytes cujo bloco 3x3 é ortonormal com o terceiro eixo próximo
de (0, 0, 1) e cuja quarta linha tem w próximo de 1 e coordenadas finitas e
limitadas. É uma heurística: não assume layout de entidade nem offsets da
build. Os candidatos só ganham significado depois de correlacionados com
input (veja docs/reverse-engineering.md).

Uso:
  python -B tools/research/scan_upright_matrices.py --pid N --out candidatos.json
  python -B tools/research/scan_upright_matrices.py --pid N --compare candidatos.json --out depois.json

Não escreve na memória do alvo. Requer permissão para PROCESS_VM_READ.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import sys
import time

import numpy as np

PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
MEM_COMMIT = 0x1000
MEM_PRIVATE = 0x20000
PAGE_READWRITE = 0x04
GUARD = 0x100


class MBI(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wt.DWORD), ("PartitionId", wt.WORD),
        ("RegionSize", ctypes.c_size_t), ("State", wt.DWORD),
        ("Protect", wt.DWORD), ("Type", wt.DWORD),
    ]


k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]


def regions(h, max_region):
    addr = 0
    mbi = MBI()
    while k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        base = mbi.BaseAddress or 0
        size = mbi.RegionSize
        if (mbi.State == MEM_COMMIT and mbi.Type == MEM_PRIVATE and (mbi.Protect & 0xff) == PAGE_READWRITE
                and not (mbi.Protect & GUARD) and size <= max_region):
            yield base, size
        addr = base + size
        if addr >= 0x7FFFFFFFFFFF:
            break


def read(h, addr, size):
    buf = (ctypes.c_char * size)()
    got = ctypes.c_size_t()
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(got)):
        return None
    return bytes(buf[: got.value])


def find(raw: bytes, base: int, limit: float, tol: float):
    n = len(raw) // 64
    if n == 0:
        return []
    out = []
    for phase in (0, 16, 32, 48):
        m = np.frombuffer(raw, dtype=np.float32, count=((len(raw) - phase) // 64) * 16, offset=phase).reshape(-1, 16)
        up = m[:, 8:11]
        ok = (np.abs(up[:, 2] - 1) < tol) & (np.abs(up[:, 0]) < tol) & (np.abs(up[:, 1]) < tol)
        idx = np.nonzero(ok)[0]
        if idx.size == 0:
            continue
        s = m[idx]
        r, f, u, p = s[:, 0:3], s[:, 4:7], s[:, 8:11], s[:, 12:15]
        with np.errstate(all="ignore"):
            good = (
                np.all(np.isfinite(s), axis=1)
                & (np.abs(np.linalg.norm(r, axis=1) - 1) < tol)
                & (np.abs(np.linalg.norm(f, axis=1) - 1) < tol)
                & (np.abs(np.sum(r * f, axis=1)) < tol)
                & (np.abs(np.sum(r * u, axis=1)) < tol)
                & (np.abs(s[:, 15] - 1) < tol)
                & np.all(np.abs(p) < limit, axis=1)
                & (np.abs(p[:, 0]) + np.abs(p[:, 1]) > 1.0)  # descarta origem/identidade
            )
        for k in np.nonzero(good)[0]:
            row = s[k]
            out.append({
                "addr": hex(base + phase + int(idx[k]) * 64),
                "pos": [round(float(x), 3) for x in row[12:15]],
                "fwd": [round(float(x), 4) for x in row[4:7]],
            })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--compare", help="JSON anterior; relê só esses endereços")
    ap.add_argument("--limit", type=float, default=20000.0)
    ap.add_argument("--tol", type=float, default=0.02)
    ap.add_argument("--max-region-mb", type=int, default=512)
    a = ap.parse_args()

    h = k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, a.pid)
    if not h:
        sys.exit(f"OpenProcess falhou: {ctypes.get_last_error()}")
    t0 = time.time()
    if a.compare:
        prev = json.load(open(a.compare, encoding="utf-8"))
        res = []
        for c in prev["candidates"]:
            raw = read(h, int(c["addr"], 16), 64)
            if raw is None or len(raw) < 64:
                continue
            m = np.frombuffer(raw, dtype=np.float32)
            res.append({"addr": c["addr"], "pos": [round(float(x), 3) for x in m[12:15]],
                        "fwd": [round(float(x), 4) for x in m[4:7]], "prev_pos": c["pos"], "prev_fwd": c["fwd"]})
        doc = {"pid": a.pid, "mode": "compare", "t": time.time(), "candidates": res}
    else:
        res, scanned = [], 0
        for base, size in regions(h, a.max_region_mb << 20):
            for off in range(0, size, 64 << 20):
                chunk = min(64 << 20, size - off)
                raw = read(h, base + off, chunk)
                if raw:
                    scanned += len(raw)
                    res.extend(find(raw, base + off, a.limit, a.tol))
        doc = {"pid": a.pid, "mode": "scan", "t": time.time(), "scanned_bytes": scanned, "candidates": res}
    doc["seconds"] = round(time.time() - t0, 1)
    json.dump(doc, open(a.out, "w", encoding="utf-8"))
    print(f"{doc['mode']}: {len(res)} candidatos em {doc['seconds']} s"
          + (f", {doc.get('scanned_bytes', 0) / 2**30:.1f} GiB lidos" if doc["mode"] == "scan" else ""))


if __name__ == "__main__":
    main()
