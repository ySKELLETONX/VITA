"""Carros dos jogadores remotos: um por motorista, do mesmo modelo, movido por SetMatrix.

Não bloqueia: a criação é um pedido assíncrono acompanhado a cada volta do laço da ponte.
O carro fica onde está quando o motorista sai a pé e é removido quando ele deixa a sala ou
troca de modelo. Um carro que o jogador local passa a dirigir deixa de ser controlado.
"""
from __future__ import annotations

import math

MOVE, TURN = 0.05, 0.02            # abaixo disso o carro parado fica com a física do jogo
HOLD, HOLD_TURN = 0.2, 0.05        # tolerância quando o remoto está parado
PENDING_MAX, RETRY, PER_MINUTE = 20.0, 2.0, 6
PASSENGER_SEATS, BOARD_RANGE, ADOPT_RANGE = (1, 2, 3), 6.0, 3.0
SPEED_WINDOW, STOPPED = 0.8, 0.4


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def angle(a, b):
    return math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)))))


class PuppetVehicles:
    def __init__(self, vehicles, log):
        self.v, self.log = vehicles, log
        self.cars: dict[str, dict] = {}      # rid -> {veh, arch, model, target, ticket}
        self.pending: dict[str, dict] = {}   # rid -> {model, pos, old, at}
        self.strays: list[dict] = []         # pedidos vencidos: se o carro surgir no ar, remove
        self.requests: list[float] = []
        self.next_try = 0.0
        self.seated: dict[str, float] = {}

    def status(self):
        return {k: {"veh": hex(c["veh"]), "model": f"{c['model']:016x}"} for k, c in self.cars.items()}

    def alive(self, c) -> bool:
        return c["veh"] in self.v.all() and self.v.q(c["veh"] + 0x20) == c["arch"]

    def car_of(self, rid):
        c = self.cars.get(rid)
        return c["veh"] if c and self.alive(c) else 0

    # ---- ciclo de vida -----------------------------------------------------
    def drop(self, rid, local):
        """Esquece o carro; remove do mundo se estiver vazio."""
        self.seated.pop(rid, None)
        p = self.pending.pop(rid, None)
        if p:
            self.strays.append(p)
        c = self.cars.pop(rid, None)
        if c is None:
            return
        removed = None
        if c["own"] and self.alive(c) and not (local and local[0] == c["veh"]) and not self.v.seats(c["veh"]):
            removed = self.v.destroy(c["veh"])
        self.log(kind="vehicle_released", player=rid, veh=hex(c["veh"]), removed=removed)

    def drop_missing(self, present, local):
        for rid in set(self.cars) | set(self.pending):
            if rid not in present:
                self.drop(rid, local)

    def sweep(self, now):
        for s in list(self.strays):
            for veh in self.v.find_air(s["id"], *s["pos"]) - s["old"]:
                self.log(kind="vehicle_stray_removed", veh=hex(veh), ok=self.v.destroy(veh))
                if s in self.strays:
                    self.strays.remove(s)
            if now - s["at"] > 120 and s in self.strays:
                self.strays.remove(s)

    def handover(self, rid, local):
        """O dono está a pé e o jogador local ao volante: o carro passa a ser dele."""
        c = self.cars.get(rid)
        if c and local and local == (c["veh"], 0):
            del self.cars[rid]
            self.log(kind="vehicle_taken", player=rid, veh=hex(c["veh"]))

    def adopt(self, rid, mid, model, pose, ped, local):
        """Carro igual que já está no lugar, sem outro motorista (ex.: o que o jogador local deixou)."""
        used = {c["veh"] for c in self.cars.values()}
        for veh in self.v.near(mid, pose[:3], ADOPT_RANGE):
            if veh in used or (local and local == (veh, 0)) or self.v.seats(veh).get(0) not in (None, ped):
                continue
            c = self.cars[rid] = {"veh": veh, "arch": self.v.q(veh + 0x20), "model": model, "target": None,
                                  "ticket": None, "warp": False, "own": False}
            self.log(kind="vehicle_adopted", player=rid, veh=hex(veh), model=f"{model:016x}")
            return c
        return None

    def obtain(self, rid, model, pose, now, local=None, ped=None, spec=None):
        """Carro do motorista remoto; 0 enquanto não existe."""
        c = self.cars.get(rid)
        if c:
            if c["model"] == model and self.alive(c):
                return c
            self.drop(rid, None)
        p = self.pending.get(rid)
        if p:
            new = self.v.find_air(p["id"], *p["pos"]) - p["old"] if p["model"] == model else set()
            if new:
                veh = new.pop()
                del self.pending[rid]
                c = self.cars[rid] = {"veh": veh, "arch": self.v.q(veh + 0x20), "model": model, "target": None,
                                      "ticket": None, "warp": True, "own": True}
                self.log(kind="vehicle_assigned", player=rid, veh=hex(veh), model=f"{model:016x}", after_s=round(now - p["at"], 2))
                return c
            if p["model"] != model or now - p["at"] > PENDING_MAX:
                self.strays.append(self.pending.pop(rid))
                self.log(kind="vehicle_create_timeout", player=rid, model=f"{p['model']:016x}")
            return None
        self.requests = [t for t in self.requests if now - t < 60]
        if now < self.next_try or len(self.requests) >= PER_MINUTE:
            return None
        self.next_try = now + RETRY
        mid = self.v.id_of(model)
        if mid is None:
            self.log(kind="vehicle_unknown_model", player=rid, model=f"{model:016x}")
            self.next_try = now + 10
            return None
        c = self.adopt(rid, mid, model, pose, ped, local)
        if c:
            return c
        self.requests.append(now)
        pos = tuple(pose[:3])
        old = self.v.find_air(mid, *pos)
        if self.v.request(mid, *self.v.above(pos), spec=spec) is not None:
            self.pending[rid] = {"model": model, "id": mid, "pos": pos, "old": old, "at": now}
        return None

    # ---- por volta do laço -------------------------------------------------
    def cruise(self, c, ped, pose, now):
        """Tarefa de dirigir na velocidade do remoto (0 = parado), reemitida só quando muda."""
        hist = c.setdefault("hist", [])
        hist.append((now, pose[:3]))
        while len(hist) > 2 and now - hist[1][0] >= SPEED_WINDOW:
            hist.pop(0)
        dt = now - hist[0][0]
        if dt < 0.3 or self.v.vehicle_of(ped) != (c["veh"], 0):
            return
        speed = math.dist(hist[0][1], pose[:3]) / dt
        speed = 0.0 if speed < STOPPED else max(2.0, min(60.0, speed))
        was, at = c.get("cruise", (None, -1e9))
        changed = was is None or (was == 0) != (speed == 0) or abs(speed - was) > 0.4 * max(was, 2.0)
        if changed and now - at > 1.0 and self.v.post_cruise(ped, c["veh"], speed) is not None:
            c["cruise"] = (speed, now)

    def drive(self, rid, model, pose, now, local, ped=None, spec=None):
        """Cria/move o carro para a pose remota; devolve o carro (0 se ainda não há)."""
        self.sweep(now)
        c = self.obtain(rid, model, pose, now, local, ped, spec)
        if c is None:
            return 0
        if local and local == (c["veh"], 0):
            self.cars.pop(rid)  # o jogador local assumiu o volante: o carro é dele
            self.log(kind="vehicle_taken", player=rid, veh=hex(c["veh"]))
            return 0
        if ped is not None:
            self.cruise(c, ped, pose, now)
        pos, f, u = pose[:3], pose[3:6], pose[6:9]
        t = c["target"]
        still = t is not None and math.dist(t[:3], pos) < MOVE and angle(t[3:6], f) < TURN
        c["target"] = pose
        if c["ticket"] is not None and not self.v.finished(c["ticket"]):
            return c["veh"]  # um SetMatrix por quadro
        _, cf, _, cp = self.v.matrix(c["veh"])
        if still and not c["warp"] and math.dist(cp, pos) < HOLD and angle(cf, f) < HOLD_TURN:
            return c["veh"]
        c["ticket"] = self.v.post_matrix(c["veh"], cross(f, u), f, u, pos, c["warp"])
        c["warp"] = False
        return c["veh"]

    def free_seats(self, car):
        """Assentos de passageiro vagos (o jogo recusa os que o modelo não tem)."""
        taken = self.v.seats(car)
        return [s for s in PASSENGER_SEATS if s not in taken]

    def nearest_driven(self, pos, driving):
        """Carro mais próximo conduzido por um dos jogadores `driving`; 0 se longe."""
        best = (BOARD_RANGE, 0)
        for rid in driving:
            car = self.car_of(rid)
            if car:
                best = min(best, (math.dist(self.v.matrix(car)[3], pos), car))
        return best[1]

    def seat(self, rid, ped, car, seat, now):
        at = self.v.vehicle_of(ped)
        if at == (car, seat) or now - self.seated.get(rid, -1e9) < 1.0:
            return
        if self.v.seats(car).get(seat) not in (None, ped):  # ocupado neste jogo
            others = self.free_seats(car) if seat > 0 and (not at or at[0] != car) else []
            if not others:
                return
            seat = others[0]
        self.seated[rid] = now
        self.log(kind="vehicle_seat", player=rid, seat=seat, ok=self.v.seat(ped, car, seat, 1.0))
