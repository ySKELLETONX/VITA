"""Integração opcional da ponte sintética com o servidor C++ real.

Usa out-local/stage/vita-server.exe (scripts/Build-VitaServer.ps1) ou VITA_SERVER, só com
armazenamento em memória, porta efêmera e token sintético.
"""
import json
import os
import socket
import subprocess
import threading
import time
import unittest
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_bridge import Game, Writer, bridge, until

TOKEN = "synthetic-token-for-native-bridge-tests"
os.environ["VITA_IDENTITY"] = "0"  # nenhum teste cria segredo no perfil do usuario
SERVER = Path(os.environ.get("VITA_SERVER") or Path(__file__).resolve().parents[2] / "out-local/stage/vita-server.exe")


@unittest.skipUnless(SERVER.is_file(), "servidor C++ não compilado")
class NativeServerTests(unittest.TestCase):
    def test_two_bridges_against_native_v5_server(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        server = subprocess.Popen([str(SERVER)], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL, env={
            **os.environ, "VITA_CONFIG": "none", "VITA_STOP_ON_STDIN": "1", "VITA_STORAGE": "memory",
            "VITA_BIND": f"127.0.0.1:{port}", "VITA_JOIN_TOKEN": TOKEN, "VITA_AIRPORT_ENGINE": "96,64,4,90"})
        runners = []
        try:
            url = f"ws://127.0.0.1:{port}/v1/ws"

            def healthy():
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/status", timeout=0.5) as response:
                        status = json.load(response)
                    return 5 in status.get("protocols", [])
                except (OSError, ValueError):
                    return False

            until(healthy, timeout=8)
            games = {}

            def game_for(pid):
                return games.setdefault(pid, Game(pid))

            with patch.object(bridge, "Game", side_effect=game_for), \
                    patch.object(bridge, "Writer", Writer), \
                    patch.object(bridge, "TELEPORT_SETTLE_INTERVAL", 0.001), \
                    patch.object(bridge, "TELEPORT_SAMPLE_INTERVAL", 0.01), \
                    patch.dict(os.environ, {"VITA_JOIN_TOKEN": TOKEN}):
                for pid, name, duration, respawn_after in [(101, "Alice", 2.0, 0.4),
                                                           (102, "Bob", 1.2, 0)]:
                    args = SimpleNamespace(pid=pid, name=name, room="ponte_teste", url=url,
                                           duration=duration, respawn_after=respawn_after,
                                           allow_no_airport=False)
                    instance = bridge.Bridge(args)
                    worker = threading.Thread(target=instance.run, daemon=True)
                    worker.start()
                    runners.append((instance, worker))
                a, b = (item[0] for item in runners)
                until(lambda: a.local_id and b.local_id and a.local_id in b.remote
                      and b.remote[a.local_id]["pose"] is not None, timeout=5)
                self.assertGreaterEqual(a.g.local_reads, 7)
                self.assertGreaterEqual(b.g.local_reads, 7)
                until(lambda: a.local_epoch == 2, timeout=5)
                until(lambda: b.local_id not in a.remote, timeout=5)
                self.assertGreaterEqual(a.g.local_reads, 14)
                for _, worker in runners:
                    worker.join(4)
                    self.assertFalse(worker.is_alive())
        finally:
            for instance, worker in runners:
                instance.stop.set()
                worker.join(4)
            server.stdin.close()
            try:
                server.wait(10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


if __name__ == "__main__":
    unittest.main()
