import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from vita_interp import PoseBuffer


class InterpolationTests(unittest.TestCase):
    def test_delay_and_shortest_heading_arc(self):
        b = PoseBuffer(delay=0.1)
        b.push(1, (0, 0, 0, 170), 0.0)
        b.push(2, (10, 0, 0, -170), 0.2)
        self.assertEqual(b.sample(0.2), (5, 0, 0, -180))

    def test_extrapolation_is_limited(self):
        b = PoseBuffer(delay=0, max_extrapolation=0.1)
        b.push(1, (0, 0, 0, 0), 0)
        b.push(2, (1, 0, 0, 0), 0.1)
        self.assertAlmostEqual(b.sample(5)[0], 2)

    def test_three_samples_use_the_interval_around_target(self):
        b = PoseBuffer(delay=0, snap_distance=50)
        b.push(1, (0, 0, 0, 0), 0)
        b.push(2, (10, 0, 0, 0), 0.1)
        b.push(3, (20, 0, 0, 0), 0.2)
        self.assertAlmostEqual(b.sample(0.05)[0], 5)
        self.assertAlmostEqual(b.sample(0.15)[0], 15)

    def test_large_jump_snaps_and_old_sequence_is_ignored(self):
        b = PoseBuffer(delay=0)
        b.push(4, (0, 0, 0, 0), 0)
        b.push(5, (100, 0, 0, 0), 0.1)
        self.assertEqual(b.sample(0.1)[0], 100)
        self.assertFalse(b.push(3, (1, 0, 0, 0), 0.2))
        self.assertEqual(b.sample(0.2)[0], 100)


if __name__ == "__main__":
    unittest.main()
