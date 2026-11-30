"""Carros remotos: criação assíncrona, movimento, troca, saída e assentos, com mundo falso."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from puppet_vehicle import PuppetVehicles  # noqa: E402
from vita_interp import PoseBuffer, _blend_rigid  # noqa: E402

POSE = (10.0, 20.0, 3.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)


class World:
    def __init__(self):
        self.next, self.cars, self.air, self.queue, self.riders = 0x1000, {}, {}, [], {}
        self.moves, self.removed, self.lag, self.specs, self.tasks = [], [], False, [], []

    def all(self):
        return set(self.cars)

    def q(self, a):
        return self.cars[a - 0x20]["id"]

    def id_of(self, h):
        return None if h == 0xBAD else h + 1

    def above(self, pos):
        return pos[0], pos[1], pos[2] + 40

    def request(self, mid, x, y, z, spec=None):
        self.queue.append((mid, (x, y, z)))
        self.specs.append(spec)
        return 1

    def spawn(self):
        for mid, pos in self.queue:
            self.next += 0x100
            self.cars[self.next] = {"id": mid, "pos": pos, "f": (0.0, 1.0, 0.0)}
        self.queue = []

    def find_air(self, mid, x, y, z):
        return {v for v, c in self.cars.items() if c["id"] == mid and math.dist(c["pos"], (x, y, z + 40)) < 3}

    def near(self, mid, pos, radius):
        return [v for v, c in self.cars.items() if c["id"] == mid and math.dist(c["pos"], pos) < radius]

    def matrix(self, v):
        c = self.cars[v]
        return (1, 0, 0), c["f"], (0, 0, 1), c["pos"]

    def post_matrix(self, v, r, f, u, pos, warp):
        self.moves.append((v, pos, warp, r))
        self.cars[v].update(pos=pos, f=f)
        return object()

    def post_cruise(self, ped, v, speed):
        self.tasks.append(round(speed, 1))
        return object()

    def finished(self, _):
        return not self.lag

    def seats(self, v):
        return {s: p for p, (c, s) in self.riders.items() if c == v}

    def vehicle_of(self, ped):
        return self.riders.get(ped)

    def seat(self, ped, car, seat, _):
        self.riders[ped] = (car, seat)
        return True

    def destroy(self, v):
        self.removed.append(v)
        del self.cars[v]
        return True


class Tests(unittest.TestCase):
    def setUp(self):
        self.w, self.log = World(), []
        self.p = PuppetVehicles(self.w, lambda **k: self.log.append(k))

    def up(self, now, pose=POSE, model=5, local=None):
        return self.p.drive("r", model, pose, now, local)

    def test_one_request_then_one_car_placed_once_with_warp(self):
        self.assertEqual([self.up(t / 10) for t in range(10)], [0] * 10)
        self.assertEqual(len(self.w.queue), 1)
        self.w.spawn()
        v = self.up(1.0)
        self.assertTrue(v)
        for t in range(30):
            self.assertEqual(self.up(1.1 + t / 10), v)
        self.assertEqual([m[2] for m in self.w.moves], [True])
        self.assertEqual(self.w.moves[0][3], (1.0, 0.0, 0.0))  # direita = frente x cima
        self.assertEqual(len(self.w.cars), 1)

    def test_moves_without_warp_one_call_per_frame(self):
        self.up(0); self.w.spawn(); self.up(1)
        self.w.lag = True
        for i in range(5):
            self.up(1.1 + i / 10, (10 + i,) + POSE[1:])
        self.assertEqual(len(self.w.moves), 1)
        self.w.lag = False
        self.up(2, (20.0,) + POSE[1:])
        self.assertEqual((self.w.moves[-1][1][0], self.w.moves[-1][2]), (20.0, False))

    def test_parked_car_is_left_to_physics_but_corrected_when_pushed(self):
        self.up(0); self.w.spawn(); v = self.up(1); self.up(2)
        n = len(self.w.moves)
        self.w.cars[v]["pos"] = (10.1, 20.0, 2.95)
        self.up(3)
        self.assertEqual(len(self.w.moves), n)
        self.w.cars[v]["pos"] = (14.0, 20.0, 3.0)
        self.up(4)
        self.assertEqual(len(self.w.moves), n + 1)

    def test_model_change_replaces_empty_car(self):
        self.up(0); self.w.spawn(); v = self.up(1)
        self.assertEqual(self.up(5, model=6), 0)
        self.assertEqual(self.w.removed, [v])
        self.w.spawn()
        self.assertNotIn(self.up(6, model=6), (0, v))

    def test_destroyed_or_reused_car_is_recreated(self):
        self.up(0); self.w.spawn(); v = self.up(1)
        self.w.cars[v]["id"] = 99
        self.assertEqual(self.up(5), 0)
        self.assertEqual(self.w.removed, [])
        self.assertEqual(len(self.w.queue), 1)

    def test_late_car_is_removed_as_stray(self):
        self.up(0)
        self.up(25)
        self.w.spawn()
        self.up(26, (500.0,) + POSE[1:])
        self.assertEqual(len(self.w.removed), 1)

    def test_creation_limit_and_unknown_model(self):
        for i in range(60):
            self.up(i, model=i + 1)
        self.assertLessEqual(len(self.w.queue), 6)
        self.assertEqual(self.p.drive("x", 0xBAD, POSE, 100, None), 0)

    def test_leaving_removes_car_only_if_empty_and_not_local(self):
        self.up(0); self.w.spawn(); v = self.up(1)
        self.p.drop_missing({"r"}, None)
        self.assertEqual(self.w.removed, [])
        self.w.riders["npc"] = (v, 1)
        self.p.drop_missing(set(), None)
        self.assertEqual((self.w.removed, self.p.cars), ([], {}))

    def test_local_driver_takes_the_car(self):
        self.up(0); self.w.spawn(); v = self.up(1)
        n = len(self.w.moves)
        self.assertEqual(self.up(2, (90.0,) + POSE[1:], local=(v, 0)), 0)
        self.assertEqual((len(self.w.moves), self.w.removed), (n, []))

    def test_seat_once_and_never_over_someone_else(self):
        self.up(0); self.w.spawn(); v = self.up(1)
        for t in range(5):
            self.p.seat("r", "ped", v, 0, 1 + t)
        self.assertEqual(len([x for x in self.log if x["kind"] == "vehicle_seat"]), 1)
        self.p.seat("q", "outro", v, 0, 9)
        self.assertNotIn("outro", self.w.riders)

    def test_passenger_uses_another_seat_when_taken_and_stays(self):
        self.up(0); self.w.spawn(); v = self.up(1)
        self.w.riders["npc"] = (v, 1)
        for t in range(4):
            self.p.seat("r", "ped", v, 1, 1 + 2 * t)
        self.assertEqual(self.w.riders["ped"], (v, 2))
        self.assertEqual(len([x for x in self.log if x["kind"] == "vehicle_seat"]), 1)
        self.assertEqual(self.p.free_seats(v), [3])

    def test_driver_seat_never_falls_back(self):
        self.up(0); self.w.spawn(); v = self.up(1)
        self.w.riders["npc"] = (v, 0)
        self.p.seat("r", "ped", v, 0, 1)
        self.assertNotIn("ped", self.w.riders)

    def parked(self):
        self.w.cars[0x9000] = {"id": 6, "pos": (10.5, 20.0, 3.0), "f": (0.0, 1.0, 0.0)}
        return 0x9000

    def test_adopts_car_the_clone_is_already_driving(self):
        v = self.parked()
        self.w.riders["ped"] = (v, 0)
        self.assertEqual(self.p.drive("r", 5, POSE, 0, None, "ped"), v)
        self.assertEqual(self.w.queue, [])

    def test_adopts_car_left_by_local_player(self):
        v = self.parked()
        self.assertEqual(self.p.drive("r", 5, POSE, 0, None, "ped"), v)
        self.assertEqual((self.w.queue, [m[2] for m in self.w.moves]), ([], [False]))
        self.p.drop_missing(set(), None)
        self.assertEqual(self.w.removed, [])

    def test_does_not_adopt_car_with_another_driver_or_local_driver(self):
        v = self.parked()
        self.w.riders["npc"] = (v, 0)
        self.assertEqual(self.p.drive("r", 5, POSE, 0, None, "ped"), 0)
        self.w.riders.clear()
        self.assertEqual(self.p.drive("q", 5, POSE, 5, (v, 0), "ped2"), 0)
        self.assertEqual(len(self.w.queue), 2)

    def test_handover_when_owner_is_on_foot(self):
        self.up(0); self.w.spawn(); v = self.up(1)
        self.p.handover("r", (v, 1))
        self.assertEqual(self.p.car_of("r"), v)
        self.p.handover("r", (v, 0))
        self.assertEqual((self.p.car_of("r"), self.w.removed), (0, []))

    def test_spec_goes_with_the_request(self):
        self.p.drive("r", 5, POSE, 0, None, "ped", list(range(10)))
        self.assertEqual(self.w.specs, [list(range(10))])

    def test_cruise_follows_speed_without_flooding_and_stops(self):
        self.up(0); self.w.spawn(); v = self.up(1)
        self.w.riders["ped"] = (v, 0)
        x = 10.0
        for i in range(100):
            x += 0.5 if 20 <= i < 60 else 0.0
            self.p.drive("r", 5, (x,) + POSE[1:], 2 + i / 10, None, "ped")
        self.assertEqual((self.w.tasks[0], self.w.tasks[-1]), (0.0, 0.0))
        self.assertTrue(any(4.0 <= t <= 5.5 for t in self.w.tasks))
        self.assertLessEqual(len(self.w.tasks), 6)

    def test_no_driving_task_for_a_clone_outside_the_car(self):
        self.up(0); self.w.spawn(); self.up(1)
        for i in range(30):
            self.p.drive("r", 5, (10.0 + i,) + POSE[1:], 2 + i / 10, None, "ped")
        self.assertEqual(self.w.tasks, [])

    def test_nearest_driven_car_in_range(self):
        self.up(0); self.w.spawn(); v = self.up(1)
        self.assertEqual(self.p.nearest_driven((12, 20, 3), ["r"]), v)
        self.assertEqual(self.p.nearest_driven((30, 20, 3), ["r"]), 0)
        self.assertEqual(self.p.nearest_driven((12, 20, 3), []), 0)

    def test_rigid_interpolation_keeps_unit_orthogonal_axes(self):
        b = PoseBuffer(delay=0, snap_distance=40, blend=_blend_rigid)
        b.push(1, POSE, 0.0)
        b.push(2, (12.0, 20.0, 3.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0), 1.0)
        p = b.sample(0.5)
        self.assertAlmostEqual(p[0], 11.0)
        self.assertAlmostEqual(math.hypot(*p[3:6]), 1.0)
        self.assertAlmostEqual(sum(p[3 + i] * p[6 + i] for i in range(3)), 0.0)


if __name__ == "__main__":
    unittest.main()
