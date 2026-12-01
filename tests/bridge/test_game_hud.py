"""Texto no HUD do jogo: limpeza do texto, código chamado e comando ui.notify."""
import ctypes
import os
import struct
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "tools"), str(Path(__file__).resolve().parent)]
import game_hud  # noqa: E402
import vita_engine_api as api  # noqa: E402
from test_engine_api import ME, FakeEngine  # noqa: E402


class ClipTests(unittest.TestCase):
    def test_markup_and_lines(self):
        self.assertEqual(game_hud.clip("a\n b ~r~<b>"), b"a b -r-(b)")

    def test_limit_keeps_whole_characters(self):
        out = game_hud.clip("€" * 300)
        self.assertEqual(out.decode("utf-8"), "€" * (game_hud.MAX_BYTES // 3))


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.e = FakeEngine()
        self.e.p.ped = lambda: ME
        self.e.wait = lambda t, timeout: self.e.mode == "done"
        with mock.patch.dict(os.environ, {"VITA_UI": "0"}):
            self.api = api.EngineApi(self.e, lambda: (ME, (0, 0, 0), 0), lambda p: True)
        self.args = {"text": "Olá", "kind": "success", "seconds": 8}

    def test_runs_on_the_game_hud_without_the_overlay(self):
        self.e.ret = 1
        self.assertNotIn("ui.show", self.api.ops)
        self.assertEqual(self.api.execute("ui.notify", self.args), (True, "", None))
        ped, _, func, args, _ = self.e.posts[-1]
        at, ms = struct.unpack_from("<QQ", args, 16)
        self.assertEqual((ped, func, ms, self.e.p.written[at]), (ME, 0x9000, 8000, "Olá".encode() + b"\0"))

    def test_failures(self):
        self.assertEqual(self.api.execute("ui.notify", self.args)[1], "game_rejected")
        self.e.mode = "hang"
        self.assertEqual(self.api.execute("ui.notify", self.args)[1], "game_timeout")
        self.e.mode = "full"
        self.assertEqual(self.api.execute("ui.notify", self.args)[1], "game_busy")
        self.assertEqual(self.api.execute("ui.notify", {**self.args, "kind": "x"})[1], "invalid_command")


@unittest.skipUnless(sys.platform == "win32", "código Win64")
class CodeTests(unittest.TestCase):
    def run_code(self, manager):
        """Executa o código real com funções falsas no lugar das do jogo."""
        k = ctypes.WinDLL("kernel32")
        k.VirtualAlloc.restype = ctypes.c_void_p
        k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
        at, log, keep = k.VirtualAlloc(None, 0x1000, 0x3000, 0x40), [], []
        raw = game_hud.code(0)
        fn = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64)
        for rva, name, ret in ((game_hud.LOCK, "lock", 0), (game_hud.UNLOCK, "unlock", 0), (game_hud.MANAGER, "mgr", manager),
                               (game_hud.SET_TEXT, "set", 0), (game_hud.PRINT, "print", 0)):
            f = fn(lambda a, b, name=name, ret=ret: (log.append((name, a, b)), ret)[1])
            keep.append(f)
            old = b"\x48\xb8" + struct.pack("<Q", rva)
            self.assertIn(old, raw)
            raw = raw.replace(old, b"\x48\xb8" + struct.pack("<Q", ctypes.cast(f, ctypes.c_void_p).value))
        ctypes.memmove(at, raw, len(raw))
        args, ret = (ctypes.c_uint64 * 4)(0, 0, 0x1234, 8000), ctypes.c_uint64(7)
        ctx = (ctypes.c_uint64 * 3)(ctypes.addressof(args), ctypes.addressof(ret), 4)
        ctypes.CFUNCTYPE(None, ctypes.c_uint64)(at)(ctypes.addressof(ctx))
        return log, ret.value

    def test_order_and_arguments(self):
        log, ret = self.run_code(0x5678)
        self.assertEqual([n for n, _, _ in log], ["lock", "mgr", "set", "mgr", "print", "unlock"])
        self.assertEqual((log[0][1], log[5][1]), (game_hud.MUTEX, game_hud.MUTEX))
        self.assertEqual((log[2][1:], log[4][1], log[4][2] & 0xFFFFFFFF, ret), ((0x5678, 0x1234), 0x5678, 8000, 1))

    def test_no_manager(self):
        log, ret = self.run_code(0)
        self.assertEqual(([n for n, _, _ in log], ret), (["lock", "mgr", "unlock"], 0))


class FeedCommandTests(CommandTests):
    def test_message(self):
        self.e.ret = 7
        a = {"style": "big", "text": "VITA", "title": "Sala", "detail": "ação", "seconds": 4}
        self.assertEqual(self.api.execute("ui.message", a), (True, "", {"id": 7}))
        at, = struct.unpack_from("<Q", self.e.posts[-1][3], 16)
        raw = self.e.p.written[at]
        size, ctor, kind, n = struct.unpack_from("<QQII", raw)
        entries = {o: (form, v) for o, form, v in struct.iter_unpack("<IIQ", raw[24:])}
        self.assertEqual((size, ctor - self.e.p.g.base, kind, n), (0x70, 0x237E6E0, 1, 4))
        self.assertEqual(entries[0x4C], (0, struct.unpack("<I", struct.pack("<f", 4))[0]))
        texts = self.e.p.written[at + game_hud.FEED_TEXT_AT]
        for offset, want in ((0x68, "Sala"), (0x60, "VITA"), (0x58, "ação")):
            start = entries[offset][1] - at - game_hud.FEED_TEXT_AT
            self.assertEqual(texts[start:].split(b"\0")[0], want.encode())

    def test_longest_message_fits_the_frame(self):
        self.e.ret = 1
        self.assertTrue(self.api.execute("ui.message", {"style": "big", "text": "€" * 300, "title": "€" * 80, "detail": "€" * 80})[0])
        at, = struct.unpack_from("<Q", self.e.posts[-1][3], 16)
        self.assertLess(len(self.e.p.written[at]), game_hud.FEED_TEXT_AT)
        self.assertLess(game_hud.FEED_TEXT_AT + len(self.e.p.written[at + game_hud.FEED_TEXT_AT]), game_hud.FEED_FRAME)

    def test_invalid(self):
        for a in ({"style": "shard", "text": "x"}, {"style": "toast"}, {"style": "help", "text": "x", "title": "y"},
                  {"style": "toast", "text": "x", "detail": "y"}, {"style": "help", "text": "x" * 301},
                  {"style": "help", "text": "x", "seconds": 31}, {"style": [], "text": "x"}):
            self.assertEqual(self.api.execute("ui.message", a)[:2], (False, "invalid_command" if a["style"] != [] else "adapter_error"), a)
        self.assertEqual(self.api.execute("ui.message", {"style": "help", "text": "x"})[1], "game_rejected")

    def test_spinner_is_hidden_at_the_end(self):
        self.assertTrue(self.api.execute("ui.spinner", {"text": "Carregando"})[0])
        self.assertTrue(self.api.hud.spinning)
        self.api.cleanup()
        self.assertFalse(self.api.hud.spinning)
        self.assertEqual(self.e.posts[-1][2], 0x9000 + 0x300)


@unittest.skipUnless(sys.platform == "win32", "código Win64")
class FeedCodeTests(unittest.TestCase):
    def test_item_is_built_and_posted(self):
        k = ctypes.WinDLL("kernel32")
        k.VirtualAlloc.restype = ctypes.c_void_p
        k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
        item, log, keep = (ctypes.c_ubyte * 0x100)(), [], []
        fn = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64)

        def fake(name, ret):
            f = fn(lambda a, b, c: (log.append((name, a, b, c)), ret)[1])
            keep.append(f)
            return ctypes.cast(f, ctypes.c_void_p).value
        raw = game_hud.feed_code(0)
        me = ctypes.addressof(item)
        for rva, name, ret in ((game_hud.LOCK, "lock", 0), (game_hud.UNLOCK, "unlock", 0), (game_hud.FEED, "mgr", 0x77),
                               (game_hud.ALLOC, "alloc", me), (game_hud.SET_STRING, "str", 0), (game_hud.POST, "post", 42)):
            old = b"\x48\xb8" + struct.pack("<Q", rva)
            self.assertIn(old, raw)
            raw = raw.replace(old, b"\x48\xb8" + struct.pack("<Q", fake(name, ret)))
        code = k.VirtualAlloc(None, 0x1000, 0x3000, 0x40)
        ctypes.memmove(code, raw, len(raw))
        d = struct.pack("<QQII", 0xC8, fake("ctor", 0), 12, 3) + b"".join(
            struct.pack("<IIQ", *e) for e in ((0x4C, 0, 0xAABBCCDD), (0x98, 1, 0x1234), (0x3C, 2, 0x1122334455667788)))
        buf = ctypes.create_string_buffer(d)
        args, ret = (ctypes.c_uint64 * 3)(0, 0, ctypes.addressof(buf)), ctypes.c_uint64(7)
        ctx = (ctypes.c_uint64 * 3)(ctypes.addressof(args), ctypes.addressof(ret), 3)
        ctypes.CFUNCTYPE(None, ctypes.c_uint64)(code)(ctypes.addressof(ctx))
        self.assertEqual([x[0] for x in log], ["lock", "mgr", "alloc", "ctor", "str", "post", "unlock"])
        self.assertEqual((log[2][1], log[3][1], log[4][1:3]), (0xC8, me, (me + 0x98, 0x1234)))
        self.assertEqual((log[5][1], log[5][2] & 0xFFFFFFFF, log[5][3], ret.value), (0x77, 12, me, 42))
        self.assertEqual(bytes(item)[0x3C:0x50], struct.pack("<QQI", 0x1122334455667788, 0, 0xAABBCCDD))


if __name__ == "__main__":
    unittest.main()
