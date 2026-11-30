"""Read-only filter of prior 32-bit candidates after a HUD transition."""
import argparse
import numpy as np

__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from read_player import Game

ap = argparse.ArgumentParser()
ap.add_argument("--pid", type=int, required=True)
ap.add_argument("--input", required=True)
ap.add_argument("--value", type=int, required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
g = Game(a.pid)
addresses = np.memmap(a.input, dtype="<u8")
kept = total = 0
with open(a.out, "wb") as out:
    start = 0
    while start < len(addresses):
        chunk = int(addresses[start]) & ~0x3FFFFF
        end = int(np.searchsorted(addresses, chunk + 0x400000, side="left"))
        subset = addresses[start:end]
        first = int(subset[0]) & ~0xFFF
        last = (int(subset[-1]) + 4 + 0xFFF) & ~0xFFF
        try:
            data = g.read(first, last - first)
            vals = np.frombuffer(data, dtype="<u4")[(subset - first) // 4]
            hit = subset[vals == a.value]
            out.write(hit.tobytes())
            kept += len(hit)
            total += len(subset)
        except OSError:
            page_start = 0
            while page_start < len(subset):
                page = int(subset[page_start]) & ~0xFFF
                page_end = int(np.searchsorted(subset, page + 0x1000, side="left"))
                try:
                    data = g.read(page, 0x1000)
                    selection = subset[page_start:page_end]
                    vals = np.frombuffer(data, dtype="<u4")[(selection - page) // 4]
                    hit = selection[vals == a.value]
                    out.write(hit.tobytes())
                    kept += len(hit)
                    total += len(selection)
                except OSError:
                    pass
                page_start = page_end
        start = end
print(f"checked={total} kept={kept} out={a.out}")
