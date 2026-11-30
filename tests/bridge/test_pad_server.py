"""Verifica o controle de processo do pad_server sem Frida nem jogo."""
import ctypes
import ctypes.wintypes as wt
import importlib.util
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

TOOLS = Path(__file__).resolve().parents[2] / "tools"


def load_with_fake_frida():
    script = types.SimpleNamespace(load=Mock(), exports_sync=types.SimpleNamespace())
    session = types.SimpleNamespace(create_script=Mock(return_value=script))
    frida = types.SimpleNamespace(attach=Mock(return_value=session))
    autopilot = types.SimpleNamespace(IMAGE="synthetic", JS="%IMAGE%")
    spec = importlib.util.spec_from_file_location("pad_server_tested", TOOLS / "pad_server.py")
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"frida": frida, "prologue_autopilot": autopilot}):
        spec.loader.exec_module(module)
    return module, frida


class PadServerTests(unittest.TestCase):
    def run_with_waits(self, waits):
        module, frida = load_with_fake_frida()
        handle = 0x100000001
        kernel = types.SimpleNamespace(
            OpenProcess=Mock(return_value=handle),
            WaitForSingleObject=Mock(side_effect=waits),
            CloseHandle=Mock(return_value=True),
        )
        with tempfile.TemporaryDirectory() as directory:
            commands = str(Path(directory) / "commands.txt")
            with patch.object(ctypes, "WinDLL", return_value=kernel, create=True), \
                    patch.object(sys, "argv", ["pad_server.py", "--pid", "1234", "--commands", commands]):
                if waits[-1] == 0xffffffff:
                    with self.assertRaises(OSError):
                        module.main()
                else:
                    module.main()
        self.assertEqual(kernel.OpenProcess.restype, wt.HANDLE)
        self.assertEqual(kernel.WaitForSingleObject.argtypes, [wt.HANDLE, wt.DWORD])
        kernel.WaitForSingleObject.assert_called_with(handle, 200)
        kernel.CloseHandle.assert_called_once_with(handle)
        frida.attach.assert_called_once_with(1234)

    def test_wait_timeout_then_process_exit(self):
        self.run_with_waits([0x102, 0])

    def test_wait_failure_closes_handle(self):
        self.run_with_waits([0xffffffff])


if __name__ == "__main__":
    unittest.main()
