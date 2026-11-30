"""Read-only, build-gated PE string inventory; never starts or attaches to the game."""

import argparse
import hashlib
import json
from pathlib import Path

import pefile


EXPECTED_SHA256 = "e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993"
TERMS = (
    "airport", "runway", "airfield", "terminal", "hangar", "airstrip",
    "coordinate", "worldposition", "transform", "CEntity", "CVehicle",
    "CPed", "PedFactory", "EntityPool", "CreatePed", "SpawnPed",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    data = args.exe.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        parser.error(f"Unexpected build SHA-256: {digest}")
    pe = pefile.PE(data=data, fast_load=True)
    rows = []
    for section in pe.sections:
        name = section.Name.rstrip(b"\0").decode("ascii", "replace")
        start = section.PointerToRawData
        end = min(len(data), start + section.SizeOfRawData)
        blob = data[start:end]
        for term in TERMS:
            for encoding in ("ascii", "utf-16le"):
                needle = term.encode(encoding)
                haystack = blob.lower() if encoding == "ascii" else blob
                key = needle.lower() if encoding == "ascii" else needle
                at = 0
                while (at := haystack.find(key, at)) != -1:
                    left = at
                    right = at + len(needle)
                    if encoding == "ascii":
                        while left and 32 <= blob[left - 1] <= 126 and at - left < 72:
                            left -= 1
                        while right < len(blob) and 32 <= blob[right] <= 126 and right - at < 120:
                            right += 1
                        context = blob[left:right].decode("ascii", "replace")
                    else:
                        context = blob[at:at + min(80, len(blob) - at)].decode("utf-16le", "replace").split("\0")[0]
                    rows.append({"term": term, "encoding": encoding, "section": name,
                                 "file_offset": hex(start + at),
                                 "rva": hex(section.VirtualAddress + at),
                                 "context": context})
                    at += len(needle)
    print(json.dumps({"exe_sha256": digest, "scope": "PE raw section bytes only",
                      "terms": TERMS, "hits": rows}, indent=2))


if __name__ == "__main__":
    main()
