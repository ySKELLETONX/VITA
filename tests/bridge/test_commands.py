"""Ligação ponte <-> executor v7, com WebSocket e motor falsos."""
import json
import threading
import time
import unittest
from types import SimpleNamespace

from test_bridge import bridge
from test_engine_api import FakeEngine


class FakeWs:
    def __init__(self):
        self.sent, self.closed = [], False

    def send(self, text):
        if self.closed:
            raise OSError("fechado")
        self.sent.append(json.loads(text))


def make(version=7, engine=True, **flags):
    b = bridge.Bridge.__new__(bridge.Bridge)
    b.a = SimpleNamespace(**flags)
    b.engine = FakeEngine() if engine else None
    b.g = b.vehicles = b.commands = None
    b.version, b.move_lock = version, threading.Lock()
    return b


class CommandTests(unittest.TestCase):
    def test_only_engine_v7_announces(self):
        for b in (make(version=5), make(engine=False)):
            ws = FakeWs()
            b.start_commands(ws)
            b.handle({"type": "game_command", "id": 1, "op": "player.teleport", "args": {}})
            self.assertEqual((ws.sent, b.commands), ([], None))

    def test_flags_gate_operations(self):
        for flags, present in (({}, set()), ({"allow_unverified": True}, set()),
                               ({"allow_natives": True}, {"native.call"})):
            b, ws = make(**flags), FakeWs()
            b.start_commands(ws)
            b.stop_commands()
            self.assertEqual(set(ws.sent[0]["ops"]) & {"native.call"}, present)

    def test_command_result_and_closed_socket(self):
        b, ws, moved = make(), FakeWs(), []
        b.teleport_local = lambda p: moved.append(p) or True
        b.start_commands(ws)
        cmd = {"type": "game_command", "tick": 1, "id": 7, "op": "player.teleport",
               "args": {"x": 1, "y": 2, "z": 3, "heading": 4}}
        b.handle(cmd)
        end = time.time() + 3
        while len(ws.sent) < 2 and time.time() < end:
            time.sleep(0.01)
        self.assertEqual(ws.sent[1], {"type": "game_result", "id": 7, "ok": True, "error": "", "value": None})
        ws.closed = True
        b.handle(cmd)
        while len(moved) < 2 and time.time() < end:
            time.sleep(0.01)
        self.assertTrue(b.commands.thread.is_alive())
        b.stop_commands()
        b.handle(cmd)
        self.assertEqual((len(moved), moved[0]), (2, (1, 2, 3, 4)))


if __name__ == "__main__":
    unittest.main()
