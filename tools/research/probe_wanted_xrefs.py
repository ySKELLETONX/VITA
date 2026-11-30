"""Heuristic RIP-relative references to candidate globals in the identified PE."""
import argparse
import hashlib

import numpy as np
import pefile


ap = argparse.ArgumentParser()
ap.add_argument("--exe", required=True)
ap.add_argument("--candidates", required=True)
ap.add_argument("--base", type=lambda x: int(x, 0), required=True)
a = ap.parse_args()
expected = "e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993"
with open(a.exe, "rb") as f:
    if hashlib.file_digest(f, "sha256").hexdigest() != expected:
        raise SystemExit("different build")
pe = pefile.PE(a.exe, fast_load=True)
section = next(s for s in pe.sections if s.Name.startswith(b".text"))
data = section.get_data()
targets = np.fromfile(a.candidates, dtype="<u8") - a.base
positions = {}
for align in range(4):
    n = (len(data) - align) // 4
    disp = np.frombuffer(data[align:align+n*4], dtype="<i4")
    base = section.VirtualAddress + align + np.arange(n, dtype="<i8") * 4 + 4
    refs = base + disp
    hits = np.flatnonzero(np.isin(refs, targets))
    for i in hits:
        positions.setdefault(int(refs[i]), []).append(int(base[i] - 4))
for target in targets:
    hits = sorted(positions.get(int(target), []))
    if hits:
        print(f"candidate={int(target):#x} refs={len(hits)} sites={[hex(x) for x in hits[:12]]}")
