"""Decide o que a marionete deve fazer para seguir a pose remota (sem acessar o jogo).

O movimento é da própria engine: GO_STRAIGHT anda/corre com animação, STAND_STILL
segura parado, SET_ENTITY_HEADING alinha e SetPosition só corrige desvios grandes.
Heading de rede em graus, horário a partir do norte; da engine, radianos anti-horários.
"""
from __future__ import annotations

import math
from collections import deque

SNAP, SNAP_Z, NEAR, WINDOW = 4.0, 1.5, 0.35, 0.6
MOVING, WALK_MAX, RUN_MAX = 0.25, 2.4, 4.8


def engine_heading(deg: float) -> float:
    return -math.remainder(math.radians(deg), 2 * math.pi)


def gait(speed: float) -> float:
    return 1.0 if speed < WALK_MAX else 2.0 if speed < RUN_MAX else 3.0


class PuppetController:
    def __init__(self):
        self.hist = deque()
        self.state = None          # None | go | settle | stand
        self.issued_at = -1e9
        self.dir = 0.0
        self.mbr = 0.0
        self.goal = None
        self.stopped_at = None
        self.heading_at = -1e9
        self.snap_at = -1e9

    def velocity(self, now, target):
        self.hist.append((now, target))
        while len(self.hist) > 2 and now - self.hist[1][0] >= WINDOW:
            self.hist.popleft()
        t0, p0 = self.hist[0]
        dt = now - t0
        if dt < 0.2:
            return 0.0, 0.0
        vx, vy = (target[0] - p0[0]) / dt, (target[1] - p0[1]) / dt
        if math.hypot(vx, vy) * dt > SNAP * 2 + 12 * dt:  # respawn/teleporte remoto
            self.hist.clear()
            self.hist.append((now, target))
            return 0.0, 0.0
        return vx, vy

    def step(self, now, target, pos, heading_deg):
        """target=(x,y,z,h) remoto; pos/heading_deg da marionete. Devolve lista de ações."""
        out = []
        vx, vy = self.velocity(now, target)
        speed = math.hypot(vx, vy)
        x, y, z, h = target
        err = math.hypot(x - pos[0], y - pos[1])
        moving = speed > MOVING
        if (err > SNAP or abs(z - pos[2]) > SNAP_Z or self.state is None) and now - self.snap_at > 0.7:
            out.append(("place", x, y, z, True))
            out.append(("heading", engine_heading(h)))
            self.snap_at = self.heading_at = now
            self.state = "snap"
            return out
        if self.state == "snap" and err > NEAR and now - self.snap_at < 0.5:
            return out  # SetPosition ainda na fila do jogo
        if moving:
            self.stopped_at = None
            ang = math.atan2(vy, vx)
            lag = ((x - pos[0]) * vx + (y - pos[1]) * vy) / speed
            mbr = gait(speed)
            if lag > 0.6:
                mbr = 3.0 if lag > 1.8 else min(3.0, mbr + 1.0)
            turned = abs(math.remainder(ang - self.dir, 2 * math.pi)) > 0.25
            if self.state != "go" or turned or mbr != self.mbr or now - self.issued_at > 1.2:
                if now - self.issued_at > 0.25:
                    lead = max(3.0, speed * 1.5)
                    out.append(("go", x + vx / speed * lead, y + vy / speed * lead, z, mbr, 40000.0))
                    self.state, self.issued_at, self.dir, self.mbr = "go", now, ang, mbr
            return out
        if self.stopped_at is None:
            self.stopped_at = now
        if err > NEAR:
            if now - self.stopped_at > 2.5:
                if now - self.snap_at > 0.7:
                    out.append(("place", x, y, z, False))
                    self.snap_at, self.state = now, "snap"
            elif self.state != "settle" or math.dist(self.goal, (x, y)) > 0.3:
                out.append(("go", x, y, z, 1.0, engine_heading(h)))
                self.state, self.issued_at, self.goal = "settle", now, (x, y)
            return out
        if self.state != "stand" or now - self.issued_at > 10.0:
            out.append(("stand",))
            self.state, self.issued_at = "stand", now
        if abs(math.remainder(h - heading_deg, 360.0)) > 15.0 and now - self.heading_at > 1.0:
            out.append(("heading", engine_heading(h)))
            self.heading_at = now
        return out
