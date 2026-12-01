"""UI v7: validação, processo real da sobreposição (fora da tela) e ligação com o worker."""
import sys
import time
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / "tools"
sys.path[:0] = [str(TOOLS), str(Path(__file__).resolve().parent)]
import vita_ui  # noqa: E402

RECT = ["-6000", "-6000", "1920", "1080"]
MENU = {"id": "menu", "anchor": "Center", "width": 360, "interactive": True, "title": "Loja", "elements": [
    {"type": "text", "id": "t", "text": "Olá"}, {"type": "progress", "id": "p", "value": 25, "max": 100},
    {"type": "input", "id": "i", "placeholder": "Nome", "max_length": 5}, {"type": "button", "id": "b", "text": "Comprar"}]}


class ValidationTests(unittest.TestCase):
    def test_screen_keeps_only_known_fields(self):
        s = vita_ui.screen({**MENU, "evil": 1, "elements": [{"type": "text", "id": "t", "text": "x", "font": "y"}]})
        self.assertEqual(s["elements"], [{"type": "text", "id": "t", "text": "x", "size": 16}])
        self.assertNotIn("evil", s)

    def test_invalid_screens(self):
        t = {"type": "text", "id": "t", "text": "x"}
        for change in ({"id": "A B"}, {"anchor": "Middle"}, {"width": 5000}, {"width": float("nan")}, {"interactive": 1},
                       {"elements": [t, t]}, {"elements": [t] * 25}, {"elements": [{**t, "color": "red"}]},
                       {"elements": [{**t, "text": "a\x1b"}]}, {"elements": [{**t, "type": "html"}]},
                       {"elements": ["x"]}, {"title": ""}, {"interactive": False}):
            with self.assertRaises(vita_ui.UiError, msg=change):
                vita_ui.screen({**MENU, **change})

    def test_notice(self):
        self.assertEqual(vita_ui.notice({"text": "Olá", "kind": "info"}), ("Olá", 5))
        for a in ({"text": "x", "kind": "fatal"}, {"text": "", "kind": "info"}, {"text": "x" * 201, "kind": "info"},
                  {"text": "x", "kind": "info", "seconds": 31}, {"text": "x\x1b", "kind": "info"}):
            with self.assertRaises(vita_ui.UiError, msg=a):
                vita_ui.notice(a)

    def test_missing_process_is_reported(self):
        u = vita_ui.UiProcess(0, ["Z:/nao/existe.exe"])
        with self.assertRaisesRegex(vita_ui.UiError, "ui_unavailable"):
            u.show(MENU)
        self.assertEqual(u.shown, {})
        with self.assertRaisesRegex(vita_ui.UiError, "unknown_element"):
            u.update({"screen": "menu", "element": "t", "text": "x"})


@unittest.skipUnless(sys.platform == "win32", "sobreposição Windows")
class OverlayTests(unittest.TestCase):
    def test_widgets_and_events_in_process(self):
        import tkinter as tk
        import vita_overlay
        out = []
        ov = vita_overlay.Overlay(rect=tuple(map(int, RECT)), out=out.append, take_focus=False)
        try:
            ov.run({"op": "show", "screen": vita_ui.screen(MENU)})
            p = ov.panels["menu"]
            p.w["b"].invoke()
            p.w["i"].insert(0, "abcdefgh")  # longo demais: recusado
            self.assertEqual(p.w["i"].get(), "")
            p.w["i"].insert(0, "abcde")
            p.w["i"].submit()  # o Tk só entrega teclas à janela com foco
            ov.run({"op": "update", "screen": "menu", "element": "t", "text": "Novo"})
            self.assertEqual(p.w["t"]["text"], "Novo")
            ov.run({"op": "update", "screen": "menu", "element": "p", "value": 50})
            c = p.w["p"]
            self.assertAlmostEqual(c.coords(c.bar)[2], int(c["width"]) / 2, delta=1)
            style = vita_overlay.u32.GetWindowLongW(p.hwnd, vita_overlay.GWL_EXSTYLE)
            self.assertFalse(style & vita_overlay.TRANSPARENT)
            hud = {**MENU, "id": "hud", "interactive": False, "elements": MENU["elements"][:2]}
            ov.run({"op": "show", "screen": vita_ui.screen(hud)})
            style = vita_overlay.u32.GetWindowLongW(ov.panels["hud"].hwnd, vita_overlay.GWL_EXSTYLE)
            self.assertTrue(style & vita_overlay.TRANSPARENT and style & vita_overlay.NOACTIVATE)
            ov.closed("menu")
            ov.closed("menu")  # repetido não gera segundo evento
            self.assertEqual([(e["element"], e["kind"], e["value"]) for e in out],
                             [("b", "click", ""), ("i", "submit", "abcde"), ("", "close", "")])
            ov.run({"op": "clear"})
            self.assertEqual(ov.panels, {})
            with self.assertRaises(KeyError):
                ov.run({"op": "update", "screen": "menu", "element": "t", "text": "x"})
        finally:
            try:
                ov.root.destroy()
            except tk.TclError:
                pass

    def test_real_process(self):
        u = vita_ui.UiProcess(0, [sys.executable, "-u", str(TOOLS / "vita_overlay.py"), "--rect", *RECT, "--no-focus"])
        try:
            u.show(MENU)
            u.update({"screen": "menu", "element": "t", "text": "Olá, ação"})
            with self.assertRaisesRegex(vita_ui.UiError, "invalid_command"):
                u.update({"screen": "menu", "element": "p", "text": "x"})
            for i in range(7):
                u.show({**MENU, "id": f"m{i}"})
            with self.assertRaisesRegex(vita_ui.UiError, "limit"):
                u.show({**MENU, "id": "extra"})
            u.clear({})
            self.assertEqual(u.shown, {})
            u.show(MENU)
            u.proc.kill()
            u.proc.wait(5)
            with self.assertRaisesRegex(vita_ui.UiError, "ui_unavailable"):
                u.update({"screen": "menu", "element": "t", "text": "x"})
            self.assertEqual(u.shown, {})
            u.show(MENU)  # reinicia
            proc = u.proc
        finally:
            u.close()
        self.assertIsNotNone(proc.poll())
        with self.assertRaisesRegex(vita_ui.UiError, "ui_unavailable"):
            u.show(MENU)


class WorkerTests(unittest.TestCase):
    def test_worker_announces_and_forwards(self):
        import vita_engine_api as api
        from test_engine_api import FakeEngine

        class FakeUi:
            def __init__(self):
                self.ops, self.closed = {"ui.show": self.show}, False

            def show(self, a):
                raise vita_ui.UiError("limit")

            def close(self):
                self.closed = True

        ui, out = FakeUi(), []
        w = api.CommandWorker(api.EngineApi(FakeEngine(), lambda: None, lambda p: True, ui=ui), out.append)
        self.assertIn("ui.show", w.capabilities()["ops"])
        w.submit({"id": 1, "op": "ui.show", "args": {}})
        ui.on_event({"screen": "menu", "element": "b", "kind": "click", "value": ""})
        end = time.time() + 3
        while len(out) < 2 and time.time() < end:
            time.sleep(0.01)
        w.close()
        self.assertTrue(ui.closed)
        self.assertIn({"type": "ui_event", "screen": "menu", "element": "b", "kind": "click", "value": ""}, out)
        self.assertEqual([m["error"] for m in out if m["type"] == "game_result"], ["limit"])


if __name__ == "__main__":
    unittest.main()
