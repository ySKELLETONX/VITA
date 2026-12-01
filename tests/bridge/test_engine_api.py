"""Executor v7 com jogo falso; o thunk é executado nativamente neste processo."""
import ctypes
import struct
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import vita_engine_api as api  # noqa: E402

BASE, ME, NPC = 0x140000000, 0x1000, 0x2000


def entry(sig, ret="n", flags=0):
    return ["1234", "X", "NS", 0, sig, ret, flags, [f"p{i}" for i in range(len(sig))]]


NATIVES = {0xAB: entry("Pfv", "i"), 0xAC: entry("i", "i"), 0xAD: entry("iE", "E"), 0xAE: entry("IFWb", "v"),
           0xAF: entry("qhf", "q"), 0xB0: entry("", "f", 1), 0xB1: entry("", "n", 2), 0xB2: entry("p"), 0xB3: entry("s"),
           0xB4: entry("", "X"), 0xB5: entry("V"), 0xB6: entry("vvvvvvv"), 0xB7: entry("EE")}


class FakeGame:
    base = BASE

    def __init__(self):
        self.live, self.mem = [ME], {ME + 0x20: 77, NPC + 0x20: 77}

    def peds(self):
        return list(self.live)

    def read(self, addr, size):
        if addr == 0x500 + 0x70:
            return self.mem["wide"]
        if addr >= 0x9000:
            return self.mem.get("outs", b"").ljust(size, bytes(1))
        return struct.pack("<3Q", *self.mem["counts"])


class FakeProc:
    def __init__(self):
        self.g, self.written = FakeGame(), {}

    def q(self, a):
        return self.g.mem.get(a, 0)

    def alloc(self, _n):
        return 0x9000

    def write(self, a, d):
        self.written[a] = d


class FakeEngine:
    def __init__(self):
        self.p, self.posts, self.mode, self.ret, self.deleted = FakeProc(), [], "done", 0, []
        self.wide = None

    def model_id(self, _ped):
        return 5

    def create_ped(self, model, x, y, z, h):
        self.p.g.live.append(NPC)
        return NPC

    def destroy_ped(self, ped):
        self.p.g.live.remove(ped)
        self.deleted.append(ped)
        return True

    def go_straight(self, ped, x, y, z, speed):
        return True

    def post(self, ped, kind, func, args, warp, nargs):
        if self.mode == "full":
            return None
        self.posts.append((ped, kind, func, args, nargs))
        self.p.g.mem["counts"] = {"done": (1, 0, 1), "skip": (0, 1, 1), "hang": (0, 0, 1)}[self.mode]
        self.p.g.mem[0x500 + 0x70] = self.ret
        self.p.g.mem["wide"] = self.wide or struct.pack("<2Q", self.ret, 0)
        return 0x500, 0, 0


class FakeSpawner:
    def __init__(self, kinds):
        self.kinds, self.asked = kinds, []

    def model_is(self, native, h, world):
        kind = self.kinds[h]
        return None if kind is None else kind == {0x44604E0: "ped", 0x4460540: "vehicle"}[native]

    def ped(self, mid, pos, q):
        self.asked.append(mid)
        return 1

    def poll(self, slot):
        return NPC


class EngineApiTests(unittest.TestCase):
    def setUp(self):
        self.e = FakeEngine()
        self.pose = (ME, (1.0, 2.0, 3.0), 90.0)
        self.full = api.EngineApi(self.e, lambda: self.pose, lambda p: True, True, True, NATIVES)

    def test_unverified_and_natives_are_opt_in(self):
        ops = api.EngineApi(self.e, lambda: self.pose, lambda p: True).ops
        self.assertNotIn("native.call", ops)
        self.assertIn("player.damage", ops)

    def test_lethal_changes_are_refused_without_the_flag(self):
        a = api.EngineApi(self.e, lambda: self.pose, lambda p: True)
        self.e.ret = 50
        for op, args in (("player.set_health", {"health": 0}), ("player.damage", {"amount": 50})):
            self.e.posts.clear()
            self.assertEqual(a.execute(op, args)[1], "unsupported")
            self.assertFalse([p for p in self.e.posts if p[2] != BASE + 0x3C09F50])
        self.assertTrue(a.execute("player.damage", {"amount": 49})[0])
        self.assertTrue(self.full.execute("player.damage", {"amount": 500})[0])

    def test_health_argument_layout(self):
        self.assertEqual(self.full.execute("player.set_health", {"health": 60}), (True, "", None))
        ped, kind, func, args, nargs = self.e.posts[-1]
        self.assertEqual((ped, kind, func, nargs, len(args)), (ME, 1, BASE + 0x3C13BE0, 7, 56))
        self.assertEqual(struct.unpack_from("<i", args, 0x10)[0], 60)
        self.assertEqual(args[0x18:0x28], bytes(16))
        self.assertEqual(struct.unpack_from("<2q", args, 0x28), (0, 1))

    def test_damage_argument_layout(self):
        self.assertTrue(self.full.execute("player.damage", {"amount": 25})[0])
        _, _, func, args, nargs = self.e.posts[-1]
        self.assertEqual((func, nargs, len(args)), (BASE + 0x4BD88B0, 8, 64))
        self.assertEqual(struct.unpack_from("<2q", args, 0x10), (25, 0))
        self.assertEqual(args[0x20:0x30], bytes(16))
        self.assertEqual(struct.unpack_from("<2q", args, 0x30), (1, -1))

    def test_health_read_and_failures(self):
        self.e.ret = 0xFFFFFFFF00000064
        self.assertEqual(self.full.execute("player.state", {})[2]["health"], 100)
        self.e.mode = "skip"
        self.assertEqual(self.full.execute("player.state", {})[1], "invalid_handle")
        self.e.mode = "full"
        self.assertEqual(self.full.execute("player.state", {})[1], "game_busy")
        self.pose = None
        self.assertEqual(self.full.execute("player.state", {})[1], "no_local_player")

    def test_hang_is_reported_as_timeout(self):
        self.e.mode, old, api.TIMEOUT = "hang", api.TIMEOUT, 0.05
        try:
            self.assertEqual(self.full.execute("player.damage", {"amount": 1})[1], "game_timeout")
        finally:
            api.TIMEOUT = old

    def test_invalid_numbers_never_reach_the_game(self):
        for bad in (None, True, "5", -1, 1.5, float("nan"), 10**9):
            self.assertEqual(self.full.execute("player.damage", {"amount": bad})[1], "invalid_command")
        self.assertEqual(self.full.execute("player.teleport", {"x": 1, "y": 2, "z": 1e9, "heading": 0})[1], "invalid_command")
        self.assertEqual(self.e.posts, [])

    def test_npc_lifecycle_and_slot_reuse(self):
        at = {"x": 0, "y": 0, "z": 0, "heading": 0}
        ok, _, v = self.full.execute("npc.create", at)
        self.assertTrue(ok)
        self.assertEqual(self.full.execute("npc.go_to", {**at, **v})[0], True)
        self.e.p.g.mem[NPC + 0x20] = 99  # outro ped ocupou o slot
        self.assertEqual(self.full.execute("npc.damage", {**v, "amount": 1})[1], "invalid_handle")
        self.e.p.g.mem[NPC + 0x20] = 77
        self.assertEqual(self.full.execute("entity.delete", v)[1], "invalid_handle")
        self.assertEqual(self.full.execute("npc.create", {**at, "model": "0xaa"})[1], "unsupported")  # sem Spawner
        self.full.execute("npc.create", at)
        self.full.cleanup()
        self.assertEqual((self.e.deleted, self.full.handles), ([NPC], {}))

    def test_vehicle_lifecycle(self):
        veh, g = 0x3000, self.e.p.g

        class FakeVehicles:
            live, occupied, created = {0x4000}, {}, []

            def all(self):
                return set(self.live)

            def id_of(self, h):
                return {0xAA: 8, 0xBB: 9, 0xDD: 7}.get(h)

            def model_id(self, _v):
                return 8

            def create(self, model, *a):
                self.created.append((model, a))
                self.live = self.live | {veh}
                return veh

            def seats(self, _v):
                return self.occupied

            def seat(self, ped, v, seat):
                self.seated = (ped, v, seat)
                return True

            def destroy(self, v):
                self.live = self.live - {v}
                return True

        fake = FakeVehicles()
        g.mem[veh + 0x20] = 55
        spawner = FakeSpawner({0xAA: "vehicle", 0xBB: "ped", 0xDD: None})
        a = api.EngineApi(self.e, lambda: self.pose, lambda p: True, vehicles=fake, spawner=spawner)
        self.assertNotIn("vehicle.create", self.full.ops)
        at = {"x": 1, "y": 2, "z": 3, "heading": 0}
        self.assertEqual(a.execute("vehicle.create", {**at, "model": "0xcc"})[1], "unknown_model")
        self.assertEqual(a.execute("vehicle.create", {**at, "model": "0xbb"})[1], "wrong_model_type")
        self.assertEqual(a.execute("vehicle.create", {**at, "model": "0xdd"})[1], "game_timeout")  # o jogo não respondeu
        self.assertEqual(a.execute("npc.create", {**at, "model": "0xaa"})[1], "wrong_model_type")
        ok, _, npc = a.execute("npc.create", {**at, "model": "0xbb"})
        self.assertTrue(ok)
        self.e.p.g.live.append(NPC)
        self.assertEqual(spawner.asked[0], 9)
        self.assertTrue(a.execute("npc.weapon", {**npc, "collection": 0x1234})[0])
        ped, _, func, args, nargs = self.e.posts[-1]
        self.assertEqual((ped, func, nargs), (NPC, BASE + 0x4A87EA0, 4))
        self.assertEqual(struct.unpack_from("<2q", args, 16), (0x1234, 0x066532DD))
        self.assertEqual(a.execute("npc.weapon", {**npc, "collection": 0})[1], "invalid_command")
        self.assertTrue(a.execute("entity.delete", npc)[0])
        ok, _, v = a.execute("vehicle.create", {**at, "model": "0xaa"})
        self.assertTrue(ok)
        self.assertEqual(fake.created[0][0], 8)
        self.assertEqual(a.execute("npc.go_to", {**at, **v})[1], "wrong_entity_type")
        self.assertEqual(a.execute("entity.get_health", v)[1], "unsupported")
        self.assertEqual(a.execute("vehicle.seat", {**v, "seat": 3})[1], "unsupported")
        self.assertTrue(a.execute("vehicle.seat", {**v, "seat": 0})[0])
        self.assertEqual(fake.seated, (ME, veh, 0))
        fake.occupied = {0: ME}
        self.assertEqual(a.execute("vehicle.seat", {**v, "seat": 0})[1], "occupied")
        self.assertEqual(a.execute("entity.delete", v)[1], "occupied")
        fake.occupied = {}
        self.assertTrue(a.execute("entity.delete", v)[0])
        self.assertEqual((fake.live, a.handles), ({0x4000}, {}))

    def native(self, h, *a):
        return self.full.execute("native.call", {"hash": f"0x{h:016x}", "args": list(a)})

    def test_natives_never_called(self):
        for h, code in ((0xB0, "needs_script_thread"), (0xB1, "known_crash"), (0xB2, "unsupported_native"),
                        (0xB3, "unsupported_native"), (0xB4, "unsupported_native"), (0xFF, "unknown_native")):
            self.assertEqual(self.native(h)[1], code)
        self.assertEqual(self.e.posts, [])

    def test_native_call_encoding(self):
        self.e.ret = 0x2A
        ok, _, v = self.native(0xAB, {"t": "local_ped", "v": 0}, {"t": "float", "v": 1.5}, {"t": "vec3", "v": [1, 2, 3]})
        self.assertEqual((ok, v), (True, {"raw": f"{0x2A:016x}"}))
        ped, _, func, args, nargs = self.e.posts[-1]
        self.assertEqual((ped, func, nargs), (ME, BASE + 0x1234, 5))
        self.assertEqual(struct.unpack_from("<f", args, 0x10)[0], 1.5)
        self.assertEqual(struct.unpack_from("<3f", args, 0x18), (1, 2, 3))
        self.assertTrue(self.native(0xAC, {"t": "int", "v": -7})[0])
        _, _, func, args, nargs = self.e.posts[-1]
        self.assertEqual((func, nargs), (0x9000, 1))
        self.assertEqual(struct.unpack_from("<Qq", args, 0x10), (BASE + 0x1234, -7))
        self.assertTrue(self.native(0xAF, {"t": "long", "v": "0xffffffffffffffff"}, {"t": "int", "v": 2**32 - 1}, {"t": "int", "v": 2})[0])
        self.assertEqual(struct.unpack_from("<QQf", self.e.posts[-1][3], 0x18), (2**64 - 1, 2**32 - 1, 2.0))

    def test_native_arguments_must_match_the_catalog(self):
        one, vec, me, out = {"t": "int", "v": 1}, {"t": "vec3", "v": [1, 2, 3]}, {"t": "local_ped"}, {"t": "out"}
        for h, *a in ((0xAC,), (0xAC, one, one), (0xAC, {"t": "float", "v": 1.0}), (0xAC, {"t": "int", "v": 2**32}),
                      (0xAC, {"t": "int", "v": True}), (0xAC, {"t": "int", "v": 1.5}), (0xAC, out), (0xAC, vec), (0xAC, 1),
                      (0xAD, one, one), (0xAB, me, {"t": "float", "v": float("nan")}, vec), (0xAF, {"t": "long", "v": "zz"}, one, one),
                      (0xAB, me, {"t": "float", "v": 1}, {"t": "vec3", "v": [1, 2]}), (0xAE, out, out, out, {"t": "int", "v": 2}),
                      (0xB7, one, {"t": "null"})):
            self.assertEqual(self.native(h, *a)[1], "invalid_command", (hex(h), a))
        self.assertEqual(self.native(0xB5, me)[1], "wrong_entity_type")  # ped onde vai veículo
        self.assertEqual(self.native(0xAD, one, {"t": "entity", "v": 9})[1], "invalid_handle")
        self.assertEqual(self.native(0xAD, one, {"t": "ref", "v": 9})[1], "invalid_handle")
        self.assertEqual(self.native(0xB6, *[vec] * 7)[1], "too_large")
        self.assertEqual(self.full.execute("native.call", {"args": []})[1], "adapter_error")
        self.assertEqual(self.e.posts, [])

    def test_entities_anywhere_and_returned_references(self):
        npc = self.full.execute("npc.create", {"x": 1, "y": 2, "z": 3})[2]["handle"]
        five, ref = {"t": "int", "v": 5}, bytes(range(1, 17))
        self.e.wide = ref
        self.assertEqual(self.native(0xAD, five, {"t": "entity", "v": npc})[::2], (True, {"ref": 1}))
        make, use = self.e.posts[-2:]
        self.assertEqual((make[0], make[2]), (NPC, 0x9000 + 0x40))  # a referência vem do jogo
        self.assertEqual(use[3][0x18:], struct.pack("<Q", 5) + ref)
        # E volta como argumento, sem passar bytes pelo servidor.
        self.assertTrue(self.native(0xAD, five, {"t": "ref", "v": 1})[0])
        self.assertEqual(self.e.posts[-1][3][0x20:], ref)
        self.assertTrue(self.native(0xB7, {"t": "null"}, {"t": "null"})[0])
        self.e.wide = bytes(16)
        self.assertEqual(self.native(0xAD, five, {"t": "null"})[2], {"ref": 0})
        self.e.wide = ref
        for _ in range(api.nc.MAX_REFS + 5):
            self.native(0xAD, five, {"t": "null"})
        self.assertEqual(len(self.full.refs), api.nc.MAX_REFS)

    def test_out_parameters_and_vectors(self):
        self.e.p.g.mem["outs"], self.e.wide = struct.pack("<i12xf12x3f", -3, 2.5, 1, 2, 3), struct.pack("<4f", 4, 5, 6, 0)
        a = [{"t": "out"}] * 3 + [{"t": "int", "v": 1}]
        self.assertEqual(self.native(0xAE, *a)[2], {"vec": [4, 5, 6], "out": [-3, 2.5, [1, 2, 3]]})
        at = struct.unpack_from("<3Q", self.e.posts[-1][3], 0x18)
        self.assertEqual([x - at[0] for x in at], [0, 0x10, 0x20])
        self.assertTrue(0x9100 <= at[0] < 0xA000)
        self.assertEqual(self.e.p.written[at[0]], bytes(0x100))
        self.native(0xAE, *a)
        self.assertNotEqual(struct.unpack_from("<Q", self.e.posts[-1][3], 0x18)[0], at[0])
        self.e.wide = struct.pack("<4f", float("nan"), 0, 0, 0)
        self.assertEqual(self.native(0xAE, *a)[1], "invalid_result")

    def test_catalog_is_complete(self):
        cat = api.nc.load()
        self.assertGreater(len(cat), 6800)
        for h, (rva, name, _, level, sig, ret, flags, params, likely) in cat.items():
            self.assertTrue(set(sig) <= set("ihbfqvPVOEIHBFWpsA") and len(sig) == len(params) and ret in "nbihfqvPVOEAX", hex(h))
            self.assertEqual(name is None, level is None)
            self.assertTrue(likely is None or name is None, hex(h))
        self.assertEqual(api.nc.refusal(cat[0x6D40C881B2E5A6F3]), "needs_script_thread")  # PAUSE_CLOCK derrubou o jogo
        self.assertEqual(api.nc.refusal(cat[0x158C3F087DC97878]), "")                     # GET_ENTITY_HEALTH

    def test_worker_answers_in_order(self):
        out = []
        w = api.CommandWorker(self.full, out.append)
        self.assertIn("native.call", w.capabilities()["ops"])
        for i, op in enumerate(("player.teleport", "nope")):
            w.submit({"id": i, "op": op, "args": {"x": 0, "y": 0, "z": 0, "heading": 0}})
        end = time.time() + 3
        while len(out) < 2 and time.time() < end:
            time.sleep(0.01)
        w.close()
        self.assertEqual([(r["id"], r["ok"], r["error"]) for r in out], [(0, True, ""), (1, False, "unsupported")])

    @unittest.skipUnless(sys.platform == "win32", "thunk Win64")
    def test_thunk_runs_natively(self):
        k = ctypes.WinDLL("kernel32")
        k.VirtualAlloc.restype = ctypes.c_void_p
        k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
        code = k.VirtualAlloc(None, 0x1000, 0x3000, 0x40)
        ctypes.memmove(code, api.nc.THUNK, len(api.nc.THUNK))
        seen = []
        F = ctypes.CFUNCTYPE(None, ctypes.c_uint64)

        def native(ctx):
            args, ret = struct.unpack("<2Q", ctypes.string_at(ctx, 16))
            seen.append(struct.unpack("<2Q", ctypes.string_at(args, 16)))
            ctypes.memmove(ret, struct.pack("<Q", 99), 8)
        f = F(native)
        args = (ctypes.c_uint64 * 8)(1, 2, ctypes.cast(f, ctypes.c_void_p).value, 11, 22)
        ret = ctypes.c_uint64(0)
        ctx = (ctypes.c_uint64 * 3)(ctypes.addressof(args), ctypes.addressof(ret), 2)
        F(code)(ctypes.addressof(ctx))
        self.assertEqual((seen, ret.value), ([(11, 22)], 99))
        ctypes.memmove(code, api.nc.COPY_REF, len(api.nc.COPY_REF))
        wide = (ctypes.c_uint64 * 2)()
        ctx = (ctypes.c_uint64 * 3)(ctypes.addressof(args), ctypes.addressof(wide), 2)
        F(code)(ctypes.addressof(ctx))
        self.assertEqual(tuple(wide), tuple(args[:2]))


if __name__ == "__main__":
    unittest.main()
