"""Read-only snapshots around the local ped for a controlled wanted-level comparison.

Usage: python tools/research/probe_wanted_memory.py snap --pid 123 --out before.json
       python tools/research/probe_wanted_memory.py diff before.json after.json

This does not identify a field on its own. A candidate needs independent HUD
observation and repeatable transitions before any write is considered.
"""
import argparse
import json
import struct
import time

__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from read_player import Game


def snapshot(pid):
    g = Game(pid)
    ped = g.ped()
    main = g.read(ped, 0x2000)
    regions = {"ped": {"address": ped, "bytes": main.hex()}}
    seen = {ped}
    for off in range(0, len(main) - 7, 8):
        ptr = struct.unpack_from("<Q", main, off)[0]
        if not 0x100000000 <= ptr < 0x800000000000 or ptr in seen:
            continue
        if g.base <= ptr < g.base + 0xC000000:
            continue
        seen.add(ptr)
        try:
            raw = g.read(ptr, 0x1000)
        except OSError:
            continue
        regions[f"ped+{off:x}"] = {"address": ptr, "bytes": raw.hex()}
    return {"pid": pid, "time": time.time(), "image_base": g.base,
            "ped": ped, "regions": regions}


def diff(a, b):
    count = 0
    for name in sorted(a["regions"].keys() & b["regions"].keys()):
        old, new = a["regions"][name], b["regions"][name]
        if old["address"] != new["address"]:
            continue
        x, y = bytes.fromhex(old["bytes"]), bytes.fromhex(new["bytes"])
        for off in range(0, min(len(x), len(y)) - 3, 4):
            before, after = struct.unpack_from("<I", x, off)[0], struct.unpack_from("<I", y, off)[0]
            if before != after and before <= 5 and after <= 5:
                print(f"{name}+{off:#x} ({old['address']+off:#x}): {before} -> {after}")
                count += 1
    print(f"candidates={count}; matching_regions={len(a['regions'].keys() & b['regions'].keys())}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("snap")
    s.add_argument("--pid", type=int, required=True)
    s.add_argument("--out", required=True)
    d = sub.add_parser("diff")
    d.add_argument("before")
    d.add_argument("after")
    args = ap.parse_args()
    if args.command == "snap":
        data = snapshot(args.pid)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(data, f)
        print(f"pid={args.pid} ped={data['ped']:#x} regions={len(data['regions'])} out={args.out}")
    else:
        with open(args.before, encoding="utf-8") as f:
            a = json.load(f)
        with open(args.after, encoding="utf-8") as f:
            b = json.load(f)
        if a["pid"] != b["pid"] or a["ped"] != b["ped"]:
            raise SystemExit("different process or local ped")
        diff(a, b)
