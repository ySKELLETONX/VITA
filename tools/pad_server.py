"""Sessão de gamepad HLE de vida longa (nunca desanexa durante o jogo).

Desanexar o hook de `gamepad_state` enquanto outra thread o executa derrubou o
título duas vezes (frida-agent.dll+0x133f56 chamando 0x0). Este processo
anexa uma vez e lê comandos, uma linha por vez, de --commands (arquivo que
cresce): `press <botões> <ms> [rx ry lx ly lt rt]`. Ao terminar o jogo, sai.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import os
import sys
import time

import frida

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prologue_autopilot import IMAGE, JS  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--commands", required=True)
    a = ap.parse_args()
    open(a.commands, "a").close()
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    kernel32.OpenProcess.restype = wt.HANDLE
    kernel32.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
    kernel32.WaitForSingleObject.restype = wt.DWORD
    kernel32.CloseHandle.argtypes = [wt.HANDLE]
    kernel32.CloseHandle.restype = wt.BOOL
    handle = kernel32.OpenProcess(0x00100000, False, a.pid)
    if not handle:
        raise OSError(ctypes.get_last_error(), f"não foi possível abrir o processo {a.pid}")
    try:
        s = frida.attach(a.pid)
        sc = s.create_script(JS.replace("%IMAGE%", IMAGE)); sc.load(); api = sc.exports_sync
        print("pad pronto", flush=True)
        pos = os.path.getsize(a.commands)
        while True:
            result = kernel32.WaitForSingleObject(handle, 200)
            if result == 0:
                break
            if result != 0x102:
                raise OSError(ctypes.get_last_error(), "WaitForSingleObject falhou")
            size = os.path.getsize(a.commands)
            if size > pos:
                with open(a.commands) as f:
                    f.seek(pos); lines = f.read().splitlines(); pos = f.tell()
                for line in lines:
                    p = line.split()
                    if len(p) >= 3 and p[0] == "press":
                        v = [float(x) for x in p[3:9]] + [0.0] * (6 - len(p[3:9]))
                        api.set(int(p[1], 0), v[4], v[5], v[2], v[3], v[0], v[1]); time.sleep(int(p[2]) / 1000); api.release()
                        time.sleep(0.4); print("ok", line, flush=True)
    finally:
        kernel32.CloseHandle(handle)


if __name__ == "__main__":
    main()
