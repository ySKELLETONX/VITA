"""Inspeciona apenas a cadeia conhecida de despacho de natives nesta build.

Leitura estática: não executa o jogo nem resolve hash -> handler.
"""
from __future__ import annotations

import argparse
import hashlib

import capstone
import pefile


EXPECTED_SHA256 = "e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993"
IMAGE_BASE = 0x140000000
WINDOWS = ((0x1C18379, 0x1C183AA), (0x3DE7411, 0x3DE7511))


def inspect(path: str) -> None:
    with open(path, "rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError(f"build diferente: SHA-256 {digest}")
    pe = pefile.PE(path, fast_load=True)
    if pe.OPTIONAL_HEADER.ImageBase != IMAGE_BASE:
        raise ValueError("image base diferente")
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    for begin, end in WINDOWS:
        code = pe.get_data(begin, end - begin)
        if len(code) != end - begin:
            raise ValueError(f"janela incompleta em RVA {begin:#x}")
        print(f"RVA {begin:#x}..{end:#x}; bytes={code.hex()}")
        for instruction in decoder.disasm(code, IMAGE_BASE + begin):
            print(f"  {instruction.address - IMAGE_BASE:08x}  {instruction.mnemonic:9} {instruction.op_str}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", help="caminho do game_scarlett_master.exe da build documentada")
    inspect(parser.parse_args().binary)
