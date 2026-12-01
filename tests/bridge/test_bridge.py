"""Teste sintético da ponte: não acessa nem inicia o jogo."""
import json
import os
import sqlite3
import struct
import sys
import threading
import time
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from websockets.sync.server import serve
from websockets.exceptions import ConnectionClosed

TOOLS = Path(__file__).resolve().parents[2] / "tools"
sys.path.insert(0, str(TOOLS))
os.environ["VITA_IDENTITY"] = "0"  # nenhum teste cria segredo no perfil do usuário
fake_reader = types.ModuleType("read_player")
fake_reader.PED_POS = 0x70
fake_reader.Game = object
fake_reader.k32 = SimpleNamespace(WriteProcessMemory=SimpleNamespace(argtypes=None))
sys.modules["read_player"] = fake_reader
import vita_bridge as bridge


class Game:
    next_pid = 1

    def __init__(self, pid):
        self.pid = pid
        self.local = 0x1000
        self.remote = 0x2000
        self.mem = {}
        self.position = (0.0, 0.0, 0.0)
        self.revert = False
        self.revert_z = False
        self.local_reads = 0
        self.pool = [self.local, self.remote]
        self.mem[self.local + bridge.ROW_FWD] = struct.pack("<2f", 0, 1)
        self.mem[self.remote + bridge.ROW_FWD] = struct.pack("<2f", 0, 1)

    def read(self, addr, size):
        return self.mem.get(addr, bytes(size))[:size].ljust(size, b"\0")

    def ped_pos(self, ped=None):
        p = self.local if ped is None else ped
        if p not in self.pool:
            return None, None
        if p == self.local:
            self.local_reads += 1
            if self.revert and self.local_reads >= 3:
                self.position = (0, 0, 0)
            if self.revert_z and self.local_reads >= 3:
                self.position = (self.position[0], self.position[1], 100)
            return p, self.position
        raw = self.read(p + 0x70, 16)
        x, y, z, sx, sy = struct.unpack("<3f2h", raw)
        return p, (x + sx * 32, y + sy * 32, z)

    def peds(self):
        return list(self.pool)


class Writer:
    def __init__(self, game):
        self.g = game
        self.placements = []

    def place(self, ped, x, y, z, heading=None):
        self.placements.append((ped, x, y, z, heading))
        sx, sy = round(x / 32), round(y / 32)
        self.g.mem[ped + 0x70] = struct.pack("<3f2h", x - sx * 32, y - sy * 32, z, sx, sy)
        if ped == self.g.local:
            self.g.position = (x, y, z)


AIRPORT = {"position": {"x": 96, "y": 64, "z": 4}, "heading": 90}


class Server:
    def __init__(self):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.execute("create table sessions (id text, kind text, body text)")
        self.lock = threading.RLock()
        self.peers = {}
        self.seq = {}
        self.pose = {}
        self.epoch = {}
        self.ready = set()
        self.counter = 0
        self.listener = serve(self.handle, "127.0.0.1", 0)
        self.port = self.listener.socket.getsockname()[1]
        self.thread = threading.Thread(target=self.listener.serve_forever, daemon=True)
        self.thread.start()

    def record(self, ident, message):
        with self.lock:
            self.db.execute("insert into sessions values (?,?,?)", (ident, message["type"], json.dumps(message)))
            self.db.commit()

    def count(self, kind, ident=None):
        with self.lock:
            if ident:
                return self.db.execute("select count(*) from sessions where kind=? and id=?", (kind, ident)).fetchone()[0]
            return self.db.execute("select count(*) from sessions where kind=?", (kind,)).fetchone()[0]

    def snapshot(self):
        players = [{"id": i, "name": n, "spawn_epoch": self.epoch[i],
                    "engine": {"pose_seq": self.seq[i], "pose": self.pose[i]} if i in self.pose else None}
                   for i, (_, n) in self.peers.items() if i in self.ready]
        message = json.dumps({"type": "snapshot", "players": players})
        for i, (ws, _) in list(self.peers.items()):
            if i in self.ready:
                try:
                    ws.send(message)
                except Exception:
                    pass

    def handle(self, ws):
        ident = None
        try:
            join = json.loads(ws.recv())
            with self.lock:
                self.counter += 1
                ident = str(self.counter)
                self.peers[ident] = (ws, join["name"])
                self.epoch[ident] = 1
                ws.send(json.dumps({"type": "welcome", "version": join["version"], "player_id": ident,
                                    "room": join["room"], "engine_respawn_point": {"pose": AIRPORT}}))
            try:
                for raw in ws:
                    msg = json.loads(raw)
                    self.record(ident, msg)
                    with self.lock:
                        if msg["type"] == "ready":
                            self.ready.add(ident)
                        elif msg["type"] == "pose":
                            self.seq[ident] = msg["seq"]
                            self.pose[ident] = {"position": msg["position"], "heading": msg["heading"]}
                        elif msg["type"] == "respawn":
                            self.epoch[ident] += 1
                        self.snapshot()
            except ConnectionClosed:
                pass
        finally:
            with self.lock:
                if ident:
                    self.peers.pop(ident, None)
                    self.ready.discard(ident)
                    self.snapshot()
                    for peer, _ in self.peers.values():
                        try:
                            peer.send(json.dumps({"type": "player_left", "id": ident}))
                        except Exception:
                            pass

    def close(self):
        with self.lock:
            sockets = [ws for ws, _ in self.peers.values()]
        for ws in sockets:
            ws.close()
        self.listener.shutdown()
        self.db.close()


def until(predicate, timeout=3):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("condição não observada no prazo")


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.server = Server()
        self.games = {}

        def make_game(pid):
            game = self.games.setdefault(pid, Game(pid))
            return game

        self.patches = [patch.object(bridge, "Game", side_effect=make_game),
                        patch.object(bridge, "Writer", Writer),
                        patch.object(bridge, "TELEPORT_SETTLE_INTERVAL", 0.001),
                        patch.object(bridge, "TELEPORT_SAMPLE_INTERVAL", 0.01),
                        patch.dict(os.environ, {"VITA_JOIN_TOKEN": "synthetic-token-for-bridge-tests"})]
        for p in self.patches:
            p.start()
        self.runners = []

    def tearDown(self):
        for b, t in self.runners:
            b.stop.set()
            t.join(3)
        self.server.close()
        for p in reversed(self.patches):
            p.stop()

    def start(self, pid, name, respawn_after=0):
        args = SimpleNamespace(pid=pid, name=name, room="teste", url=f"ws://127.0.0.1:{self.server.port}",
                               duration=0, respawn_after=respawn_after, allow_no_airport=False)
        b = bridge.Bridge(args)
        t = threading.Thread(target=b.run, daemon=True)
        t.start()
        self.runners.append((b, t))
        return b

    def test_two_clients_pose_entry_exit_peer_without_pose_and_puppet_disappears(self):
        a = self.start(1, "Alice")
        b = self.start(2, "Bob")
        until(lambda: self.server.count("ready") == 2)
        self.assertGreaterEqual(a.g.local_reads, 7)
        self.assertGreaterEqual(b.g.local_reads, 7)
        until(lambda: self.server.count("pose") >= 4)
        until(lambda: b.remote.get(a.local_id, {}).get("pose") is not None)
        until(lambda: a.local_id in b.puppets)
        self.assertIn(b.local_id, a.remote)
        self.assertEqual(len(a.w.placements) >= 6, True)
        ped = b.puppets[a.local_id]
        b.g.pool.remove(ped)
        until(lambda: a.local_id not in b.puppets)
        b.stop.set()
        with self.server.lock:
            socket = self.server.peers[b.local_id][0]
        socket.close()
        until(lambda: b.local_id not in a.remote)
        a.handle({"type": "snapshot", "players": [{"id": "sem-pose", "name": "Sem", "spawn_epoch": 1, "engine": None}]})
        self.assertIsNone(a.remote["sem-pose"]["pose"])

    def test_ready_requires_six_samples_and_rejects_reverted_position(self):
        g = Game(9)
        b = bridge.Bridge(SimpleNamespace(pid=9))
        b.g = g
        b.w = Writer(g)
        with patch.object(bridge, "local_pose", wraps=bridge.local_pose) as observed:
            self.assertTrue(b.teleport_local((96, 64, 4, 90)))
            self.assertGreaterEqual(observed.call_count, 7)
        g.revert = True
        g.local_reads = 0
        self.assertFalse(b.teleport_local((96, 64, 4, 90)))
        g.revert = False
        g.revert_z = True
        g.local_reads = 0
        self.assertFalse(b.teleport_local((96, 64, 4, 90)))

    def test_respawn_and_connection_drop_reconnect_with_fresh_ready(self):
        a = self.start(3, "Carol", respawn_after=0.15)
        until(lambda: self.server.count("respawn") >= 1)
        until(lambda: a.teleport_epoch == 2)
        until(lambda: a.teleport_result is None and self.server.count("pose") >= 3)
        with self.server.lock:
            socket = self.server.peers[a.local_id][0]
        socket.close()
        until(lambda: self.server.count("ready") >= 2, timeout=5)
        self.assertGreaterEqual(a.g.local_reads, 14)

    def test_reverted_position_never_sends_ready(self):
        self.games[4] = Game(4)
        self.games[4].revert = True
        a = self.start(4, "Revertida")
        until(lambda: a.g.local_reads >= 7)
        time.sleep(0.05)
        self.assertEqual(self.server.count("ready"), 0)

    def test_failed_respawn_is_not_ignored_and_network_keeps_sending(self):
        a = self.start(5, "Falha")
        until(lambda: self.server.count("ready") == 1)
        a.g.revert = True
        a.g.local_reads = 0
        first = self.server.count("pose")
        a.handle({"type": "snapshot", "players": [{"id": a.local_id, "spawn_epoch": 2}]})
        until(lambda: a.teleport_epoch == 2)
        until(lambda: self.server.counter >= 2, timeout=5)
        self.assertGreater(self.server.count("pose"), first)
        self.assertEqual(self.server.count("ready"), 1)

    def test_rapid_respawns_do_not_overlap_teleport_writes(self):
        b = bridge.Bridge(SimpleNamespace(pid=6))
        b.local_id = "local"
        b.airport = (96, 64, 4, 90)
        entered = threading.Event()
        release = threading.Event()
        active = 0
        maximum = 0
        calls = 0

        def slow_teleport(_):
            nonlocal active, maximum, calls
            active += 1
            calls += 1
            maximum = max(maximum, active)
            entered.set()
            if calls == 1:
                release.wait(2)
            active -= 1
            return True

        b.teleport_local = slow_teleport
        b.handle({"type": "snapshot", "players": [{"id": "local", "spawn_epoch": 2}]})
        self.assertTrue(entered.wait(1))
        b.handle({"type": "snapshot", "players": [{"id": "local", "spawn_epoch": 3}]})
        release.set()
        until(lambda: b.teleport_result is True)
        self.assertEqual(calls, 2)
        self.assertEqual(maximum, 1)


if __name__ == "__main__":
    unittest.main()
