import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from puppet_ctl import PuppetController, engine_heading  # noqa: E402


class Sim:
    """Ped simulado que obedece às ações."""

    def __init__(self, pos=(50.0, 50.0, 0.0)):
        self.c, self.pos, self.h, self.goal, self.v, self.log = PuppetController(), list(pos), 0.0, None, 0.0, []

    def step(self, now, target, dt=0.1):
        for a in self.c.step(now, target, self.pos, self.h):
            self.log.append((round(now, 2),) + a)
            if a[0] == "place":
                self.pos = list(a[1:4])
            elif a[0] == "go":
                self.goal, self.v = a[1:3], {1.0: 1.4, 2.0: 3.5, 3.0: 6.0}[a[4]]
            elif a[0] == "stand":
                self.goal = None
            elif a[0] == "heading":
                self.h = -math.degrees(a[1])
        if self.goal:
            dx, dy = self.goal[0] - self.pos[0], self.goal[1] - self.pos[1]
            d = math.hypot(dx, dy)
            s = min(d, self.v * dt)
            if d:
                self.pos[0] += dx / d * s
                self.pos[1] += dy / d * s

    def kinds(self):
        return [a[1] for a in self.log]


class ControllerTests(unittest.TestCase):
    def test_first_step_places_and_then_stands_quietly(self):
        s = Sim()
        for i in range(60):
            s.step(i * 0.1, (0.0, 0.0, 0.0, 90.0))
        self.assertEqual(s.kinds(), ["place", "heading", "stand"])
        self.assertAlmostEqual(s.h, 90.0, places=3)

    def test_walking_uses_task_not_teleport(self):
        s = Sim()
        for i in range(150):
            t = i * 0.1
            s.step(t, (max(0.0, t - 2) * 1.4, 0.0, 0.0, 90.0))
            if t > 5:
                self.assertLess(abs(s.pos[0] - max(0.0, t - 2) * 1.4), 1.6)
        self.assertEqual(s.kinds().count("place"), 1)
        self.assertLess(s.kinds().count("go"), 25)

    def test_stops_near_target(self):
        s = Sim()
        for i in range(160):
            s.step(i * 0.1, (min(8.0, max(0.0, i * 0.1 - 2) * 1.4), 0.0, 0.0, 90.0))
        self.assertLess(math.dist(s.pos[:2], (8.0, 0.0)), 0.4)
        self.assertEqual(s.kinds()[-1] in ("stand", "heading"), True)

    def test_running_gait_and_turn(self):
        s = Sim()
        for i in range(60):
            s.step(i * 0.1, (i * 0.35, 0.0, 0.0, 90.0))
        for i in range(30):
            s.step(6 + i * 0.1, (59 * 0.35, i * 0.35, 0.0, 0.0))
        go = [a for a in s.log if a[1] == "go"]
        self.assertTrue(any(a[5] >= 2.0 for a in go))
        self.assertGreater(go[-1][3], 10.0)

    def test_remote_teleport_snaps(self):
        s = Sim()
        for i in range(30):
            s.step(i * 0.1, (0.0, 0.0, 0.0, 0.0))
        for i in range(30):
            s.step(3 + i * 0.1, (500.0, 0.0, 0.0, 0.0))
        self.assertEqual(s.kinds().count("place"), 2)
        self.assertNotIn("go", s.kinds())

    def test_engine_heading(self):
        self.assertAlmostEqual(engine_heading(90), -math.pi / 2)
        self.assertAlmostEqual(engine_heading(-170), math.radians(170))


if __name__ == "__main__":
    unittest.main()
