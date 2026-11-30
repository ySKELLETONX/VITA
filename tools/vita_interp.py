"""Interpolação temporal de poses recebidas pelo protocolo v5."""
from __future__ import annotations

import math
from collections import deque


def _blend(a, b, fraction):
    delta = (b[3] - a[3] + 180.0) % 360.0 - 180.0
    return tuple(a[i] + (b[i] - a[i]) * fraction for i in range(3)) + (
        (a[3] + delta * fraction + 180.0) % 360.0 - 180.0,
    )


def _unit(v):
    n = math.hypot(*v)
    return tuple(c / n for c in v) if n > 1e-6 else (0.0, 0.0, 1.0)


def _blend_rigid(a, b, fraction):
    """Posição linear; frente/cima normalizadas e ortogonais."""
    v = [a[i] + (b[i] - a[i]) * fraction for i in range(9)]
    f = _unit(v[3:6])
    d = sum(f[i] * v[6 + i] for i in range(3))
    u = _unit([v[6 + i] - d * f[i] for i in range(3)])
    return (*v[:3], *f, *u)


class PoseBuffer:
    def __init__(self, delay=0.1, max_extrapolation=0.1, snap_distance=15.0, blend=_blend):
        self.blend = blend
        self.delay = delay
        self.max_extrapolation = max_extrapolation
        self.snap_distance = snap_distance
        self.samples = deque(maxlen=8)
        self.last_seq = -1

    def push(self, seq, pose, received_at):
        if seq <= self.last_seq:
            return False
        self.last_seq = seq
        if self.samples and math.dist(self.samples[-1][1][:3], pose[:3]) > self.snap_distance:
            self.samples.clear()
        self.samples.append((received_at, tuple(pose)))
        return True

    def sample(self, now):
        if not self.samples:
            return None
        target = now - self.delay
        while len(self.samples) > 2 and self.samples[1][0] <= target:
            self.samples.popleft()
        if len(self.samples) == 1 or target <= self.samples[0][0]:
            return self.samples[0][1]
        (ta, a), (tb, b) = self.samples[0], self.samples[1]
        if tb <= ta:
            return b
        fraction = (min(target, tb + self.max_extrapolation) - ta) / (tb - ta)
        return self.blend(a, b, fraction)
