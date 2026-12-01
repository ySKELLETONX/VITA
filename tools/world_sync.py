"""Aplica no jogo o mundo da sala (protocolo v8): ajustes e entidades do servidor.

WorldSync: hora, clima, vento, densidade, polícia, objetos ocultos e limpeza de área.
EntitySync: cria NPCs, veículos e objetos do servidor, segue os que outro cliente simula e simula
os que o servidor atribuiu a este. Com tráfego compartilhado, o anfitrião oferece os próprios carros.
Nenhum dos dois bloqueia esperando o quadro; as chamadas passam pela fila do Teleporter.
"""
from __future__ import annotations

import math
import random
import struct
import time

from puppet_ctl import PuppetController, engine_heading
from puppet_vehicle import cross
from spawner import (FREEZE, IS_MODEL_A_PED, IS_MODEL_A_VEHICLE, MODEL_HIDE, MODEL_UNHIDE, SET_COLLISION,
                     SET_VISIBLE, heading_of, rotation_rows, rows_rotation)
from vita_interp import PoseBuffer, _blend_rigid

AMBIENT_TYPES = (3, 4, 5)          # tipo de população (+0xe8, bits 18-21): cenário e ambiente do jogo
TRACK_RADIUS, MAX_TRACKED = 300.0, 48
CREATE_TIMEOUT, RETRY = 20.0, 5.0
STATE_PERIOD, STATE_IDLE, STATES_PER_MESSAGE = 0.1, 1.0, 12
AMBIENT_RADIUS, AMBIENT_DROP, MAX_AMBIENT = 150.0, 260.0, 24
SWEEP_BUDGET, SWEEP_PERIOD = 10, 0.1
FLEE_DISTANCE = 60.0


def population(g, ent) -> int:
    return (struct.unpack("<I", g.read(ent + 0xE8, 4))[0] >> 18) & 15


class WorldSync:
    def __init__(self, world, engine, vehicles, log, keep=lambda: set()):
        """world: WorldEngine; keep(): entidades que a varredura não pode remover."""
        self.w, self.e, self.v, self.log, self.keep = world, engine, vehicles, log, keep
        self.g = engine.p.g
        self.settings: dict = {}
        self.host = False
        self.received = 0.0
        self.applied: dict = {}
        self.hidden: list = []
        self.clear_jobs: list = []
        self.swept_at = 0.0
        self.emptied: set[int] = set()
        self.next: dict[str, float] = {}

    # ---- rede --------------------------------------------------------------
    def update(self, settings, host, now):
        self.settings, self.host, self.received = settings, host, now
        self.applied.pop("weather", None)
        self.next.clear()
        self.log(kind="world", settings={k: v for k, v in settings.items() if v is not None}, ambient_host=host)

    def clear(self, position, radius, kinds, now):
        self.clear_jobs.append({"pos": (position["x"], position["y"], position["z"]), "radius": radius,
                                "kinds": set(kinds), "until": now + 5.0})

    # ---- por volta (4 Hz) --------------------------------------------------
    def due(self, key, now, period):
        if now < self.next.get(key, 0.0):
            return False
        self.next[key] = now + period
        return True

    def step(self, now):
        self.time(now)
        self.weather(now)
        self.wind(now)
        self.density(now)
        self.police(now)
        self.hide(now)

    def sweep_step(self, now):
        if now - self.swept_at >= SWEEP_PERIOD:
            self.swept_at = now
            self.sweep(now)

    def seconds(self, now):
        t = self.settings.get("time")
        if t is None:
            return None
        return (t["seconds"] + (0.0 if t["frozen"] else (now - self.received) * t["scale"])) % 86400.0

    def time(self, now):
        s = self.seconds(now)
        if s is None:
            if self.applied.pop("time", None):
                self.w.pause_clock(False)
            return
        if not self.due("time", now, 1.0):
            return
        if not self.applied.get("time") or not self.w.clock_paused():
            self.w.pause_clock(True)               # quem avança o relógio é o servidor
            self.applied["time"] = True
        want = (int(s // 3600), int(s % 3600 // 60), int(s % 60))
        h, m, sec = self.w.clock()
        off = abs((h * 3600 + m * 60 + sec) - int(s))
        if min(off, 86400 - off) >= 5:
            self.w.set_clock(*want)

    def weather(self, now):
        w = self.settings.get("weather")
        if w is None:
            if self.applied.pop("weather_on", None):
                self.w.release_weather()
            return
        if not self.due("weather", now, 2.0):
            return
        kind = int(w["type"], 16)
        left = (w["transition_ms"] - w["elapsed_ms"]) / 1000 - (now - self.received)
        done = self.applied.get("weather")
        if left > 2.0:
            if done != (kind, "transition") and self.w.set_weather(kind, left):
                self.applied["weather"] = (kind, "transition")
        elif done != (kind, "fixed") or self.w.weather()[1] != self.w.resolve_weather(kind):
            if self.w.set_weather(kind):           # também repõe se o jogo ou uma missão trocar
                self.applied["weather"] = (kind, "fixed")
        self.applied["weather_on"] = True

    def wind(self, now):
        w = self.settings.get("wind")
        if w is None:
            if self.applied.pop("wind", None):
                self.w.release_wind()
        elif self.applied.get("wind") != w or self.due("wind", now, 2.0):  # o clima ativo pode ter mudado
            if self.w.set_wind(w["speed"], w["direction"]):
                self.applied["wind"] = w

    def traffic_off(self) -> bool:
        t = self.settings.get("traffic")
        return t is not None and (not t["enabled"] or t["density"] == 0 or (t["shared"] and not self.host))

    def density(self, now):
        t, p = self.settings.get("traffic"), self.settings.get("pedestrians")
        out = {}
        if t is not None:
            out["vehicles"] = 0.0 if self.traffic_off() else t["density"]
            # Com tráfego compartilhado não há carros estacionados: cada jogo criaria os seus.
            out["parked"] = 0.0 if not t["enabled"] or t["shared"] else t["parked"]
        if p is not None:
            out["peds"] = out["ambient"] = p["density"]
            out["scenario"] = p["scenario"]
        if out != self.applied.get("density", {}) or (out and self.due("density", now, 5.0)):
            self.w.set_density(out)
            self.applied["density"] = out

    def police(self, now):
        p = self.settings.get("police")
        cap = None if p is None or p["mode"] == "game" else 0 if p["mode"] == "off" else min(p["max_level"], 5)
        if p is not None and p["mode"] == "capped" and p["max_level"] >= 6:
            cap = None
        if cap != self.applied.get("police") and self.w.cap_wanted(cap):
            self.applied["police"] = cap
        if cap is not None and self.due("police", now, 1.0):
            level = self.e.wanted_level(self.e.p.ped())
            if level is not None and level > cap:
                self.e.clear_wanted(self.e.p.ped(), 0.0)

    def hide(self, now):
        want = self.settings.get("hidden") or []
        if want == self.hidden or not self.due("hidden", now, 0.5):
            return
        for h in [h for h in self.hidden if h not in want]:
            if self.model_hide(MODEL_UNHIDE, h):
                self.hidden.remove(h)
        for h in [h for h in want if h not in self.hidden]:
            if self.model_hide(MODEL_HIDE, h):
                self.hidden.append(h)
        if all(h in self.hidden for h in want) and len(want) == len(self.hidden):
            self.hidden = list(want)

    def model_hide(self, native, h):
        p = h["position"]
        a = struct.pack("<3fIfIQqq", p["x"], p["y"], p["z"], 0, h["radius"], 0, int(h["model"], 16), 0, 0)
        return self.w.call(native, a, 6 if native == MODEL_HIDE else 5)

    # ---- remoção de entidades do jogo ----------------------------------------
    def wanted_gone(self, now):
        """(peds?, veículos?, pos, raio) das remoções em vigor."""
        jobs = []
        p = self.settings.get("pedestrians")
        if self.traffic_off():
            jobs.append((False, True, None, 0.0))
        if p is not None and p["density"] == 0:
            jobs.append((True, False, None, 0.0))
        self.clear_jobs = [j for j in self.clear_jobs if now < j["until"]]
        jobs += [("pedestrians" in j["kinds"], "vehicles" in j["kinds"], j["pos"], j["radius"]) for j in self.clear_jobs]
        return jobs

    def sweep(self, now):
        jobs = self.wanted_gone(now)
        if not jobs:
            self.emptied.clear()
            return 0
        me = self.g.ped()
        mine = self.v.vehicle_of(me)
        keep = {me, *(self.keep()), *([mine[0]] if mine else [])}
        n = 0

        def match(ent, ped):
            for peds, vehicles, pos, radius in jobs:
                if (peds if ped else vehicles) and (pos is None or math.dist(self.g.ped_pos(ent)[1], pos) <= radius):
                    return True
            return False

        # Vazios primeiro: o jogo repõe o ocupante em segundos. Ordem aleatória, senão os que
        # renascem gastariam o orçamento de todas as voltas.
        cars = [(c in self.emptied, random.random(), c) for c in self.v.all()]
        for _, _, car in sorted(cars, reverse=True):
            if n >= SWEEP_BUDGET:
                return n
            try:
                if car in keep or population(self.g, car) not in AMBIENT_TYPES or not match(car, False):
                    continue
                riders = self.v.seats(car)
                if any(r in keep or population(self.g, r) not in AMBIENT_TYPES for r in riders.values()):
                    continue
                for r in riders.values():          # o carro só sai vazio
                    self.e.helpers()
                    n += self.e.post(r, 1, self.e.destroy_at, bytes(16) + struct.pack("<Q", r), 0, 3) is not None
                    self.emptied.add(car)
                if not riders:
                    self.emptied.discard(car)
                    self.v.helpers()
                    n += self.e.post(car, 1, self.v.code + 0x600, bytes(16) + struct.pack("<Q", car), 0, 3) is not None
            except OSError:
                continue
        for ped in random.sample(list(self.g.peds()), len(self.g.peds())):
            if n >= SWEEP_BUDGET:
                return n
            try:
                if ped in keep or population(self.g, ped) not in AMBIENT_TYPES or not match(ped, True):
                    continue
                if self.v.vehicle_of(ped):         # ocupante sai com o carro, senão o carro fica sem motorista
                    continue
                self.e.helpers()
                n += self.e.post(ped, 1, self.e.destroy_at, bytes(16) + struct.pack("<Q", ped), 0, 3) is not None
            except OSError:
                continue
        return n

    def release(self):
        """Devolve tudo ao jogo (fim da sessão)."""
        now = time.monotonic()
        self.settings = {}
        self.next.clear()
        self.clear_jobs.clear()
        for f in (self.time, self.weather, self.wind, self.density, self.police, self.hide):
            try:
                f(now)
            except (OSError, RuntimeError) as e:
                self.log(kind="world_release_error", error=str(e))


class Local:
    """Cópia local de uma entidade do servidor."""

    def __init__(self, record):
        self.record = record
        self.ent = self.arch = 0
        self.ticket = None                  # pedido de criação
        self.retry = 0.0
        self.buffer = PoseBuffer(snap_distance=40.0, blend=_blend_rigid)
        self.seq = 0
        self.epoch = -1                     # época em que a posse/posição foi aplicada
        self.task = None                    # task_id já emitida
        self.task_at = 0.0
        self.done = 0
        self.controller = PuppetController()
        self.matrix_ticket = None
        self.flags: dict = {}
        self.full_health = 0
        self.health_at = 0.0
        self.sent = (None, 0.0)
        self.driver = 0
        self.driver_ticket = None
        self.ours = True                    # criada por nós (False: carro do próprio jogo, oferecido)


class EntitySync:
    def __init__(self, engine, vehicles, spawner, world, log, send, local_id, players=lambda: {}):
        """send(dict): mensagem ao servidor; players(): {id: (x, y, z)} dos jogadores da sala."""
        self.e, self.v, self.s, self.w, self.log, self.send = engine, vehicles, spawner, world, log, send
        self.g = engine.p.g
        self.me, self.players = local_id, players
        self.items: dict[int, Local] = {}
        self.offers: dict[str, dict] = {}   # chave -> {ent, arch, id}
        self.offered_at = self.stated_at = 0.0
        self.dead_ids: set[int] = set()

    # ---- rede --------------------------------------------------------------
    def receive(self, m, now):
        for r in m["upsert"]:
            i = self.items.get(r["id"])
            if i is None:
                i = self.items[r["id"]] = Local(r)
                for k, o in self.offers.items():
                    if o.get("id") == r["id"]:
                        self.bind(i, o)
            was = i.record
            i.record = r
            if was["dead"] and not r["dead"]:
                self.discard(i)             # voltou à vida: cópia nova
            if was["owner"] != r["owner"]:
                i.task, i.controller = None, PuppetController()
            self.push(i, r, now)
        for r in m["state"]:
            i = self.items.get(r["id"])
            if i:
                i.record.update(position=r["position"], rotation=r["rotation"], velocity=r["velocity"])
                self.push(i, r, now)
        for entity in m["remove"]:
            i = self.items.pop(entity, None)
            if i:
                self.discard(i)
                for k in [k for k, o in self.offers.items() if o.get("id") == entity]:
                    del self.offers[k]

    def push(self, i, r, now):
        p = r["position"]
        _, f, u = rotation_rows(r["rotation"])
        i.seq += 1
        i.buffer.push(i.seq, (p["x"], p["y"], p["z"], *f, *u), now)

    def ack(self, ids):
        for key, entity in ids.items():
            o = self.offers.get(key)
            if o:
                o["id"] = entity
                if entity in self.items:
                    self.bind(self.items[entity], o)

    def bind(self, i, o):
        if not i.ent:
            i.ent, i.arch, i.ours, i.epoch = o["ent"], o["arch"], False, i.record["owner_epoch"]
            i.task = i.record["task_id"]    # o motorista do jogo já dirige

    def kept(self):
        """Entidades que a varredura do WorldSync não pode remover."""
        return {x for i in list(self.items.values()) for x in (i.ent, i.driver) if x}

    # ---- ciclo de vida -------------------------------------------------------
    def live(self, i, pools):
        pool = pools[i.record["kind"]]
        try:
            return bool(i.ent) and i.ent in pool and self.v.q(i.ent + 0x20) == i.arch
        except OSError:
            return False

    def discard(self, i):
        """Remove a cópia local (o carro que é do próprio jogo fica)."""
        try:
            if i.driver and i.driver in set(self.g.peds()):
                self.e.destroy_ped(i.driver, 0.0)
            if i.ent and i.ours:
                if i.record["kind"] == "vehicle":
                    if i.ent in self.v.all():
                        mine = self.v.vehicle_of(self.g.ped())
                        if not (mine and mine[0] == i.ent):
                            self.v.destroy(i.ent, 0.0)
                elif i.record["kind"] == "npc":
                    if i.ent in set(self.g.peds()):
                        self.e.destroy_ped(i.ent, 0.0)
                elif i.ent in self.s.objects():
                    self.e.helpers()
                    self.e.post(i.ent, 1, self.e.destroy_at, bytes(16) + struct.pack("<Q", i.ent), 0, 3)
        except OSError as e:
            self.log(kind="entity_discard_error", id=i.record["id"], error=str(e))
        i.ent = i.arch = i.driver = 0
        i.flags, i.task, i.full_health, i.epoch = {}, None, 0, -1

    def release(self):
        for i in self.items.values():
            self.discard(i)
        self.items.clear()
        self.offers.clear()

    def place_of(self, r):
        p = r["position"]
        return (p["x"], p["y"], p["z"]), tuple(r["rotation"])

    def create(self, i, now):
        """Um pedido por vez; assíncrono."""
        r = i.record
        pos, q = self.place_of(r)
        if i.ticket is not None:
            kind, t, at = i.ticket
            ent = 0
            if kind == "vehicle":
                new = self.v.find_air(t["id"], *t["pos"]) - t["old"]
                ent = new.pop() if new else 0
            else:
                ent = self.s.poll(t)
            if ent:
                i.ticket, i.ent, i.arch, i.ours = None, ent, self.v.q(ent + 0x20), True
                i.epoch = -1
                self.log(kind="entity_created", id=r["id"], type=r["kind"], ent=hex(ent), after_s=round(now - at, 2))
            elif now - at > CREATE_TIMEOUT:
                i.ticket, i.retry = None, now + RETRY * 4
                if kind != "vehicle":
                    self.s.abandon(t)
                self.log(kind="entity_create_timeout", id=r["id"], type=r["kind"])
            return
        if now < i.retry:
            return
        i.retry = now + RETRY
        if r["kind"] == "object":
            t = self.s.object(int(r["model"], 16), pos, q)
            if t is not None:
                i.ticket = ("object", t, now)
            return
        if r["kind"] == "npc" and r["model"] is None:
            mid = self.e.model_id(self.g.ped())
        else:
            model = int(r["model"], 16)
            native = IS_MODEL_A_PED if r["kind"] == "npc" else IS_MODEL_A_VEHICLE
            mid = self.v.id_of(model)
            known = None if mid is None else self.s.model_is(native, model, self.w)
            if mid is not None and known is None:
                return                              # o jogo não respondeu a tempo: tenta depois
            if not known:
                i.retry = now + 60.0
                self.log(kind="entity_bad_model", id=r["id"], type=r["kind"], model=r["model"])
                return
        if r["kind"] == "npc":
            t = self.s.ped(mid, pos, q)
            if t is not None:
                i.ticket = ("npc", t, now)
        else:
            old = self.v.find_air(mid, *pos)
            if self.v.request(mid, *self.v.above(pos), spec=r.get("spec")) is not None:
                i.ticket = ("vehicle", {"id": mid, "pos": pos, "old": old}, now)

    # ---- por volta (20 Hz) -----------------------------------------------------
    def step(self, now, mypos):
        pools = {"npc": set(self.g.peds()), "vehicle": self.v.all(), "object": self.s.objects() if any(
            i.record["kind"] == "object" for i in self.items.values()) else set()}
        near = sorted((math.dist(mypos, self.place_of(i.record)[0]), k) for k, i in self.items.items())
        tracked = {k for d, k in near[:MAX_TRACKED] if d < TRACK_RADIUS}
        for k, i in list(self.items.items()):
            try:
                if k not in tracked:
                    if i.ent and i.record["owner"] != self.me:
                        self.discard(i)
                    continue
                if i.ent and not self.live(i, pools):
                    i.ent = i.arch = 0          # o jogo removeu: recria
                    i.flags, i.task, i.full_health, i.epoch = {}, None, 0, -1
                if not i.ent:
                    self.create(i, now)
                    continue
                self.apply(i)
                {"npc": self.npc, "vehicle": self.vehicle, "object": self.object}[i.record["kind"]](i, now)
            except OSError as e:
                self.log(kind="entity_error", id=k, error=str(e))
        if now - self.stated_at >= STATE_PERIOD:
            self.stated_at = now
            self.report(now)

    def apply(self, i):
        """Visível, colisão, congelado e invencível: só quando mudam."""
        r = i.record
        for key, native, args in (("visible", SET_VISIBLE, (r["visible"],)),
                                  ("collision", SET_COLLISION, (r["collision"], r["collision"], 0)),
                                  ("frozen", FREEZE, (r["frozen"],))):
            default = key != "frozen"
            if i.flags.get(key, default) != r[key]:
                a = struct.pack(f"<{len(args)}q", *map(int, args))
                if self.e.post(i.ent, 1, self.g.base + native, bytes(16) + a, 0, 2 + len(args)) is not None:
                    i.flags[key] = r[key]
        if r["kind"] == "npc" and i.flags.get("invincible", False) != r["invincible"]:
            self.e.set_invincible(i.ent, r["invincible"], 0.0)
            i.flags["invincible"] = r["invincible"]

    def object(self, i, now):
        pos, q = self.place_of(i.record)
        if i.epoch != i.record["owner_epoch"]:
            if self.s.object_matrix(i.ent, pos, q) is not None:
                i.epoch = i.record["owner_epoch"]

    # ---- NPC -------------------------------------------------------------------
    def npc(self, i, now):
        r = i.record
        if self.health(i, now):
            return
        pos, q = self.place_of(r)
        here = self.g.ped_pos(i.ent)[1]
        if r["owner"] == self.me:
            if i.epoch != r["owner_epoch"]:
                if math.dist(here, pos) > 1.0:
                    self.e.place(i.ent, *pos, True, 0.0)
                    self.e.set_heading(i.ent, engine_heading(heading_of(q)), 0.0)
                i.epoch, i.task = r["owner_epoch"], None
            self.run_task(i, now, here)
            return
        pose = i.buffer.sample(now)
        f = pose[3:6]
        target = (*pose[:3], math.degrees(math.atan2(f[0], f[1])))
        fx, fy = struct.unpack("<2f", self.g.read(i.ent + 0x50, 8))
        for a in i.controller.step(now, target, here, math.degrees(math.atan2(fx, fy))):
            if a[0] == "place":
                self.e.place(i.ent, *a[1:4], a[4], 0.0)
            elif a[0] == "go":
                self.e.go_straight(i.ent, *a[1:4], a[4], a[5], timeout=0.0)
            elif a[0] == "stand":
                self.e.stand_still(i.ent, -1, timeout=0.0)
            else:
                self.e.set_heading(i.ent, a[1], timeout=0.0)

    def run_task(self, i, now, here):
        t, tid = i.record["task"], i.record["task_id"]
        new = i.task != tid
        if new:
            i.task, i.task_at = tid, -1e9
        kind = t["type"]
        if kind == "stand":
            if new:
                self.e.stand_still(i.ent, -1, timeout=0.0)
        elif kind == "heading":
            if new:
                self.e.set_heading(i.ent, engine_heading(t["degrees"]), timeout=0.0)
                i.done = tid
        elif kind == "go_to":
            to = (t["to"]["x"], t["to"]["y"], t["to"]["z"])
            if math.dist(here[:2], to[:2]) < 1.2:
                i.done = tid
            elif now - i.task_at > 6.0:             # reemite: o jogo pode ter interrompido
                i.task_at = now
                self.e.go_straight(i.ent, *to, t["speed"], timeout=0.0)
        elif kind == "follow":
            to = self.players().get(t["player"])
            if to and now - i.task_at > 0.8:
                i.task_at = now
                if math.dist(here[:2], to[:2]) > 2.5:
                    self.e.go_straight(i.ent, *to, t["speed"], timeout=0.0)
                else:
                    self.e.stand_still(i.ent, 1000, timeout=0.0)
        elif kind == "flee":
            o = t["from"]
            dx, dy = here[0] - o["x"], here[1] - o["y"]
            d = math.hypot(dx, dy)
            if d > FLEE_DISTANCE:
                i.done = tid
            elif now - i.task_at > 3.0:
                i.task_at = now
                if d < 0.1:
                    dx, dy, d = 1.0, 0.0, 1.0
                self.e.go_straight(i.ent, here[0] + dx / d * 30, here[1] + dy / d * 30, here[2], t["speed"], timeout=0.0)

    def health(self, i, now):
        """Vida do servidor. True se o NPC está morto (não deve receber tarefas)."""
        r = i.record
        if r["dead"]:
            if i.flags.get("dead") is not True and now - i.health_at > 1.0:
                i.health_at = now
                if (self.e.health(i.ent) or 0) > 0:
                    self.e.post(i.ent, 1, self.g.base + 0x3C13BE0, bytes(16) + struct.pack("<q16xqq", 0, 0, 0), 0, 7)
                else:
                    i.flags["dead"] = True
            return True
        if now - i.health_at < 0.5:
            return False
        i.health_at = now
        hp = self.e.health(i.ent, 0.3)
        if hp is None:
            return False
        if not i.full_health:
            i.full_health = max(hp, 1)
            return False
        if hp < i.full_health:                      # dano visto neste jogo: quem decide é o servidor
            lost = r["health"] if hp == 0 else max(1, round((i.full_health - hp) * r["max_health"] / i.full_health))
            self.send({"type": "entity_damage", "id": r["id"], "amount": max(1, min(10000, lost))})
            if hp > 0:
                self.e.heal(i.ent, i.full_health)
        return False

    # ---- veículo -----------------------------------------------------------------
    def vehicle(self, i, now):
        r = i.record
        mine = self.v.vehicle_of(self.g.ped())
        pos, q = self.place_of(r)
        if i.epoch == -1 or (r["owner"] == self.me and i.epoch != r["owner_epoch"]):
            rows = rotation_rows(q)
            if self.v.post_matrix(i.ent, *rows, pos, True) is not None:
                i.epoch, i.task = r["owner_epoch"], None
            return
        if mine and mine[0] == i.ent:
            return                                  # o jogador local está dentro: segue a física daqui
        if r["owner"] == self.me:
            if i.ours:
                self.drive_task(i, now)
            return
        if i.matrix_ticket is not None and not self.v.finished(i.matrix_ticket):
            return
        pose = i.buffer.sample(now)
        p, f, u = pose[:3], pose[3:6], pose[6:9]
        _, cf, _, cp = self.v.matrix(i.ent)
        if math.dist(cp, p) < 0.1 and sum(a * b for a, b in zip(cf, f)) > 0.999:
            return
        i.matrix_ticket = self.v.post_matrix(i.ent, cross(f, u), f, u, p, False)

    def drive_task(self, i, now):
        """Dirigir sem destino: o dono cria um motorista e deixa a IA do jogo conduzir."""
        t, tid = i.record["task"], i.record["task_id"]
        if t["type"] != "drive_wander":
            if i.driver:
                self.e.destroy_ped(i.driver, 0.0)
                i.driver = 0
            return
        if i.driver and i.driver not in set(self.g.peds()):
            i.driver = 0
        if not i.driver:
            if i.driver_ticket is not None:
                i.driver = self.s.poll(i.driver_ticket)
                if i.driver:
                    i.driver_ticket, i.task = None, None
            elif now >= i.retry:
                i.retry = now + RETRY
                pos, q = self.place_of(i.record)
                i.driver_ticket = self.s.ped(self.driver_model(), (pos[0] + 2, pos[1], pos[2]), q)
            return
        at = self.v.vehicle_of(i.driver)
        if not at:
            if now - i.task_at > 1.0:
                i.task_at = now
                self.v.seat(i.driver, i.ent, 0, 0.0)
        elif i.task != tid:
            if self.v.post_cruise(i.driver, i.ent, t["speed"]) is not None:
                i.task = tid

    def driver_model(self):
        """Modelo de um pedestre que o jogo já usa por perto; senão o do jogador."""
        out = []
        for p in self.g.peds():
            try:
                if population(self.g, p) in AMBIENT_TYPES and self.g.is_real_ped(p):
                    out.append(self.e.model_id(p))
            except OSError:
                pass
        return random.choice(out) if out else self.e.model_id(self.g.ped())

    # ---- estado das entidades que este cliente simula -------------------------------
    def report(self, now):
        states = []
        for i in self.items.values():
            r = i.record
            if not i.ent or r["owner"] != self.me or r["kind"] == "object" or i.epoch != r["owner_epoch"]:
                continue
            try:
                right, fwd, up, pos = self.v.matrix(i.ent)
            except OSError:
                continue
            last, at = i.sent
            done = i.done == r["task_id"] and r["task"]["type"] != "stand"
            if not done and last and math.dist(last, pos) < 0.05 and now - at < STATE_IDLE:
                continue
            dt = now - at if last else 0
            vel = tuple((b - a) / dt for a, b in zip(last, pos)) if 0 < dt < 1 else (0.0, 0.0, 0.0)
            vel = tuple(max(-400.0, min(400.0, v)) for v in vel)
            i.sent = (pos, now)
            q = rows_rotation(right, fwd, up)
            s = {"id": r["id"], "epoch": r["owner_epoch"], "position": dict(zip("xyz", (round(v, 3) for v in pos))),
                 "rotation": [round(v, 5) for v in q], "velocity": dict(zip("xyz", (round(v, 2) for v in vel)))}
            if done:
                s["task_done"] = r["task_id"]
            states.append(s)
        for n in range(0, len(states), STATES_PER_MESSAGE):
            self.send({"type": "entity_state", "states": states[n:n + STATES_PER_MESSAGE]})

    # ---- tráfego compartilhado --------------------------------------------------------
    def offer(self, now, mypos, sharing):
        """Anfitrião: oferece os carros com motorista que o jogo simula por perto (1 Hz)."""
        if now - self.offered_at < 1.0:
            return
        self.offered_at = now
        pools = self.v.all()
        known = {i.ent for i in self.items.values()}
        gone = []
        for k, o in list(self.offers.items()):
            try:
                ok = o["ent"] in pools and self.v.q(o["ent"] + 0x20) == o["arch"] and \
                    math.dist(self.v.matrix(o["ent"])[3], mypos) < AMBIENT_DROP
            except OSError:
                ok = False
            owned = self.items.get(o.get("id"))
            if ok and (owned is None or owned.record["owner"] == self.me):
                if "id" not in o and now - o["at"] > 10:
                    del self.offers[k]              # o servidor não aceitou
                continue
            if not ok and "id" in o:
                gone.append(o["id"])
            if not ok or "id" in o:
                del self.offers[k]
        add = []
        if sharing:
            taken = {o["ent"] for o in self.offers.values()} | known
            for car in pools:
                if len(self.offers) >= MAX_AMBIENT or len(add) >= 8:
                    break
                try:
                    if car in taken or population(self.g, car) not in AMBIENT_TYPES:
                        continue
                    right, fwd, up, pos = self.v.matrix(car)
                    driver = self.v.seats(car).get(0)
                    if math.dist(pos, mypos) > AMBIENT_RADIUS or not driver or population(self.g, driver) not in AMBIENT_TYPES:
                        continue
                    model = self.v.model_hash(car)
                    if model is None:
                        continue
                    item = {"key": f"{car:x}", "model": f"{model:016x}", "position": dict(zip("xyz", (round(v, 3) for v in pos))),
                            "rotation": [round(v, 5) for v in rows_rotation(right, fwd, up)]}
                    spec = self.v.spec(car)
                    if spec and any(spec):
                        item["spec"] = list(spec)
                except OSError:
                    continue
                add.append(item)
                self.offers[item["key"]] = {"ent": car, "arch": self.v.q(car + 0x20), "at": now}
        if add or gone:
            self.send({"type": "ambient", "add": add, "remove": gone[:32]})
