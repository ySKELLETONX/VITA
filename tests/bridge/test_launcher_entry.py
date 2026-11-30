"""Entrada pelo launcher: espera do mundo, servidor aberto e recusas. Sem jogo."""
import json
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import test_bridge  # noqa: F401  instala o leitor sintético e o caminho de tools
from websockets.sync.server import serve

import vita_bridge as bridge


class Kernel:
    """Processo sintético: OpenProcess/GetExitCodeProcess."""

    def __init__(self, alive=True):
        self.alive = alive

    def OpenProcess(self, *_):
        return 1

    def GetExitCodeProcess(self, _handle, out):
        out._obj.value = 259 if self.alive else 0
        return 1


class WaitWorld(unittest.TestCase):
    def wait(self, kernel, game, poses, image_wait=0.0):
        self.kinds = []
        seen = iter(poses)
        with patch.object(bridge, "k32", kernel), patch.object(bridge, "Game", game), \
                patch.object(bridge, "IMAGE_WAIT", image_wait), \
                patch.object(bridge, "local_pose", lambda g: next(seen)), \
                patch.object(bridge, "log", lambda **kw: self.kinds.append(kw["kind"])), \
                patch.object(threading.Event, "wait", lambda *_: False):
            return bridge.wait_world(1, threading.Event())

    def test_connects_only_after_the_player_walks(self):
        at = lambda x: (1, (x, 0.0, 0.0), 0.0)
        self.assertEqual(self.wait(Kernel(), lambda pid: object(), [None, at(0), at(0.2), at(1.0), at(2.0)]), 0)
        self.assertEqual(self.kinds, ["waiting_image", "waiting_world", "waiting_move", "world_ready"])

    def test_a_ped_that_disappears_starts_the_wait_again(self):
        at = lambda x: (1, (x, 0.0, 0.0), 0.0)
        self.assertEqual(self.wait(Kernel(), lambda pid: object(), [at(0), None, at(50), at(50.5), at(52)]), 0)
        self.assertEqual(self.kinds.count("waiting_move"), 2)

    def test_a_closed_game_and_an_unknown_runtime_have_their_own_codes(self):
        self.assertEqual(self.wait(Kernel(alive=False), lambda pid: object(), []), bridge.EXIT_GAME)

        def unknown(pid):
            raise LookupError("imagem")
        self.assertEqual(self.wait(Kernel(), unknown, []), bridge.EXIT_RUNTIME)
        self.assertEqual(self.kinds[-1], "runtime_unsupported")


class Join(unittest.TestCase):
    def join(self, answer, open_server=True):
        joins = []

        def handler(ws):
            joins.append(json.loads(ws.recv()))
            ws.send(json.dumps(answer))

        with serve(handler, "127.0.0.1", 0) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            port = server.socket.getsockname()[1]
            args = SimpleNamespace(pid=1, url=f"ws://127.0.0.1:{port}/v1/ws", room="amigos", name="Ana", duration=0,
                                   respawn_after=0, allow_no_airport=True, engine_teleport=False, open=open_server)
            logs = []
            with patch.object(bridge, "Game", test_bridge.Game), patch.object(bridge, "Writer", test_bridge.Writer), \
                    patch.object(bridge, "log", lambda **kw: logs.append(kw)), \
                    patch.dict("os.environ", {"VITA_JOIN_TOKEN": "x" * 30}):
                b = bridge.Bridge(args)
                b.run()
            server.shutdown()
        return b, joins, logs

    def test_an_open_server_gets_no_token_even_when_one_is_set(self):
        _, joins, _ = self.join({"type": "error", "code": "join_denied"})
        self.assertEqual((joins[0]["token"], joins[0]["name"], joins[0]["room"]), ("", "Ana", "amigos"))

    def test_a_final_refusal_is_not_tried_again(self):
        for code in ("unauthorized", "invalid_identity", "join_denied"):
            b, joins, logs = self.join({"type": "error", "code": code})
            self.assertEqual(len(joins), 1)
            self.assertEqual(b.exit_code, bridge.EXIT_REFUSED)
            self.assertEqual([m["code"] for m in logs if m["kind"] == "join_refused"], [code])


if __name__ == "__main__":
    unittest.main()
