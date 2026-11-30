"""Static, heuristic shortlist of PLAYER native handlers with 0..5 checks.

The shortlist is not a name or ABI identification. No target code is run.
"""
import json
import re
import sys

import capstone
import pefile
__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from build_native_reference import Image


image = pefile.PE(sys.argv[1], fast_load=True)
verified = Image(sys.argv[1])
source = open("docs/developers/natives-data.js", encoding="utf-8").read()
table = json.loads(source.split(" = ", 1)[1].rstrip().rstrip(";"))
group = next(g for g in table["groups"] if not g.get("other")
             and int(g["first"], 16) <= 0x4504480 <= int(g["last"], 16))
rows = group["rows"]
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
for index, (hash_, rva_hex, args, ret) in enumerate(rows):
    if args not in ("i", "ii", "iib", "iii") or ret not in ("i", "n"):
        continue
    rva = int(rva_hex, 16)
    end = int(rows[index + 1][1], 16) if index + 1 < len(rows) else rva + 0x100
    wrapper = list(cs.disasm(image.get_data(rva, min(end-rva, 0x300)), rva))
    callees = [int(ins.op_str, 16) for ins in wrapper
               if ins.mnemonic == "call" and ins.op_str.startswith("0x")
               and int(ins.op_str, 16) not in (0x4B40, 0x4D9DAB0)]
    if not callees:
        continue
    target = callees[-1]
    if target not in verified.ends:
        continue
    body = verified.code(target)
    checks = [f"{addr:#x}: {mnemonic} {operand}"
              for addr, mnemonic, operand in body if mnemonic in ("cmp", "mov", "test")
              and re.search(r", (?:5|6)$", operand)]
    if checks:
        print(f"idx={index} handler={rva:#x} target={target:#x} "
              f"args={args} ret={ret} checks={checks[:3]}")
