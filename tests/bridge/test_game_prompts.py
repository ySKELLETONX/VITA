"""Executor de chamadas, prompts, menu e ícones do mapa, com um motor simulado que interpreta os passos."""
import ctypes
import os
import struct
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "tools"), str(Path(__file__).resolve().parent)]
import game_blips  # noqa: E402
import game_calls as gc  # noqa: E402
import game_hud  # noqa: E402
import game_prompts as gp  # noqa: E402
import vita_engine_api as api  # noqa: E402
from test_engine_api import ME  # noqa: E402

BASE, HEAP, ENTRY = 0x10000000, 0x50000000, 0x40000000


class Memory:
    base = BASE

    def __init__(self):
        self.b, self.next = {}, HEAP

    def read(self, at, size):
        return bytes(self.b.get(at + i, 0) for i in range(size))

    def write(self, at, data):
        self.b.update({at + i: c for i, c in enumerate(data)})

    def q(self, at):
        return struct.unpack("<Q", self.read(at, 8))[0]

    def alloc(self, size):
        self.next += (size + 0xFFF) & ~0xFFF
        return self.next - ((size + 0xFFF) & ~0xFFF)


class Engine:
    """p e p.g são a mesma memória. Executa na hora, salvo com paused."""

    def __init__(self):
        self.p, self.calls, self.paused, self.feed, self.returns = Memory(), [], False, [], {}
        self.p.g, self.p.ped = self.p, lambda: ME
        self.done, self.pending, self.full = 0, [], False

    def post(self, ped, kind, func, args, warp, nargs):
        if self.full:
            return None
        ticket = (ENTRY + 0x100 * len(self.pending) if self.paused else ENTRY, self.done, 0)
        if self.paused:
            self.p.write(ticket[0] + 0x38, struct.pack("<3Q", self.done, 0, 0))
            self.pending.append((ticket, func, args))
        else:
            self.execute(ticket, func, args)
        return ticket

    def execute(self, ticket, func, args):
        a, b = struct.unpack_from("<2Q", args.ljust(0x20, b"\0"), 16)
        head = self.p.read(a, 24)
        size, ctor, kind, n = struct.unpack("<QQII", head)
        if kind < 16 and size in {s[1] for s in game_hud.STYLES.values()}:   # item do feed
            self.feed.append((kind, {o: (form, v) for o, form, v in struct.iter_unpack("<IIQ", self.p.read(a + 24, 16 * n))}))
            ret = len(self.feed)
        else:
            ret = self.steps(a, b)
        self.done += 1
        self.p.write(ticket[0] + 0x38, struct.pack("<3Q", self.done, 0, 0))
        self.p.write(ticket[0] + 0x70, struct.pack("<Q", ret))

    def steps(self, at, count):
        m = self.p
        for i in range(count):
            fn, *v, mask, to = struct.unpack("<6QI4xQ", m.read(at + i * gc.STEP, gc.STEP))
            v = [m.q(x) if mask >> k & 1 else x for k, x in enumerate(v)]
            out = 0
            if fn == gc.WRITE:
                m.write(v[0] + v[1], struct.pack("<I", v[2]))
            elif fn == gc.STOP_IF_NULL:
                if not v[0]:
                    return i
            elif fn == gc.READ:
                out = m.q(v[0] + v[1])
            elif fn > 16:
                rva = fn - BASE
                self.calls.append((rva, *v))
                out = self.returns.get(rva, lambda *_: 0)(*v) or 0
            if to:
                m.write(to, struct.pack("<Q", out))
        return count

    def resume(self):
        self.paused, pending, self.pending = False, self.pending, []
        for p in pending:
            self.execute(*p)

    def wait(self, t, timeout):
        return t is not None and not self.paused

    def names(self):
        return [c[0] for c in self.calls]


class Base(unittest.TestCase):
    def setUp(self):
        self.e = Engine()
        self.e.returns = {gp.ALLOC: lambda size, *_: self.e.p.alloc(size),
                          gp.FIND_ACTION: lambda table, out, action, *_: self.e.p.write(out, struct.pack("<HB", action & 0x7FFF | 1, 2)),
                          game_hud.FEED: lambda *_: 0x77, game_hud.MANAGER: lambda *_: 0x88000000,
                          game_blips.MANAGER: lambda *_: 0x99}
        with mock.patch.dict(os.environ, {"VITA_UI": "0"}):
            self.api = api.EngineApi(self.e, lambda: (ME, (0, 0, 0), 0), lambda p: True)
        self.prompts, self.events = self.api.prompts, []
        self.prompts.start = lambda: None
        self.api.on_hud_event = lambda *a: self.events.append(a)

    def ok(self, op, **args):
        done, error, value = self.api.execute(op, args)
        self.assertEqual((done, error), (True, ""), (op, args))
        return value

    def error(self, op, **args):
        return self.api.execute(op, args)[1]

    def press(self, name, down=True):
        self.e.p.write(self.prompts.shown[name].obj + gp.O_PRESSED, bytes([down]))
        for f in self.prompts.poll():
            f()

    def arm(self):
        for p in self.prompts.shown.values():
            p.armed = 0

    def tap(self, name):
        self.arm()
        self.press(name, False)
        self.press(name)
        if name in self.prompts.shown:
            self.press(name, False)


class CallsTests(Base):
    def test_late_frame_is_not_rewritten(self):
        calls = self.api.hud.calls
        self.e.paused = True
        used = []
        for _ in range(gc.FRAMES):
            f = calls.frame()
            used.append(f.at)
            f.call(0x1234)
            self.assertIsNone(calls.run(f, 0))
        self.assertEqual(len(set(used)), gc.FRAMES)
        with self.assertRaises(BlockingIOError):
            calls.frame()
        self.assertEqual(self.error("ui.prompt", id="p", text="x", button="x"), "game_busy")
        self.e.resume()
        self.assertEqual(calls.waiting(), 0)
        calls.frame()

    def test_stop_if_null(self):
        calls = self.api.hud.calls
        f = calls.frame()
        slot = f.slot()
        f.call(gc.STOP_IF_NULL, gc.Ref(slot))
        f.call(0x1234)
        self.assertIs(calls.run(f), False)
        self.assertNotIn(0x1234, self.e.names())

    @unittest.skipUnless(sys.platform == "win32", "código Win64")
    def test_code_runs_natively(self):
        k = ctypes.WinDLL("kernel32")
        k.VirtualAlloc.restype = ctypes.c_void_p
        k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
        fn, log, keep = ctypes.CFUNCTYPE(ctypes.c_uint64, *[ctypes.c_uint64] * 5), [], []

        def fake(name, ret):
            f = fn(lambda *a: (log.append((name, *a)), ret)[1])
            keep.append(f)
            return ctypes.cast(f, ctypes.c_void_p).value
        raw = gc.code(0)
        for rva, name in ((gc.LOCK, "lock"), (gc.UNLOCK, "unlock")):
            old = b"\x48\xb8" + struct.pack("<Q", rva)
            self.assertIn(old, raw)
            raw = raw.replace(old, b"\x48\xb8" + struct.pack("<Q", fake(name, 0)))
        code = k.VirtualAlloc(None, 0x1000, 0x3000, 0x40)
        ctypes.memmove(code, raw, len(raw))
        mem = (ctypes.c_uint64 * 8)(0, 0, 0, 0, 0xAA)
        at = ctypes.addressof(mem)
        f = gc.Frame(0, 0)
        f.call(fake("five", 77), 1, 2, 3, 4, 5, to=at)
        f.call(fake("ref", 0), gc.Ref(at), 9)
        f.call(gc.WRITE, at, 8, 0x1234)
        f.call(gc.OR_BYTE, at, 32, 1)
        f.call(gc.READ, at, 0, to=at + 16)
        f.call(gc.ADD, at, 5, to=at + 24)
        f.call(gc.STOP_IF_NULL, gc.Ref(at + 40))
        f.call(fake("never", 0))
        buf = ctypes.create_string_buffer(b"".join(f.steps))
        args, ret = (ctypes.c_uint64 * 4)(0, 0, ctypes.addressof(buf), len(f.steps)), ctypes.c_uint64(9)
        ctx = (ctypes.c_uint64 * 3)(ctypes.addressof(args), ctypes.addressof(ret), 4)
        ctypes.CFUNCTYPE(None, ctypes.c_uint64)(code)(ctypes.addressof(ctx))
        self.assertEqual([x[0] for x in log], ["lock", "five", "ref", "unlock"])
        self.assertEqual((log[1][1:], log[2][1:3]), ((1, 2, 3, 4, 5), (77, 9)))
        self.assertEqual((list(mem)[:5], ret.value), ([77, 0x1234, 77, at + 5, 0xAB], 6))


class PromptTests(Base):
    def test_tap_and_reuse(self):
        self.ok("ui.prompt", id="p", text="Abrir", button="x")
        obj = self.prompts.shown["p"].obj
        self.assertIn((gp.REGISTER, 0, obj), [c[:3] for c in self.e.calls])
        self.tap("p")
        self.tap("p")
        self.assertEqual(self.events, [("p", "prompt", "click")] * 2)
        self.ok("ui.prompt_hide", id="p")
        self.assertEqual(self.prompts.shown, {})
        self.ok("ui.prompt", id="q", text="Outro", button="y")
        self.assertEqual(self.prompts.shown["q"].obj, obj)
        self.ok("ui.prompt_hide", id="nao-existe")

    def test_button_already_held_does_not_count(self):
        self.ok("ui.prompt", id="p", text="Abrir", button="up")
        self.press("p", False)      # o jogo ainda não leu o botão
        self.press("p", True)       # o mesmo aperto que abriu
        self.arm()
        self.press("p", True)
        self.assertEqual(self.events, [])
        self.tap("p")
        self.assertEqual(len(self.events), 1)

    def test_hold(self):
        self.ok("ui.prompt", id="p", text="Segure", button="a", hold=800)
        prompt = self.prompts.shown["p"]
        self.assertIn((gp.SET_HOLD, prompt.obj, 800), [c[:3] for c in self.e.calls])
        self.e.p.write(prompt.obj + gp.O_HANDLER, struct.pack("<Q", HEAP - 0x1000))
        self.arm()
        self.prompts.poll()
        self.e.p.write(HEAP - 0x1000 + gp.H_DONE, b"\1")
        self.assertEqual(len(self.prompts.poll()), 1)
        self.assertEqual(len(self.prompts.poll()), 0)

    def test_limits_and_invalid(self):
        for i in range(gp.MAX_PROMPTS):
            self.ok("ui.prompt", id=f"p{i}", text="x", button="x")
        self.assertEqual(self.error("ui.prompt", id="extra", text="x", button="x"), "limit")
        for a in ({"button": "start"}, {"button": []}, {"id": "menu-up"}, {"hold": 50}, {"hold": 20000}, {"text": ""}):
            self.assertIn(self.error("ui.prompt", **{"id": "p0", "text": "x", "button": "x", **a}), ("invalid_command", "adapter_error"), a)
        self.ok("ui.clear")
        self.assertEqual(self.prompts.shown, {})

    def test_paused_prompt_can_still_be_removed(self):
        self.ok("ui.prompt", id="p", text="x", button="x")
        self.ok("ui.prompt_hide", id="p")
        self.e.paused = True
        self.assertEqual(self.error("ui.prompt", id="p", text="x", button="x"), "game_timeout")
        self.e.resume()
        self.assertIn("p", self.prompts.shown)
        self.ok("ui.prompt_hide", id="p")

    def test_events_per_second(self):
        self.ok("ui.prompt", id="p", text="x", button="x")
        for _ in range(gp.EVENTS_PER_SECOND + 5):
            self.tap("p")
        self.assertEqual(len(self.events), gp.EVENTS_PER_SECOND)


class MenuTests(Base):
    MENU = {"id": "m", "title": "Garagem", "items": [{"id": f"i{n}", "text": f"Item {n}"} for n in range(3)]}

    def setUp(self):
        super().setUp()
        patch = mock.patch.object(gp.GameMenu, "keep_exclusive")
        patch.start()
        self.addCleanup(patch.stop)

    def text(self):
        form, at = self.e.feed[-1][1][0x60]
        return self.e.p.read(at, 1792).split(b"\0")[0].decode()

    def test_navigation(self):
        self.ok("ui.menu", **self.MENU)
        self.assertIn("Item 0</font>", self.text())
        self.tap("menu-down")
        self.assertIn("Item 1</font>", self.text())
        self.tap("menu-up")
        self.tap("menu-up")
        self.assertIn("Item 2</font>", self.text())
        self.tap("menu-right")
        self.assertEqual(self.events, [("m", "i2", "click")])
        self.tap("menu-b")
        self.assertEqual(self.events[-1], ("m", "", "close"))
        self.assertEqual((self.api.menu.menu, self.prompts.shown), (None, {}))
        cancels = [c for c in self.e.calls if c[0] == game_hud.CANCEL]
        self.assertEqual([c[3] for c in cancels], list(range(1, len(self.e.feed) + 1)))

    def test_text_is_not_markup_and_long_list(self):
        items = [{"id": f"i{n}", "text": "€" * 40} for n in range(32)]
        items[0]["text"] = "<b>x</b>"
        self.ok("ui.menu", id="m", title="T", items=items)
        self.assertIn("(b)x(/b)", self.text())
        self.assertIn("1/32", self.text())
        self.api.menu.move(20)
        self.assertTrue(self.text().endswith("21/32"))

    def test_buttons_are_reserved_and_invalid(self):
        self.ok("ui.menu", **self.MENU)
        self.assertEqual(self.error("ui.prompt", id="p", text="x", button="up"), "busy")
        self.ok("ui.prompt", id="p", text="x", button="y")
        for a in ({"items": []}, {"items": [{"id": "a", "text": "x"}] * 2}, {"title": ""}, {"labels": {"left": "x"}},
                  {"items": [{"id": "a", "text": "x" * 41}]}, {"items": [{"id": "A", "text": "x"}]}, {"items": ["x"]}):
            self.assertEqual(self.error("ui.menu", **{**self.MENU, **a}), "invalid_command", a)
        self.ok("ui.menu_hide")
        self.assertEqual(list(self.prompts.shown), ["p"])
        self.assertEqual(self.events, [])

    def test_cleanup(self):
        self.ok("ui.menu", **self.MENU)
        self.api.cleanup()
        self.assertEqual((self.prompts.shown, self.api.menu.menu), ({}, None))


class ExclusiveTests(Base):
    def test_buttons_are_taken_until_the_menu_closes(self):
        self.ok("ui.menu", **MenuTests.MENU)
        end = time.monotonic() + 2
        while gp.SET_EXCLUSIVE not in self.e.names() and time.monotonic() < end:
            time.sleep(0.01)
        self.ok("ui.menu_hide")
        time.sleep(0.1)
        n = self.e.names().count(gp.SET_EXCLUSIVE)
        self.assertGreaterEqual(n, 4)
        time.sleep(0.1)
        self.assertEqual(self.e.names().count(gp.SET_EXCLUSIVE), n)


class BlipTests(Base):
    AT = {"x": 1, "y": 2, "z": 3}

    def setUp(self):
        super().setUp()
        self.ids = iter(range(100, 1000))

        def add(*_):
            blip = self.e.p.alloc(0x200)
            self.e.p.write(blip + game_blips.O_ID, struct.pack("<I", next(self.ids)))
            return blip
        self.e.returns[game_blips.ADD] = add
        self.e.returns[game_blips.FIND] = lambda mgr, ident, *_: 0x1234 if ident == 100 else 0

    def test_life(self):
        h = self.ok("blip.create", style="friendly", name="Garagem: ação", sprite="blip_car", **self.AT)["handle"]
        self.assertIn(game_hud.joaat("blip_style_friendly"), next(c for c in self.e.calls if c[0] == game_blips.ADD))
        self.assertIn(game_hud.joaat("blip_car"), next(c for c in self.e.calls if c[0] == game_blips.SET_SPRITE))
        self.ok("blip.update", handle=h, name="Nova", scale=2, **self.AT)
        self.assertEqual({game_blips.SET_COORDS, game_blips.SET_SCALE} - set(self.e.names()), set())
        self.ok("blip.delete", handle=h)
        self.assertEqual(self.error("blip.delete", handle=h), "invalid_handle")

    def test_gone_blip_and_invalid(self):
        self.ok("blip.create", style="friendly", **self.AT)
        h = self.ok("blip.create", style="objective", **self.AT)["handle"]
        self.assertEqual(self.error("blip.update", handle=h, name="x"), "game_rejected")
        for a in ({"style": "enemy"}, {"sprite": "Blip Car"}, {"name": ""}, {"scale": 9}, {"x": float("nan")}):
            self.assertEqual(self.error("blip.create", **{"style": "friendly", **self.AT, **a}), "invalid_command", a)

    def test_limit_and_cleanup(self):
        for _ in range(game_blips.MAX_BLIPS):
            self.ok("blip.create", style="friendly", **self.AT)
        self.assertEqual(self.error("blip.create", style="friendly", **self.AT), "limit")
        self.api.cleanup()
        self.assertEqual(self.api.blips.blips, {})
        self.assertEqual(self.e.names().count(game_blips.REMOVE), game_blips.MAX_BLIPS)


class MessageExtrasTests(Base):
    def test_icon_color_score_cancel(self):
        self.ok("ui.message", style="toast", text="oi", title="t", icon="contact_default", color="#ffd464")
        kind, f = self.e.feed[-1]
        self.assertEqual((kind, f[game_hud.T_ICON]), (12, (2, 0x54632661C87478B8)))
        self.assertIn(b'<font color="#ffd464">oi</font>', self.e.p.read(f[0xA8][1], 60))
        n = self.ok("ui.message", style="score", text="VITA", amount=-50)["id"]
        self.assertEqual(self.e.feed[-1][1][0x80], (0, 0xFFFFFFCE))
        self.ok("ui.message_cancel", style="score", id=n)
        self.assertEqual(self.e.calls[-1][1:4], (0x77, 8, n))
        for a in ({"style": "help", "icon": "x"}, {"style": "big", "color": "#ffffff"}, {"style": "score"},
                  {"style": "help", "amount": 1}, {"style": "toast", "icon": "A"}, {"style": "toast", "color": "red"}):
            self.assertEqual(self.error("ui.message", text="x", **a), "invalid_command", a)
        self.assertEqual(self.error("ui.message_cancel", style="x", id=1), "invalid_command")

    def test_objective_is_cleared_only_if_still_ours(self):
        hud = self.api.hud
        hud.objective = b"nosso"
        self.e.p.write(0x88000000 + game_hud.O_OBJECTIVE, b"missao\0")
        hud.clear_objective()
        self.assertNotIn(game_hud.CLEAR_OBJECTIVE, self.e.names())
        self.e.p.write(0x88000000 + game_hud.O_OBJECTIVE, b"nosso\0\0")
        hud.clear_objective()
        self.assertIn(game_hud.CLEAR_OBJECTIVE, self.e.names())


if __name__ == "__main__":
    unittest.main()
