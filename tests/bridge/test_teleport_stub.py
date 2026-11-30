"""Executa o stub de teleporte neste processo, com ped e SetPosition falsos."""
import ctypes
import importlib.util
import struct
import sys
import types
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / "tools"


def load():
    saved = sys.modules.get("ped_vtable")
    fake = types.ModuleType("ped_vtable")
    fake.SLOTS, fake.VTABLE, fake.Proc = 125, 0x62F7170, object
    sys.modules["ped_vtable"] = fake
    try:
        spec = importlib.util.spec_from_file_location("player_teleport_ut", TOOLS / "player_teleport.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    finally:
        if saved is None:
            del sys.modules["ped_vtable"]
        else:
            sys.modules["ped_vtable"] = saved
    return m


class WantedTests(unittest.TestCase):
    def engine(self, handle=0x460001, index=3):
        t = load()
        e = t.Teleporter.__new__(t.Teleporter)
        base, mem = 0x10000, {}

        def put(at, fmt, *v):
            mem[at] = struct.pack(fmt, *v)
        put(0x5000 + 0x9C, "<I", handle)
        put(base + t.INFO_STRIDE, "<I", 0x10)
        put(base + t.INFO_TABLE, "<Q", 0x8000)
        put(base + t.INFO_POOL, "<Q", 0x9000)
        put(0x8000 + (1 * 0x10 + 0x4A) * 2, "<H", index)
        put(0x9000 + 0x4A0, "<2Q", 0x100000, 0x7000)
        put(0x100000 + 3 * 0x7000 + t.INFO_WANTED, "<I", 4)
        g = types.SimpleNamespace(base=base, read=lambda a, n: mem[a][:n])
        e.p = types.SimpleNamespace(g=g, q=lambda a: struct.unpack("<Q", mem[a])[0])
        return e

    def test_wanted_level_comes_from_player_info(self):
        self.assertEqual(self.engine().wanted_level(0x5000), 4)
        self.assertIsNone(self.engine(handle=0x420001).wanted_level(0x5000))
        self.assertIsNone(self.engine(index=0xFFFF).wanted_level(0x5000))


@unittest.skipUnless(sys.platform == "win32", "stub Win64")
class StubTests(unittest.TestCase):
    def setUp(self):
        self.t = t = load()
        k = ctypes.WinDLL("kernel32")
        k.VirtualAlloc.restype = ctypes.c_void_p
        k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
        self.base = k.VirtualAlloc(None, 0x1000, 0x3000, 0x40)
        self.seen, self.orig_calls, self.natives, self.ref = [], [], [], 0x1122334455667788
        u64 = ctypes.c_uint64
        SET = ctypes.CFUNCTYPE(None, u64, u64, ctypes.c_int, ctypes.c_int, ctypes.c_int)
        TICK, REF, NAT = ctypes.CFUNCTYPE(u64, u64), ctypes.CFUNCTYPE(None, u64, u64, ctypes.c_int), ctypes.CFUNCTYPE(None, u64)
        self.set = SET(lambda ped, v, w, p, warp: self.seen.append(
            (ped, struct.unpack("<3f", ctypes.string_at(v, 12)), w, p, warp)))
        self.tick = TICK(lambda ped: self.orig_calls.append(ped) or 7)
        self.mkref = REF(lambda ped, out, kind: ctypes.memmove(out, struct.pack("<2Q", self.ref, kind), 16) and None)
        self.nat = NAT(self._native)
        addr = lambda f: ctypes.cast(f, ctypes.c_void_p).value  # noqa: E731
        self.f_set, self.f_nat = addr(self.set), addr(self.nat)
        table = [0] * 125
        table[t.SLOT_TICK] = addr(self.tick)
        img = t.build(tuple(table), self.base, addr(self.mkref))
        ctypes.memmove(self.base, img, len(img))
        self.ped, self.flag = (u64 * 16)(), ctypes.c_uint32(0x80000003)
        self.ped[0] = 0xABC
        self.call = TICK(self.base + t.CODE)

    def _native(self, ctx):
        args, ret, n, nr = struct.unpack("<2Q2I", ctypes.string_at(ctx, 24))
        self.natives.append((ctypes.string_at(args, 32), n, nr))

    def request(self, i, vt, kind=0, args=struct.pack("<4f", 1, 2, 3, 0), nargs=0):
        t, e = self.t, self.base + self.t.ENTRIES + i * self.t.ENTRY_SIZE
        for off, data in ((t.E_PED, struct.pack("<4Q2IQ", ctypes.addressof(self.ped), ctypes.addressof(self.flag),
                                                0x80000001, vt, kind, 1, self.f_nat if kind else self.f_set)),
                          (t.E_CTX, struct.pack("<2Q2I", e + t.E_ARGS, e + t.E_RET, nargs, 0)),
                          (t.E_ARGS, args), (t.E_FLAG, struct.pack("<Q", 1))):
            ctypes.memmove(e + off, data, len(data))

    def run_tick(self):
        self.assertEqual(self.call(0x55), 7)
        self.assertEqual(self.orig_calls[-1], 0x55)

    def state(self, i):
        e = self.base + self.t.ENTRIES + i * self.t.ENTRY_SIZE
        return struct.unpack("<Q", ctypes.string_at(e, 8)) + struct.unpack("<2Q", ctypes.string_at(e + self.t.E_DONE, 16))

    def test_idle_only_calls_original(self):
        self.run_tick()
        self.assertEqual((self.seen, self.natives), ([], []))

    def test_all_entries_run_once(self):
        for i in range(8):
            self.request(i, 0xABC)
        self.run_tick()
        self.run_tick()
        self.assertEqual(self.seen, [(ctypes.addressof(self.ped), (1.0, 2.0, 3.0), 1, 1, 1)] * 8)
        self.assertEqual([self.state(i) for i in range(8)], [(0, 1, 0)] * 8)

    def test_native_gets_ref_and_args(self):
        self.request(3, 0xABC, 1, bytes(16) + struct.pack("<4f", 5, 6, 7, 8), 4)
        self.run_tick()
        self.assertEqual(self.natives, [(struct.pack("<2Q", self.ref, 2) + struct.pack("<4f", 5, 6, 7, 8), 4, 0)])
        self.assertEqual(self.state(3), (0, 1, 0))

    def test_null_ref_is_skipped(self):
        self.ref = 0
        self.request(0, 0xABC, 1, bytes(32), 4)
        self.run_tick()
        self.assertEqual((self.natives, self.state(0)), ([], (0, 0, 1)))

    def test_destroyed_ped_is_skipped(self):
        self.request(0, 0xDEAD)
        self.request(1, 0xDEAD, 1, bytes(32))
        self.run_tick()
        self.assertEqual((self.seen, self.natives, self.state(0), self.state(1)), ([], [], (0, 0, 1), (0, 0, 1)))

    def test_free_slot_is_skipped(self):
        self.flag.value = 0x00000001
        self.request(7, 0xABC)
        self.run_tick()
        self.assertEqual((self.seen, self.state(7)), ([], (0, 0, 1)))


if __name__ == "__main__":
    unittest.main()
