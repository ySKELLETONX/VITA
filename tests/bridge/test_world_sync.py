"""Mundo da sala (v8) com jogo falso; o código nativo (por quadro e de criação) roda neste processo."""
import asyncio
import ctypes
import math
import struct
import sys
import types
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / "tools"
sys.path.insert(0, str(TOOLS))
import combat  # noqa: E402
import netsim  # noqa: E402
import spawner  # noqa: E402
import world_engine  # noqa: E402
import world_sync  # noqa: E402

BASE, ME = 0x140000000, 0x1000
k32 = ctypes.WinDLL("kernel32") if sys.platform == "win32" else None


def executable(code: bytes) -> int:
    k32.VirtualAlloc.restype = ctypes.c_void_p
    a = k32.VirtualAlloc(None, 0x3000, 0x3000, 0x40)
    ctypes.memmove(a, code, len(code))
    return a


@unittest.skipUnless(k32, "código nativo de Windows x64")
class NativeTests(unittest.TestCase):
    def test_frame_code_writes_only_enabled_entries_and_reaches_the_original(self):
        values = (ctypes.c_uint32 * 2)(5, 17010)
        hits = []
        original = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64)(lambda x: hits.append(x) or 42)
        table = executable(b"")
        struct_ = struct.pack("<3QII", 0, world_engine.MAGIC, 0, 1, 0)
        struct_ += struct.pack("<QII", ctypes.addressof(values), 2, 1)
        struct_ += struct.pack("<QII", ctypes.addressof(values) + 4, 700, 0)
        ctypes.memmove(table, struct_, len(struct_))
        code = world_engine.frame_code(table)[:-8] + struct.pack("<Q", ctypes.cast(original, ctypes.c_void_p).value)
        run = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64)(executable(code))
        self.assertEqual(run(7), 42)
        self.assertEqual(hits, [7])                     # argumentos preservados
        self.assertEqual(list(values), [2, 17010])
        ctypes.memmove(table + 0x18, struct.pack("<I", 0), 4)
        values[0] = 5
        run(8)
        self.assertEqual(list(values), [5, 17010])      # desligado não grava
        self.assertEqual(ctypes.c_uint64.from_address(table + 0x10).value, 2)

    def spawn(self, code, imm, kind):
        """Executa o helper com descritor e fila falsos; devolve o que a fila recebeu."""
        got = {}
        res = (ctypes.c_uint64 * 2)()
        F = ctypes.c_void_p

        def functor(addr):
            return struct.unpack("<4Q", ctypes.string_at(addr, 32))

        def init(desc, b, c):
            ctypes.memset(desc, 0, 0x180)
            got["init"] = (b if kind == "object" else ctypes.c_uint32.from_address(b).value)
            if kind == "ped":
                ctypes.memmove(desc + 0x20, c, 64)
            return desc

        def queue_(a, b, c, d, *_):
            created, failed, valid = (a, b, c) if kind == "ped" else (b, c, d)
            got["functors"] = [functor(created), functor(failed), functor(valid)]
            got["desc"] = ctypes.string_at(d if kind == "ped" else a, 0x180)
            cap, invoke, copy, _ = got["functors"][0]
            clone = ctypes.c_uint64(0)                  # o jogo copia a captura antes de usar
            ctypes.CFUNCTYPE(None, F, F)(copy)(ctypes.addressof(clone), cap)
            ctypes.CFUNCTYPE(None, F, ctypes.c_uint64, F)(invoke)(ctypes.addressof(clone), 0x77, 0xABC0)
            got["valid"] = ctypes.CFUNCTYPE(ctypes.c_ubyte)(got["functors"][2][1])()
            return 0x480EED

        fi = ctypes.CFUNCTYPE(F, F, F, F)(init)
        fq = ctypes.CFUNCTYPE(ctypes.c_uint32, F, F, F, F)(queue_)
        c = bytearray(code)
        for off, f in zip(imm, (fi, fq)):
            struct.pack_into("<Q", c, off, ctypes.cast(f, F).value)
        at = executable(bytes(c))
        for off, b in ((0x400, spawner.CREATED), (0x440, spawner.COPY), (0x480, spawner.NOTHING), (0x4C0, spawner.VALID)):
            ctypes.memmove(at + off, b, len(b))
        mat = struct.pack("<16f", *range(16))
        args = bytes(16) + struct.pack("<2Q", 0x594066C8AE7FEC66 if kind == "object" else 0xB00CC0E, ctypes.addressof(res))
        args += mat + struct.pack("<4Q", at + 0x400, at + 0x440, at + 0x480, at + 0x4C0)
        self.assertEqual(len(args), 0x80)               # limite da fila do Teleporter
        buf = ctypes.create_string_buffer(args, len(args))
        ret = ctypes.c_uint64(0)
        ctx = (ctypes.c_uint64 * 4)(ctypes.addressof(buf), ctypes.addressof(ret), 0, 0)
        ctypes.CFUNCTYPE(None, F)(at)(ctypes.addressof(ctx))
        return got, list(res), ret.value, mat

    def test_object_request(self):
        got, res, ret, mat = self.spawn(spawner.OBJECT, spawner.OBJECT_IMM, "object")
        self.assertEqual((got["init"], res, ret), (0x594066C8AE7FEC66, [0xABC0, 0x77], 0x480EED))
        self.assertEqual(got["desc"][:64], mat)
        self.assertEqual(got["desc"][0x91] & 1, 1)
        self.assertEqual(got["desc"][0x92], 8)
        self.assertEqual(got["valid"], 1)

    def test_ped_request(self):
        got, res, ret, mat = self.spawn(spawner.PED, spawner.PED_IMM, "ped")
        self.assertEqual((got["init"], res, ret), (0xB00CC0E, [0xABC0, 0x77], 0x480EED))
        d = got["desc"]
        self.assertEqual(d[0x20:0x60], mat)
        self.assertEqual(struct.unpack_from("<H", d, 0)[0], 1)
        self.assertEqual(struct.unpack_from("<I", d, 4)[0], 7)
        self.assertEqual((d[8], d[0x61], d[0x6D], d[0x73]), (6, 1, 1, 1))


class RotationTests(unittest.TestCase):
    def test_quaternion_matches_compass_headings(self):
        for deg in (0, 45, 90, 179, -90, -135):
            half = -math.radians(deg) / 2
            q = (0, 0, math.sin(half), math.cos(half))
            f = spawner.rotation_rows(q)[1]
            self.assertAlmostEqual(f[0], math.sin(math.radians(deg)), 6)
            self.assertAlmostEqual(f[1], math.cos(math.radians(deg)), 6)
            self.assertAlmostEqual(spawner.heading_of(q), deg, 4)

    def test_rows_and_back(self):
        import random
        r = random.Random(3)
        for _ in range(200):
            q = [r.gauss(0, 1) for _ in range(4)]
            n = math.sqrt(sum(v * v for v in q))
            q = [v / n for v in q]
            p = spawner.rows_rotation(*spawner.rotation_rows(q))
            self.assertAlmostEqual(abs(sum(a * b for a, b in zip(p, q))), 1, 5)


class FakeGame:
    base = BASE

    def __init__(self):
        self.ents = {}                # ent -> {"pool", "pos", "type"}

    def add(self, ent, pool, pos=(0, 0, 0), kind=7):
        self.ents[ent] = {"pool": pool, "pos": pos, "type": kind}

    def ped(self):
        return ME

    def peds(self, _rva=None):
        return [e for e, d in self.ents.items() if d["pool"] == "ped"]

    def ped_pos(self, e=None):
        return e, self.ents[e or ME]["pos"]

    def is_real_ped(self, _):
        return True

    def read(self, addr, n):
        for e, d in self.ents.items():
            if addr == e + 0xE8:
                return struct.pack("<I", d["type"] << 18)
            if addr == e + 0x50:
                return struct.pack("<2f", 0, 1)
        return bytes(n)


class FakeEngine:
    def __init__(self, g):
        self.g, self.p = g, types.SimpleNamespace(g=g, ped=lambda: ME, q=lambda a: 0xA0)
        self.calls, self.hp, self.level, self.destroy_at = [], {}, 0, 0xD0

    def helpers(self):
        pass

    def post(self, ent, kind, func, args, warp=0, nargs=0):
        self.calls.append(("post", ent, func - BASE if func > BASE else func, args))
        if func == self.destroy_at:
            self.g.ents.pop(ent, None)
        return (0, 0, 0)

    def wait(self, t, timeout):
        return True

    def destroy_ped(self, ent, timeout=0):
        self.calls.append(("destroy", ent))
        self.g.ents.pop(ent, None)
        return True

    def health(self, ent, timeout=0):
        return self.hp.get(ent, 130)

    def wanted_level(self, _):
        return self.level

    def model_id(self, _):
        return 5

    def __getattr__(self, name):
        if name in ("go_straight", "stand_still", "set_heading", "place", "heal", "clear_wanted", "set_invincible"):
            return lambda *a, **k: self.calls.append((name, *a)) or True
        raise AttributeError(name)


class FakeVehicles:
    code = 0x5000

    def __init__(self, g, e):
        self.g, self.e, self.moves, self.occupants, self.where = g, e, [], {}, {}

    def helpers(self):
        pass

    def q(self, a):
        return 0xA0

    def all(self):
        return {e for e, d in self.g.ents.items() if d["pool"] == "car"}

    def seats(self, car):
        return {s: p for s, p in self.occupants.get(car, {}).items() if p in self.g.ents}

    def vehicle_of(self, ped):
        return self.where.get(ped)

    def id_of(self, h):
        return 9 if h != 0xBAD else None

    def model_hash(self, _):
        return 0x1122

    def spec(self, _):
        return None

    def above(self, pos):
        return pos[0], pos[1], pos[2] + 40

    def find_air(self, mid, x, y, z):
        return {e for e in self.all() if self.g.ents[e].get("air")}

    def request(self, mid, x, y, z, spec=None):
        self.g.add(0x7000, "car", (x, y, z))
        self.g.ents[0x7000]["air"] = True
        return 1

    def post_matrix(self, car, r, f, u, pos, warp=False):
        self.moves.append((car, pos, warp))
        self.g.ents[car].update(pos=pos, air=False)
        return (0, 0, 0)

    def finished(self, _):
        return True

    def matrix(self, e):
        return (1, 0, 0), (0, 1, 0), (0, 0, 1), self.g.ents[e]["pos"]

    def destroy(self, car, timeout=0):
        self.g.ents.pop(car, None)
        return True

    def seat(self, ped, car, seat, timeout=0):
        self.where[ped] = (car, seat)
        self.occupants.setdefault(car, {})[seat] = ped
        return True

    def post_cruise(self, ped, car, speed):
        self.e.calls.append(("cruise", ped, car, speed))
        return (0, 0, 0)


class FakeSpawner:
    def __init__(self, g):
        self.g, self.next, self.made, self.moved, self.ready = g, 0x9000, {}, [], True

    def _make(self, pool, pos):
        self.next += 0x1000
        self.g.add(self.next, pool, pos)
        self.made[self.next] = self.next
        return self.next

    def ped(self, mid, pos, q):
        return self._make("ped", pos)

    def object(self, model, pos, q):
        return self._make("object", pos)

    def poll(self, slot):
        return self.made[slot] if self.ready else 0

    def abandon(self, slot):
        pass

    def model_is(self, native, model, world):
        return True

    def objects(self):
        return {e for e, d in self.g.ents.items() if d["pool"] == "object"}

    def object_matrix(self, ent, pos, q, warp=True):
        self.moved.append((ent, pos))
        self.g.ents[ent]["pos"] = pos
        return (0, 0, 0)


class FakeWorld:
    def __init__(self):
        self.calls, self.now, self.paused, self.kind = [], (0, 0, 0), 0, 0

    def clock(self):
        return self.now

    def clock_paused(self):
        return self.paused

    def pause_clock(self, on):
        self.paused = int(on)
        self.calls.append(("pause", on))

    def set_clock(self, h, m, s):
        self.now = (h, m, s)
        self.calls.append(("clock", h, m, s))

    def weather(self):
        return 0, self.kind, 0.0

    def resolve_weather(self, k):
        return k ^ 1                  # apelido: o jogo guarda outro hash

    def set_weather(self, kind, seconds=0.0):
        self.kind = kind ^ 1
        self.calls.append(("weather", kind, round(seconds)))
        return True

    def __getattr__(self, name):
        def call(*a):
            self.calls.append((name, *a))
            return True
        return call


def record(i, kind="npc", owner=None, epoch=1, **kw):
    r = {"id": i, "kind": kind, "model": "00000000000000aa", "revision": 1, "owner": owner, "owner_epoch": epoch, "health": 100,
         "max_health": 100, "dead": False, "visible": True, "collision": True, "frozen": kind == "object", "invincible": False,
         "ambient": False, "task": {"type": "stand"}, "task_id": 1, "spec": None, "position": {"x": 5, "y": 0, "z": 0},
         "rotation": [0, 0, 0, 1], "velocity": {"x": 0, "y": 0, "z": 0}}
    r.update(kw)
    return r


class Rig(unittest.TestCase):
    def setUp(self):
        self.g = FakeGame()
        self.g.add(ME, "ped", (0, 0, 0))
        self.e = FakeEngine(self.g)
        self.v = FakeVehicles(self.g, self.e)
        self.s = FakeSpawner(self.g)
        self.w = FakeWorld()
        self.sent, self.logs = [], []
        log = lambda **k: self.logs.append(k)  # noqa: E731
        self.sync = world_sync.EntitySync(self.e, self.v, self.s, self.w, log, self.sent.append, "me", lambda: {"p2": (50, 0, 0)})
        self.world = world_sync.WorldSync(self.w, self.e, self.v, log, self.sync.kept)

    def up(self, *records, now=0.0):
        self.sync.receive({"upsert": [dict(r) for r in records], "state": [], "remove": []}, now)

    def run_steps(self, t0, n=3, dt=0.2):
        for k in range(n):
            self.sync.step(t0 + k * dt, (0, 0, 0))

    def local(self, i):
        return self.sync.items[i]


class EntityTests(Rig):
    def test_owner_runs_the_task_and_reports_when_done(self):
        self.up(record(1, owner="me", task={"type": "go_to", "to": {"x": 9, "y": 0, "z": 0}, "speed": 2}, task_id=4))
        self.run_steps(0)
        i = self.local(1)
        self.assertTrue(any(c[0] == "go_straight" and c[2:6] == (9, 0, 0, 2) for c in self.e.calls))
        self.assertTrue(any(m["type"] == "entity_state" for m in self.sent))
        self.g.ents[i.ent]["pos"] = (8.9, 0, 0)
        self.run_steps(2)
        done = [s for m in self.sent if m["type"] == "entity_state" for s in m["states"] if "task_done" in s]
        self.assertEqual((done[0]["id"], done[0]["epoch"], done[0]["task_done"]), (1, 1, 4))

    def test_others_follow_the_stream_and_never_report(self):
        self.up(record(1, owner="outro"))
        self.run_steps(0)
        for k in range(8):
            self.sync.receive({"upsert": [], "state": [{"id": 1, "position": {"x": 5 + k, "y": 0, "z": 0}, "rotation": [0, 0, 0, 1],
                              "velocity": {"x": 5, "y": 0, "z": 0}}], "remove": []}, 1 + k * 0.1)
            self.sync.step(1 + k * 0.1, (0, 0, 0))
        self.assertTrue(any(c[0] in ("go_straight", "place") for c in self.e.calls))
        self.assertEqual(self.sent, [])

    def test_damage_is_reported_healed_and_death_comes_from_the_server(self):
        self.up(record(1, owner="outro", health=100))
        self.run_steps(0, 4, 0.6)
        ent = self.local(1).ent
        self.e.hp[ent] = 65                      # metade dos 130 locais = 50 da vida do servidor
        self.sync.step(10, (0, 0, 0))
        self.assertEqual(self.sent, [{"type": "entity_damage", "id": 1, "amount": 50}])
        self.assertIn(("heal", ent, 130), self.e.calls)
        self.e.hp[ent] = 130
        self.up(record(1, owner="outro", health=0, dead=True, revision=3))
        self.sync.step(12, (0, 0, 0))
        kill = [c for c in self.e.calls if c[0] == "post" and c[2] == 0x3C13BE0]
        self.assertEqual(struct.unpack_from("<q", kill[0][3], 16)[0], 0)
        self.e.hp[ent] = 0
        self.sync.step(14, (0, 0, 0))
        n = len(self.e.calls)
        self.sync.step(16, (0, 0, 0))
        self.assertEqual(len(self.e.calls), n)   # morto: mais nenhuma tarefa
        self.up(record(1, owner="outro", revision=4))
        self.assertNotIn(ent, self.g.ents)       # reviveu: cópia nova

    def test_lethal_local_hit_reports_all_the_health_left(self):
        self.up(record(1, owner="me", health=80))
        self.run_steps(0, 4, 0.6)
        self.e.hp[self.local(1).ent] = 0
        self.sync.step(10, (0, 0, 0))
        self.assertIn({"type": "entity_damage", "id": 1, "amount": 80}, self.sent)

    def test_object_moves_only_on_a_new_epoch_and_flags_only_on_change(self):
        self.up(record(2, "object"))
        self.run_steps(0, 5)
        self.assertEqual(len(self.s.moved), 1)
        flags = [c for c in self.e.calls if c[0] == "post"]
        self.assertEqual([c[2] for c in flags], [spawner.FREEZE])
        self.up(record(2, "object", epoch=2, revision=2, position={"x": 7, "y": 1, "z": 0}, visible=False, collision=False))
        self.run_steps(5)
        self.assertEqual(self.s.moved[-1][1], (7, 1, 0))
        self.assertEqual([c[2] for c in self.e.calls if c[0] == "post"][1:], [spawner.SET_VISIBLE, spawner.SET_COLLISION])
        self.sync.receive({"upsert": [], "state": [], "remove": [2]}, 9)
        self.assertEqual(self.s.objects(), set())

    def test_vehicle_copy_follows_and_new_owner_puts_a_driver(self):
        drive = {"type": "drive_wander", "speed": 12.0}
        self.up(record(3, "vehicle", owner="outro", task=drive))
        self.run_steps(0, 3)
        self.assertEqual(self.local(3).ent, 0x7000)
        self.assertTrue(self.v.moves[0][2])                      # primeira posição: teleporte
        self.assertFalse(any(c[0] == "cruise" for c in self.e.calls))
        self.up(record(3, "vehicle", owner="me", epoch=2, revision=2, task=drive))
        self.run_steps(10, 8, 1.1)
        self.assertTrue(any(c[0] == "cruise" and c[2:] == (0x7000, 12.0) for c in self.e.calls))
        self.assertTrue(any(m["type"] == "entity_state" for m in self.sent))
        driver = self.local(3).driver
        self.assertIn(driver, self.sync.kept())
        self.sync.release()
        self.assertNotIn(0x7000, self.g.ents)
        self.assertNotIn(driver, self.g.ents)

    def test_missing_or_replaced_copies_are_created_again(self):
        self.up(record(1, owner="outro"))
        self.run_steps(0)
        first = self.local(1).ent
        del self.g.ents[first]
        self.run_steps(10)
        self.assertNotIn(self.local(1).ent, (0, first))

    def test_unknown_model_is_not_retried_every_frame(self):
        self.up(record(1, owner="me", model="0000000000000bad"))
        self.run_steps(0, 20, 0.5)
        self.assertEqual(sum(x["kind"] == "entity_bad_model" for x in self.logs), 1)

    def test_far_copies_are_dropped(self):
        self.up(record(1, owner="outro"))
        self.run_steps(0)
        ent = self.local(1).ent
        self.sync.step(5, (5000, 0, 0))
        self.assertNotIn(ent, self.g.ents)


class AmbientTests(Rig):
    def car(self, ent, driver, pos=(20, 0, 0)):
        self.g.add(ent, "car", pos, 5)
        self.g.add(driver, "ped", pos, 5)
        self.v.occupants[ent] = {0: driver}

    def test_host_offers_driven_cars_once_and_retires_them(self):
        self.car(0x7100, 0x2100)
        self.g.add(0x7200, "car", (10, 0, 0), 5)                 # sem motorista
        self.car(0x7300, 0x2300, (400, 0, 0))                    # longe
        self.sync.offer(1.0, (0, 0, 0), True)
        self.assertEqual([a["key"] for a in self.sent[0]["add"]], ["7100"])
        self.sync.ack({"7100": 55})
        self.up(record(55, "vehicle", owner="me", ambient=True, task={"type": "drive_wander", "speed": 12.0}))
        self.run_steps(2)
        self.assertEqual(self.local(55).ent, 0x7100)
        self.assertEqual(self.v.moves, [])                       # o carro é do jogo: ninguém o move
        self.sync.offer(3.0, (0, 0, 0), True)
        self.assertEqual(len([m for m in self.sent if m["type"] == "ambient"]), 1)
        del self.g.ents[0x7100]
        self.sync.offer(5.0, (0, 0, 0), True)
        self.assertEqual(self.sent[-1], {"type": "ambient", "add": [], "remove": [55]})

    def test_sweep_spares_what_the_bridge_owns(self):
        self.car(0x7100, 0x2100)
        self.g.add(0x7200, "car", (10, 0, 0), 7)                 # de missão
        self.up(record(1, owner="outro"))
        self.run_steps(0)
        mine = self.local(1).ent
        self.g.ents[mine]["type"] = 5
        self.world.update({"traffic": {"enabled": False, "density": 0, "parked": 0, "shared": False},
                           "pedestrians": {"density": 0, "scenario": 0}}, False, 0)
        for k in range(4):
            self.world.sweep(k)
        self.assertNotIn(0x2100, self.g.ents)                    # ocupante sai antes do carro
        self.assertIn(mine, self.g.ents)
        self.assertIn(ME, self.g.ents)
        self.assertTrue(any(c[0] == "post" and c[1] == 0x7100 for c in self.e.calls))
        self.assertFalse(any(c[0] == "post" and c[1] == 0x7200 for c in self.e.calls))

    def test_area_clear_is_local_and_expires(self):
        self.g.add(0x2100, "ped", (10, 0, 0), 5)
        self.g.add(0x2200, "ped", (90, 0, 0), 5)
        self.world.clear({"x": 0, "y": 0, "z": 0}, 30, ["pedestrians"], 0)
        self.world.sweep(1)
        self.assertNotIn(0x2100, self.g.ents)
        self.assertIn(0x2200, self.g.ents)
        self.g.add(0x2300, "ped", (5, 0, 0), 5)
        self.world.sweep(60)
        self.assertIn(0x2300, self.g.ents)


class SettingsTests(Rig):
    def settings(self, now=0.0, host=False, **kw):
        base = dict.fromkeys(("time", "weather", "wind", "traffic", "pedestrians", "police", "hidden", "combat"))
        self.world.update({**base, **kw}, host, now)

    def test_clock_follows_the_server_and_is_returned(self):
        self.settings(100, time={"seconds": 64800, "scale": 60, "frozen": False})
        self.world.step(100)
        self.assertEqual(self.w.now, (18, 0, 0))
        self.world.step(110)
        self.assertEqual(self.w.now, (18, 10, 0))
        self.settings(110)
        self.world.step(110.1)
        self.assertEqual(self.w.paused, 0)

    def test_midnight_wraps_and_a_frozen_clock_is_set_once(self):
        self.settings(0, time={"seconds": 86390, "scale": 10, "frozen": False})
        self.world.step(2)
        self.assertEqual(self.w.now, (0, 0, 10))
        self.settings(10, time={"seconds": 3600, "scale": 10, "frozen": True})
        for t in range(10, 20):
            self.world.step(t)
        self.assertEqual(sum(c[0] == "clock" for c in self.w.calls), 2)

    def test_weather_transition_then_held_against_the_game(self):
        self.settings(0, weather={"type": "00000010", "transition_ms": 10000, "elapsed_ms": 4000})
        self.world.step(0)
        self.world.step(3)
        self.assertEqual([c for c in self.w.calls if c[0] == "weather"], [("weather", 16, 6)])
        self.world.step(7)
        self.world.step(10)
        self.assertEqual([c for c in self.w.calls if c[0] == "weather"][1:], [("weather", 16, 0)])
        self.w.kind = 99                          # uma missão trocou o clima
        self.world.step(13)
        self.assertEqual([c for c in self.w.calls if c[0] == "weather"][2:], [("weather", 16, 0)])
        self.settings(14)
        self.world.step(14)
        self.assertIn(("release_weather",), self.w.calls)

    def test_wind_follows_the_active_weather_and_restores_every_card(self):
        mem = {}
        p = types.SimpleNamespace(write=lambda a, d: mem.__setitem__(a, d), q=lambda a: a)
        w = world_engine.WorldEngine(types.SimpleNamespace(p=types.SimpleNamespace(g=types.SimpleNamespace(
            base=0, read=lambda a, n: mem.get(a, bytes(n))), **vars(p))))
        game = struct.pack("<3f", 0.5, 2, 135)
        for card in (0x100, 0x200):
            mem[card + 8] = game
        w._wind_cards = lambda: {0x100}
        w.set_wind(10, 90)
        w._wind_cards = lambda: {0x200}                 # o clima trocou
        w.set_wind(10, 90)
        w.set_wind(3, 0)
        self.assertEqual(struct.unpack("<3f", mem[0x208]), (3, 3, 0))
        w.release_wind()
        self.assertEqual((mem[0x108], mem[0x208]), (game, game))

    def test_density_modes(self):
        t = {"enabled": True, "density": 0.5, "parked": 0.7, "shared": False}
        self.settings(0, traffic=t, pedestrians={"density": 0.2, "scenario": 0.3})
        self.world.density(0)
        self.assertEqual(self.w.calls[-1][1], {"vehicles": 0.5, "parked": 0.7, "peds": 0.2, "ambient": 0.2, "scenario": 0.3})
        self.assertFalse(self.world.traffic_off())
        for host, vehicles in ((True, 0.5), (False, 0.0)):
            self.settings(1, host, traffic={**t, "shared": True})
            self.world.density(1)
            self.assertEqual(self.w.calls[-1][1], {"vehicles": vehicles, "parked": 0.0})
            self.assertEqual(self.world.traffic_off(), not host)
        self.settings(2)
        self.world.density(2)
        self.assertEqual(self.w.calls[-1][1], {})

    def test_police_modes(self):
        for mode, level, cap in (("off", 6, 0), ("capped", 2, 2), ("capped", 6, None), ("game", 1, None)):
            self.settings(0, police={"mode": mode, "max_level": level})
            self.world.police(0)
            self.assertEqual(self.world.applied.get("police"), cap, mode)
        self.settings(0, police={"mode": "capped", "max_level": 1})
        self.e.level = 3
        self.world.police(0)
        self.assertTrue(any(c[0] == "clear_wanted" for c in self.e.calls))

    def test_hidden_objects_follow_the_list(self):
        h = lambda n: {"model": f"{n:016x}", "position": {"x": n, "y": 0, "z": 0}, "radius": 1.0}  # noqa: E731
        hides = lambda: [(c[1], struct.unpack_from("<f", c[2])[0]) for c in self.w.calls if c[0] == "call"]  # noqa: E731
        self.settings(0, hidden=[h(1), h(2)])
        self.world.hide(0)
        self.settings(5, hidden=[h(2), h(3)])
        self.world.hide(5)
        self.assertEqual(hides(), [(spawner.MODEL_HIDE, 1.0), (spawner.MODEL_HIDE, 2.0), (spawner.MODEL_UNHIDE, 1.0), (spawner.MODEL_HIDE, 3.0)])
        self.world.release()
        self.assertEqual(hides()[4:], [(spawner.MODEL_UNHIDE, 2.0), (spawner.MODEL_UNHIDE, 3.0)])


class CombatTests(Rig):
    def test_clone_is_armed_once_and_unknown_weapons_become_bare_hands(self):
        c = combat.Combat(self.e, {0x10: 0x99})
        for t in (0, 5, 10):
            c.arm(0x2000, 0x10, t)
        self.assertEqual([x[2] for x in self.e.calls], [combat.GIVE_COLLECTION])
        c.arm(0x2000, 0x777, 20)
        self.assertEqual(self.e.calls[-1][2], combat.SET_CURRENT_WEAPON)
        c.arm(0x2000, 0x777, 30)
        self.assertEqual(len(self.e.calls), 2)

    def test_shots_are_read_without_blocking_and_replayed_at_a_pace(self):
        c = combat.Combat(self.e, {0x10: 0x99})
        self.assertFalse(c.shooting(0))                 # desarmado: nem pergunta
        self.assertEqual(self.e.calls, [])
        c.weapon = 0x10
        self.e.post = lambda *a, **k: (0x500, 0, 0)
        self.assertFalse(c.shooting(1))
        mem = {0x538: struct.pack("<2Q", 1, 0), 0x570: struct.pack("<I", 1)}
        c.g = types.SimpleNamespace(read=lambda a, n: mem[a][:n], ped=lambda: ME, base=BASE)
        self.assertTrue(c.shooting(1.1))
        mem[0x570] = struct.pack("<I", 0)
        self.assertTrue(c.shooting(1.3))                # ainda dentro do tempo do último tiro
        self.assertFalse(c.shooting(2))
        sent = []
        self.e.post = lambda *a, **k: sent.append(a) or (0, 0, 0)
        c.fire(0x2000, (1, 2, 3), 5)
        self.assertEqual(sent, [])                      # clone sem arma não dispara
        c.given[0x2000] = (0x10, 0)
        for t in (5, 5.1, 5.3):
            c.fire(0x2000, (1, 2, 3), t)
        self.assertEqual([x[2] for x in sent], [BASE + combat.SHOOT_AT] * 2)

    def test_table_has_weapons_and_damage_is_bounded(self):
        self.assertGreater(len(combat.load_table()), 20)
        combat.Combat(self.e, {}).hurt(10**9)
        self.assertEqual(struct.unpack_from("<q", self.e.calls[-1][3], 16)[0], 10000)


class NetsimTests(unittest.TestCase):
    def test_order_is_kept_and_delay_applies(self):
        async def run():
            async def echo(r, w):
                while d := await r.read(100):
                    w.write(d)
                w.close()
            up = await asyncio.start_server(echo, "127.0.0.1", 0)
            port = up.sockets[0].getsockname()[1]
            ready = asyncio.get_running_loop().create_future()
            a = netsim.arguments(["--listen", "0", "--to", f"127.0.0.1:{port}", "--delay", "30", "--jitter", "20", "--loss", "20",
                                  "--rto", "40", "--seed", "1"])
            task = asyncio.create_task(netsim.serve(a, ready))
            r, w = await asyncio.open_connection("127.0.0.1", await ready)
            t0 = asyncio.get_running_loop().time()
            for i in range(30):
                w.write(f"{i:03}".encode())
                await asyncio.sleep(0.002)
            got = await r.readexactly(90)
            took = asyncio.get_running_loop().time() - t0
            w.close()
            task.cancel()
            up.close()
            return got, took
        got, took = asyncio.run(run())
        self.assertEqual(got, b"".join(f"{i:03}".encode() for i in range(30)))
        self.assertGreater(took, 0.06)


if __name__ == "__main__":
    unittest.main()
