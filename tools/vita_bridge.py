"""Ponte VITA <-> jogo (protótipo Windows, protocolo v7, com queda para v5).

Liga um processo do jogo (VIctory, build e95020b2...) a uma sala VITA:
- lê a pose do ped local (ponteiro global RVA 0xab56e38; transformação em
  ped+0x40..0x7f, posição compactada em +0x70: local + setor*32);
- envia `pose` a 20 Hz;
- representa cada jogador remoto com uma "marionete": com --engine-teleport, um
  ped criado com o modelo do jogador local e movido por tarefas do jogo
  (puppet_ctl.py), destruído na saída; sem ela, um ped existente do pool
  (RVA 0xabb6918) com posição/orientação escritas a 60 Hz;
- com --engine-teleport e servidor v7, informa o veículo do jogador local e reproduz
  o dos remotos (puppet_vehicle.py): carro próprio do mesmo modelo, clone no assento;
  G perto do carro de outro jogador entra como passageiro;
- teleporta o jogador local para o aeroporto anunciado pelo servidor
  (`engine_respawn_point`) antes de `ready` e a cada respawn local.

ESCREVE na memória do jogo. Use em perfis isolados. Limitações: a marionete é
um clone na roupa padrão do modelo.
O token vem de VITA_JOIN_TOKEN e nunca é impresso.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import math
import os
import re
import struct
import sys
import threading
import time
import urllib.request

from websockets.sync.client import connect
from websockets.exceptions import ConnectionClosed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from read_player import PED_POS, Game, k32  # noqa: E402
from vita_interp import PoseBuffer, _blend_rigid  # noqa: E402

k32.WriteProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
ROW_RIGHT, ROW_FWD = 0x40, 0x50
TELEPORT_SETTLE_INTERVAL = 0.05
TELEPORT_FAR_HOLD = 20.0
TELEPORT_SAMPLE_INTERVAL = 0.5
CLONE_HEALTH = 120
IMAGE_WAIT = 240.0                             # s até a imagem do título aparecer no processo
EXIT_GAME, EXIT_RUNTIME, EXIT_REFUSED = 3, 4, 5
# Recusas que tentar de novo não resolve.
REFUSED = {"unauthorized", "invalid_identity", "join_denied", "protocol_mismatch"}


def log(**kw):
    kw["t"] = round(time.time(), 2)
    print(json.dumps(kw, ensure_ascii=False), flush=True)


class JoinRefused(Exception):
    """O servidor recusou o ingresso por um motivo definitivo."""


def wait_world(pid: int, stop: threading.Event, move: float = 1.5) -> int:
    """Espera a imagem do título, o ped local e os primeiros passos do jogador.

    Andar indica que o jogador assumiu o controle (menu, carregamento e a cena
    inicial do seed não movem o ped). Devolve 0 ou um código de saída.
    """
    h = k32.OpenProcess(0x0400, False, pid)
    code = wt.DWORD()

    def gone():
        return not h or not k32.GetExitCodeProcess(wt.HANDLE(h), ctypes.byref(code)) or code.value != 259

    log(kind="waiting_image")
    game, end = None, time.monotonic() + IMAGE_WAIT
    while game is None and not stop.is_set():
        if gone():
            log(kind="game_exited")
            return EXIT_GAME
        try:
            game = Game(pid)
        except (OSError, LookupError):
            if time.monotonic() >= end:
                log(kind="runtime_unsupported")
                return EXIT_RUNTIME
            stop.wait(2)
    log(kind="waiting_world")
    first = None
    while not stop.is_set():
        if gone():
            log(kind="game_exited")
            return EXIT_GAME
        try:
            lp = local_pose(game)
        except OSError:
            lp = None
        if lp is None:
            first = None
        elif first is None:
            first = lp[1]
            log(kind="waiting_move")
        elif math.dist(first[:2], lp[1][:2]) > move:
            log(kind="world_ready")
            return 0
        stop.wait(0.5)
    return 0


class Writer:
    def __init__(self, g: Game):
        self.g = g
        self.h = k32.OpenProcess(0x0008 | 0x0020 | 0x0010 | 0x0400, False, g.pid)
        if not self.h:
            raise OSError("OpenProcess para escrita falhou")

    def write(self, addr: int, data: bytes):
        n = ctypes.c_size_t()
        if not k32.WriteProcessMemory(self.h, ctypes.c_void_p(addr), data, len(data), ctypes.byref(n)) or n.value != len(data):
            raise OSError(f"escrita falhou em {addr:#x}")

    def place(self, ped: int, x: float, y: float, z: float, heading: float | None = None):
        raw = self.g.read(ped + PED_POS, 16)
        sx, sy = struct.unpack_from("<2h", raw, 12)
        lx, ly = x - sx * 32.0, y - sy * 32.0
        if abs(lx) > 64 or abs(ly) > 64:
            sx, sy = int(round(x / 32.0)), int(round(y / 32.0))
            lx, ly = x - sx * 32.0, y - sy * 32.0
        self.write(ped + PED_POS, struct.pack("<3f2h", lx, ly, z, sx, sy))
        if heading is not None:
            h = math.radians(heading)
            fwd = (math.sin(h), math.cos(h), 0.0)
            right = (math.cos(h), -math.sin(h), 0.0)
            self.write(ped + ROW_RIGHT, struct.pack("<3f", *right))  # preserva o w de cada linha
            self.write(ped + ROW_FWD, struct.pack("<3f", *fwd))


def local_pose(g: Game):
    ped, pos = g.ped_pos()
    if not ped:
        return None
    fx, fy = struct.unpack("<2f", g.read(ped + ROW_FWD, 8))
    heading = math.degrees(math.atan2(fx, fy)) % 360.0
    if heading > 180:
        heading -= 360.0
    return ped, pos, heading


class Bridge:
    def __init__(self, a):
        self.a = a
        self.g = Game(a.pid)
        self.w = Writer(self.g)
        self.engine = self.vehicles = self.cars = None
        self.version = 7
        self.send_spec = False                 # só se o servidor anunciar vehicle_appearance
        self.commands = None                   # CommandWorker da sessão v7 (vita_engine_api.py)
        self.move_lock = threading.Lock()      # respawn e player.teleport não se misturam
        if getattr(a, "engine_teleport", False):
            from player_teleport import Teleporter
            from puppet_vehicle import PuppetVehicles
            from vehicles import Vehicles
            self.engine = Teleporter(a.pid)
            self.vehicles = Vehicles(self.g, self.engine)
            self.cars = PuppetVehicles(self.vehicles, log)
        self.boarded_at, self.key_was, self.control_seen = -10.0, False, 0
        self.lock = threading.Lock()
        self.remote: dict[str, dict] = {}      # id -> {"pose":(x,y,z,h), "name":..}
        self.controllers: dict[str, object] = {}
        self.health_checks: dict[str, tuple] = {}  # id -> (t, leituras seguidas com vida 0)
        self.owned: dict[str, int] = {}        # id -> modelo (+0x20) do ped que criamos
        self.create_fail = 0
        self.create_at = 0.0
        self.created: list[float] = []         # freio: no máximo 8 criações por minuto
        self.ped_seen: dict[int, tuple] = {}   # ped -> (t, pos), para medir quem anda a pé
        self.ped_seen_at = 0.0
        self.puppets: dict[str, int] = {}      # id -> ped address
        self.local_id = None
        self.local_epoch = 1
        self.airport = None
        self.stop = threading.Event()
        self.exit_code = 0
        self.teleport_lock = threading.Lock()
        self.teleport_result = None
        self.teleport_epoch = None
        self.teleport_worker = None
        self.puppet_thread = None

    # ---- jogo -------------------------------------------------------------
    def game_exited(self) -> bool:
        code = wt.DWORD()
        h = getattr(getattr(self, "w", None), "h", None)
        if not h or not k32.GetExitCodeProcess(wt.HANDLE(h), ctypes.byref(code)) or code.value == 259:
            return False
        if not self.stop.is_set():
            log(kind="game_exited", code=hex(code.value))
        self.stop.set()
        return True

    def teleport_local(self, pose):
        lp = local_pose(self.g)
        if lp is None:
            return False
        ped, _, _ = lp
        x, y, z, h = pose
        if self.engine:
            # Sentado num veículo o SetPosition não vale: sai do assento antes.
            if self.vehicles and self.vehicles.vehicle_of(ped):
                log(kind="left_vehicle", ok=self.vehicles.leave(ped))
                if self.stop.wait(0.5):
                    return False
            # SetPosition do jogo; longe, repete até a colisão do destino carregar.
            far = math.dist(lp[1], (x, y, z)) > 100
            if not self.engine.teleport(x, y, z, TELEPORT_FAR_HOLD if far else 0.0, self.stop):
                return False
            if self.stop.wait(1.0):
                return False
        else:
            for _ in range(10):  # escrita externa: não fixa no jogador local (ver docs)
                if self.stop.is_set():
                    return False
                self.w.place(ped, x, y, z, h)
                time.sleep(TELEPORT_SETTLE_INTERVAL)
        # Mission scripts can restore the player's old position on a later
        # frame. Confirm that the destination survives before sending ready.
        samples = []
        for _ in range(6):
            if self.stop.is_set():
                return False
            time.sleep(TELEPORT_SAMPLE_INTERVAL)
            lp = local_pose(self.g)
            if lp is None:
                return False
            _, pos, _ = lp
            samples.append(math.dist(pos, (x, y, z)))
        log(kind="teleport_local", target=[x, y, z, h],
            read_back=[round(v, 2) for v in pos],
            position_error_m=round(samples[-1], 2),
            max_error_m=round(max(samples), 2))
        # Com SetPosition o jogador já pode andar; 25 m ainda detecta reversão por script.
        return max(samples) < (25.0 if self.engine else 3.0)

    def clear_wanted(self):
        """Zera o nível de procurado ao chegar ao respawn; a falha não invalida o teleporte."""
        if not self.engine or not getattr(self.a, "clear_wanted", False):
            return
        try:
            ped = self.g.ped()
            before = self.engine.wanted_level(ped)
            called = self.engine.clear_wanted(ped) if before else False
            log(kind="wanted", before=before, called=called, after=self.engine.wanted_level(ped))
        except OSError as e:
            log(kind="wanted_error", error=str(e))

    def free_ped(self, taken: set[int], me: int, mypos):
        best = None
        for p in self.g.peds():
            if p == me or p in taken:
                continue
            if not getattr(self.g, "is_real_ped", lambda _: True)(p):
                continue
            _, pos = self.g.ped_pos(p)
            d = math.dist(pos, mypos)
            if d > 1000:  # protagonistas guardados fora do mapa
                continue
            if d < 40:  # evita acompanhantes/peds de missão próximos ao jogador
                continue
            if best is None or d < best[0]:
                best = (d, p)
        return best[1] if best else None

    def walking_ped(self, taken, me, mypos, now):
        """Pedestre que está andando a pé (0,3–2,3 m/s) entre 10 e 150 m; None se não houver.

        Ocupantes de veículo e peds sentados ficam fora por andarem rápido demais ou não andarem.
        """
        if now - self.ped_seen_at < 1.0:
            return None
        old, dt = self.ped_seen, now - self.ped_seen_at
        seen, best = {}, None
        for p in self.g.peds():
            if p == me or p in taken or not self.g.is_real_ped(p):
                continue
            _, pos = self.g.ped_pos(p)
            seen[p] = pos
            if dt > 5 or p not in old:
                continue
            v, d = math.dist(old[p], pos) / dt, math.dist(pos, mypos)
            if 0.3 < v < 2.3 and 10 < d < 150 and (best is None or d < best[0]):
                best = (d, p)
        self.ped_seen, self.ped_seen_at = seen, now
        return best[1] if best else None

    def spawn(self, rid, pose, taken, me, mypos):
        """Cria a marionete; após 3 falhas usa um pedestre andando como reserva."""
        from puppet_ctl import engine_heading
        now = time.monotonic()
        if self.create_fail >= 3:
            return self.walking_ped(taken, me, mypos, now)
        self.created = [t for t in self.created if now - t < 60]
        if now - self.create_at < 2.0 or len(self.created) >= 8:
            return None
        self.create_at = now
        x, y, z, h = pose
        ped = self.engine.create_ped(self.engine.model_id(me), x, y, z, engine_heading(h))
        if not ped:
            self.create_fail += 1
            log(kind="puppet_create_failed", attempt=self.create_fail)
            return None
        self.create_fail = 0
        self.owned[rid] = self.engine.p.q(ped + 0x20)
        if getattr(self.a, "invincible_clones", False):
            log(kind="puppet_invincible", player=rid, called=self.engine.set_invincible(ped, True))
        self.created.append(now)
        return ped

    def alive(self, rid, ped, live) -> bool:
        return ped in live and (rid not in self.owned or self.engine.p.q(ped + 0x20) == self.owned[rid])

    def dead(self, rid, ped, now) -> bool:
        """Confere a vida do clone a cada 3 s: cura dano parcial; True se morreu (2 leituras)."""
        checks = self.health_checks
        at, zeros = checks.get(rid, (now, 0))
        if rid not in checks or now - at < (0.5 if zeros else 3.0):
            checks.setdefault(rid, (at, zeros))
            return False
        hp = self.engine.health(ped)
        zeros = zeros + 1 if hp == 0 else 0
        checks[rid] = (now, zeros)
        if hp is not None and 0 < hp < CLONE_HEALTH:
            self.engine.heal(ped, 1000)
        if zeros >= 2:
            log(kind="puppet_dead", player=rid)
        return zeros >= 2

    def release(self, rid, live):
        ped = self.puppets.pop(rid)
        self.controllers.pop(rid, None)
        self.health_checks.pop(rid, None)
        destroyed = None
        if rid in self.owned:
            if self.alive(rid, ped, live):
                destroyed = self.engine.destroy_ped(ped)
            del self.owned[rid]
        log(kind="puppet_released", player=rid, destroyed=destroyed)

    def vehicle_report(self, me):
        """Campo `vehicle` da pose, ou None a pé/entrando/saindo."""
        if not self.vehicles or self.version < 7:
            return None
        try:
            found = self.vehicles.vehicle_of(me)
            if not found or found[1] < 0:
                return None
            veh, seat = found
            h = self.vehicles.model_hash(veh)
            if h is None:
                return None
            driver = None
            if seat > 0:
                ped = self.vehicles.seats(veh).get(0)
                driver = next((rid for rid, p in list(self.puppets.items()) if p == ped), None)
            _, f, u, pos = self.vehicles.matrix(veh)
            spec = self.vehicles.spec(veh)
        except OSError:
            return None
        vec = lambda v: {"x": v[0], "y": v[1], "z": v[2]}  # noqa: E731
        out = {"model": f"{h:016x}", "seat": seat, "driver": driver, "position": vec(pos), "forward": vec(f), "up": vec(u)}
        if spec and seat == 0 and self.send_spec:
            out["spec"] = list(spec)
        return out

    def ride(self, rid, info, now):
        """Mantém o clone no veículo remoto. True se o clone não deve ser movido a pé."""
        if not self.cars:
            return False
        ped, v = self.puppets[rid], info.get("vehicle")
        if v is None:
            self.cars.handover(rid, self.local_vehicle())
            if not self.vehicles.vehicle_of(ped):
                return False
            if self.vehicles.leave(ped):
                for _ in range(10):  # até 1 s: o estado muda alguns quadros depois
                    if not self.vehicles.vehicle_of(ped):
                        log(kind="vehicle_left", player=rid)
                        return False
                    self.stop.wait(0.1)
            self.release(rid, set(self.g.peds()))  # não saiu: recria o clone a pé
            return True
        self.controllers.pop(rid, None)
        if v["seat"] == 0:
            car = self.cars.car_of(rid)
            if car and self.local_vehicle() == (car, 0):
                # O dono ainda dirige na tela dele: aqui o jogador local vira passageiro.
                if now - self.boarded_at > 2.0:
                    self.boarded_at = now
                    self.board(car)
                if self.local_vehicle() == (car, 0):
                    return True
            pose = v["buffer"].sample(now)
            car = self.cars.drive(rid, v["model"], pose, now, self.local_vehicle(), ped, v.get("spec"))
        elif v["driver"] == self.local_id:
            mine = self.local_vehicle()
            car = mine[0] if mine else 0
        else:
            car = self.cars.car_of(v["driver"])
        if car:
            self.cars.seat(rid, ped, car, v["seat"], now)
        return bool(car) or self.vehicles.vehicle_of(ped) is not None

    def board(self, car):
        """Senta o jogador local como passageiro; True se sentou."""
        me = self.g.ped()
        for seat in self.cars.free_seats(car):
            if self.vehicles.seat(me, car, seat):
                for _ in range(8):
                    if self.vehicles.vehicle_of(me) == (car, seat):
                        log(kind="boarded", veh=hex(car), seat=seat)
                        return True
                    self.stop.wait(0.1)
        log(kind="board_failed", veh=hex(car))
        return False

    def passenger_key(self, remote, mypos):
        """Tecla de passageiro (janela do jogo em foco) ou linha `passenger` em --control."""
        pressed = self.control_line() or self.key_down()
        edge, self.key_was = pressed and not self.key_was, pressed
        if not edge or not self.cars or self.local_vehicle():
            return
        driving = [rid for rid, i in remote.items() if i.get("vehicle") and i["vehicle"]["seat"] == 0]
        car = self.cars.nearest_driven(mypos, driving)
        if car:
            self.board(car)
        else:
            log(kind="board_no_car")

    def key_down(self):
        key = getattr(self.a, "passenger_key", "")
        if not key:
            return False
        u = ctypes.windll.user32
        if not u.GetAsyncKeyState(ord(key.upper())) & 0x8000:
            return False
        pid = wt.DWORD()
        u.GetWindowThreadProcessId(wt.HWND(u.GetForegroundWindow()), ctypes.byref(pid))
        return pid.value == self.g.pid

    def control_line(self):
        path = getattr(self.a, "control", None)
        if not path or not os.path.exists(path):
            return False
        with open(path, encoding="ascii", errors="replace") as f:
            lines = f.read().split()
        new, self.control_seen = lines[self.control_seen:], len(lines)
        return "passenger" in new

    def server_takes_spec(self) -> bool:
        """Servidor v7 anterior à aparência encerra a sessão com campo desconhecido."""
        url = re.sub(r"^ws", "http", self.a.url.split("/v1/")[0]) + "/v1/status"
        try:
            with urllib.request.urlopen(url, timeout=3) as r:
                return "vehicle_appearance" in json.load(r).get("network", {})
        except (OSError, ValueError):
            return False

    def local_vehicle(self):
        return self.vehicles.vehicle_of(self.g.ped())

    def remove_orphans(self):
        """Destrói clones deixados por uma ponte anterior que não saiu limpa."""
        me = self.g.ped_pos()[0]
        arch = self.engine.p.q(me + 0x20)
        for p in self.g.peds():
            if p != me and p not in self.puppets.values() and self.engine.p.q(p + 0x20) == arch:
                log(kind="orphan_removed", ped=hex(p), ok=self.engine.destroy_ped(p))

    def drive(self, rid, ped, target):
        """Segue a pose remota com tarefas do jogo; não bloqueia esperando o quadro."""
        from puppet_ctl import PuppetController
        c = self.controllers.get(rid)
        if c is None:
            c = self.controllers[rid] = PuppetController()
        fx, fy = struct.unpack("<2f", self.g.read(ped + ROW_FWD, 8))
        for a in c.step(time.monotonic(), target, self.g.ped_pos(ped)[1], math.degrees(math.atan2(fx, fy))):
            if a[0] == "place":
                self.engine.place(ped, a[1], a[2], a[3], a[4], 0.0)
            elif a[0] == "go":
                self.engine.go_straight(ped, *a[1:4], a[4], a[5], timeout=0.0)
            elif a[0] == "stand":
                self.engine.stand_still(ped, -1, timeout=0.0)
            elif a[0] == "heading":
                self.engine.set_heading(ped, a[1], timeout=0.0)

    def puppet_loop(self):
        while not self.stop.is_set():
            try:
                lp = local_pose(self.g)
                if lp:
                    me, mypos, _ = lp
                    live = set(self.g.peds())
                    with self.lock:
                        remote = {rid: {**info, "render_pose": info["buffer"].sample(time.monotonic())}
                                  for rid, info in self.remote.items()}
                    for rid in list(self.puppets):
                        if rid not in remote or remote[rid]["pose"] is None or not self.alive(rid, self.puppets[rid], live):
                            self.release(rid, live)
                        elif rid in self.owned and self.dead(rid, self.puppets[rid], time.monotonic()):
                            self.release(rid, live)
                    if self.cars:
                        self.cars.drop_missing(set(remote), self.local_vehicle())
                        self.passenger_key(remote, mypos)
                    for rid, info in remote.items():
                        if info.get("pose") is None:
                            continue
                        if rid not in self.puppets:
                            taken = set(self.puppets.values())
                            ped = (self.spawn(rid, info["render_pose"], taken, me, mypos) if self.engine
                                   else self.free_ped(taken, me, mypos))
                            if ped is None:
                                continue
                            self.puppets[rid] = ped
                            log(kind="puppet_assigned", player=rid, name=info["name"], ped=hex(ped))
                        x, y, z, h = info["render_pose"]
                        if self.ride(rid, info, time.monotonic()):
                            continue
                        if self.engine:
                            self.drive(rid, self.puppets[rid], (x, y, z, h))
                        else:
                            self.w.place(self.puppets[rid], x, y, z, h)
            except OSError as e:
                if self.game_exited():
                    return
                log(kind="puppet_error", error=str(e))
            time.sleep(0.05 if self.engine else 1 / 60)

    # ---- rede -------------------------------------------------------------
    def handle(self, m):
        t = m.get("type")
        if t == "error":
            raise RuntimeError(f"servidor encerrou a sessão: {m.get('code')}")
        if t == "player_left":
            with self.lock:
                self.remote.pop(m["id"], None)
            log(kind="peer_left", player=m["id"], reason=m.get("reason"))
        if t == "gamemode_message":
            log(kind="gamemode_message", text=m.get("text"))  # ainda não desenhado no jogo
        if t == "game_command" and self.commands:
            self.commands.submit(m)
        if t != "snapshot":
            return
        seen = set()
        for p in m["players"]:
            if p["id"] == self.local_id:
                if p["spawn_epoch"] > self.local_epoch:
                    self.local_epoch = p["spawn_epoch"]
                    log(kind="local_respawn", epoch=self.local_epoch)
                    if self.airport:
                        with self.teleport_lock:
                            self.teleport_epoch = self.local_epoch
                            self.teleport_result = None
                            if self.teleport_worker is None:
                                self.teleport_worker = threading.Thread(target=self._confirm_respawn, daemon=True)
                                self.teleport_worker.start()
                continue
            seen.add(p["id"])
            eng = p.get("engine")
            pose = None
            if eng:
                q = eng["pose"]
                pose = (q["position"]["x"], q["position"]["y"], q["position"]["z"], q["heading"])
            with self.lock:
                if p["id"] not in self.remote:
                    log(kind="peer_seen", player=p["id"], name=p["name"])
                old = self.remote.get(p["id"])
                buffer = old["buffer"] if old and pose is not None and old["epoch"] == p["spawn_epoch"] else PoseBuffer()
                if pose is not None:
                    buffer.push(eng["pose_seq"], pose, time.monotonic())
                self.remote[p["id"]] = {"name": p["name"], "pose": pose,
                                        "buffer": buffer, "epoch": p["spawn_epoch"],
                                        "vehicle": self.remote_vehicle(old, eng)}
        with self.lock:
            for rid in list(self.remote):
                if rid not in seen:
                    del self.remote[rid]

    @staticmethod
    def remote_vehicle(old, eng):
        """Veículo remoto com buffer próprio; o buffer segue enquanto o carro é o mesmo."""
        v = eng.get("vehicle") if eng else None
        if not v:
            return None
        was = (old or {}).get("vehicle")
        model = int(v["model"], 16)
        if not was or (was["model"], was["seat"], was["driver"]) != (model, v["seat"], v["driver"]):
            was = {"buffer": PoseBuffer(snap_distance=40.0, blend=_blend_rigid)}
        pose = tuple(v[k][c] for k in ("position", "forward", "up") for c in "xyz")
        was["buffer"].push(eng["pose_seq"], pose, time.monotonic())
        return {"model": model, "seat": v["seat"], "driver": v["driver"], "buffer": was["buffer"],
                "spec": v.get("spec")}

    def command_teleport(self, pose):
        with self.move_lock:
            return self.teleport_local(pose)

    def start_commands(self, ws):
        """Anuncia e passa a executar comandos de jogo (só com --engine-teleport e v7)."""
        if not self.engine or self.version < 7:
            return
        from vita_engine_api import CommandWorker, EngineApi

        def send(m):
            try:
                ws.send(json.dumps(m))
            except (OSError, ConnectionClosed):
                return  # a sessão caiu; o servidor já devolveu player_left ao script
            if m["type"] == "game_result":
                log(kind="game_result", id=m["id"], ok=m["ok"], error=m["error"])

        api = EngineApi(self.engine, lambda: local_pose(self.g), self.command_teleport,
                        getattr(self.a, "allow_unverified", False), getattr(self.a, "allow_natives", False),
                        vehicles=self.vehicles)
        ops = sorted(api.ops)
        ws.send(json.dumps({"type": "capabilities", "ops": ops}))
        self.commands = CommandWorker(api, send)
        log(kind="capabilities", ops=ops)

    def stop_commands(self):
        worker, self.commands = self.commands, None
        if worker:
            worker.close()

    def _confirm_respawn(self):
        while not self.stop.is_set():
            with self.teleport_lock:
                epoch = self.teleport_epoch
                airport = self.airport
            try:
                with self.move_lock:
                    ok = self.teleport_local(airport)
                    if ok:
                        self.clear_wanted()
            except OSError as e:
                log(kind="teleport_error", error=str(e))
                ok = False
            with self.teleport_lock:
                current = epoch == self.teleport_epoch
                if current:
                    self.teleport_result = ok
                    self.teleport_worker = None
            if current:
                log(kind="respawn_confirmed" if ok else "respawn_rejected", epoch=epoch)
                return

    def run(self):
        token = os.environ.get("VITA_JOIN_TOKEN", "")
        if getattr(self.a, "open", False):
            token = ""                         # servidor aberto: nenhum token sai desta máquina
        elif len(token) < 24:
            sys.exit("defina VITA_JOIN_TOKEN (24+ caracteres)")
        end = time.monotonic() + self.a.duration if self.a.duration else None
        backoff = 0.5
        try:
            if self.engine and local_pose(self.g):
                self.remove_orphans()  # antes de conectar: pode levar vários quadros
            while not self.stop.is_set() and not (end and time.monotonic() >= end):
                try:
                    self._session(token, end)
                    backoff = 0.5
                except JoinRefused as e:
                    log(kind="join_refused", code=str(e))
                    self.exit_code = EXIT_REFUSED
                    break
                except (OSError, TimeoutError, ConnectionError, ConnectionClosed, RuntimeError) as e:
                    self.game_exited()
                    log(kind="connection_lost", error=str(e))
                with self.lock:
                    self.remote.clear()
                self.local_id = None
                self.airport = None
                if self.stop.is_set() or (end and time.monotonic() >= end):
                    break
                log(kind="reconnecting", delay_s=backoff)
                self.stop.wait(backoff)
                backoff = min(backoff * 2, 8.0)
        finally:
            self.stop.set()
            if self.puppet_thread is not None:
                self.puppet_thread.join(6)
            try:
                for rid in list(self.puppets) if self.engine else ():
                    self.release(rid, set(self.g.peds()))
                if self.cars:
                    time.sleep(0.5)
                    self.cars.drop_missing(set(), self.local_vehicle())
            except OSError:
                pass  # jogo já fechou

    def _session(self, token, end):
        self.local_epoch = 1
        with self.teleport_lock:
            self.teleport_epoch = None
            self.teleport_result = None
        self.send_spec = self.vehicles is not None and self.version >= 7 and self.server_takes_spec()
        with connect(self.a.url, open_timeout=10, max_size=1 << 20) as ws:
            ws.send(json.dumps({"type": "join", "version": self.version, "token": token, "room": self.a.room, "name": self.a.name}))
            w = json.loads(ws.recv(timeout=10))
            if w.get("code") == "protocol_mismatch" and self.version > 5:
                self.version = 5  # servidor antigo: sem veículos
            elif w.get("type") == "error" and w.get("code") in REFUSED:
                raise JoinRefused(w["code"])
            if w.get("type") != "welcome" or w.get("version") != self.version:
                raise RuntimeError(f"welcome inesperado: {w.get('type')} {w.get('code')}")
            self.local_id = w["player_id"]
            erp = w.get("engine_respawn_point")
            if erp:
                q = erp["pose"]
                dx, dy = getattr(self.a, "airport_offset", None) or (0.0, 0.0)
                self.airport = (q["position"]["x"] + dx, q["position"]["y"] + dy, q["position"]["z"], q["heading"])
            log(kind="welcome", player=self.local_id, room=w["room"], engine_airport=self.airport)

            # Presença: ped local observado e, com aeroporto configurado, posicionado e conferido.
            deadline = time.time() + 120
            while not self.stop.is_set() and local_pose(self.g) is None:
                if time.time() > deadline:
                    raise RuntimeError("ped local não apareceu")
                time.sleep(0.5)
            if self.airport:
                if not self.teleport_local(self.airport):
                    raise RuntimeError("teleporte ao aeroporto não confirmado pela leitura")
                self.clear_wanted()
            elif not self.a.allow_no_airport:
                raise RuntimeError("servidor sem engine_respawn_point; use --allow-no-airport só para testes")
            if self.stop.is_set():
                return
            self.start_commands(ws)
            try:
                ws.send(json.dumps({"type": "ready"}))
            except BaseException:
                self.stop_commands()
                raise
            log(kind="ready_sent")

            if self.puppet_thread is None:
                self.puppet_thread = threading.Thread(target=self.puppet_loop, daemon=True)
                self.puppet_thread.start()
            seq = 0
            next_pose = time.monotonic()
            respawn_at = time.monotonic() + self.a.respawn_after if self.a.respawn_after else None
            stats_at = time.monotonic() + 5
            try:
                while not self.stop.is_set() and not (end and time.monotonic() > end):
                    if self.teleport_result is False:
                        raise RuntimeError("teleporte do respawn não confirmado pela leitura")
                    if self.teleport_result is True:
                        self.teleport_result = None
                    now = time.monotonic()
                    if now >= next_pose:
                        lp = local_pose(self.g)
                        if lp:
                            seq += 1
                            _, pos, heading = lp
                            pose = {"type": "pose", "seq": seq,
                                    "position": {"x": pos[0], "y": pos[1], "z": pos[2]}, "heading": heading}
                            vehicle = self.vehicle_report(lp[0])
                            if vehicle and math.dist(pos, list(vehicle["position"].values())) < 25:
                                pose["vehicle"] = vehicle
                            ws.send(json.dumps(pose))
                        next_pose = now + 0.05
                    if respawn_at and now >= respawn_at:
                        seq += 1
                        ws.send(json.dumps({"type": "respawn", "seq": seq, "destination": "airport"}))
                        log(kind="respawn_requested", seq=seq)
                        respawn_at = None
                    if now >= stats_at:
                        with self.lock:
                            peers = {k: v["pose"] for k, v in self.remote.items()}
                        lp = local_pose(self.g)
                        log(kind="status", local=[round(v, 2) for v in lp[1]] if lp else None,
                            peers={k: [round(v, 2) for v in p] if p else None for k, p in peers.items()},
                            puppets={k: hex(v) for k, v in self.puppets.items()},
                            vehicles=self.cars.status() if self.cars else {})
                        stats_at = now + 5
                    try:
                        m = json.loads(ws.recv(timeout=0.01))
                    except TimeoutError:
                        continue
                    self.handle(m)
            finally:
                self.stop_commands()
                worker = getattr(self, "teleport_worker", None)
                if worker is not None and worker.is_alive():
                    worker.join()


def stop_on_stdin(stop: threading.Event):
    def watch():
        try:
            while sys.stdin.read(1):
                pass
        except (OSError, ValueError):
            pass
        stop.set()
    threading.Thread(target=watch, daemon=True).start()


def main():
    if getattr(sys, "frozen", False) and sys.argv[1:2] == ["--overlay"]:
        # Executável único: a sobreposição é este mesmo programa (vita_ui.py).
        del sys.argv[1]
        import vita_overlay
        return vita_overlay.main()
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--url", default="ws://127.0.0.1:7788/v1/ws")
    ap.add_argument("--room", default="amigos")
    ap.add_argument("--name", required=True)
    ap.add_argument("--duration", type=float, default=0)
    ap.add_argument("--respawn-after", type=float, default=0)
    ap.add_argument("--allow-no-airport", action="store_true")
    ap.add_argument("--airport-offset", type=float, nargs=2, metavar=("DX", "DY"), help="desloca o ponto do aeroporto neste cliente")
    ap.add_argument("--engine-teleport", action="store_true", help="usa SetPosition do jogo (player_teleport.py)")
    ap.add_argument("--clear-wanted", action="store_true",
                    help="zera o nível de procurado na entrada e no respawn; não impede que volte")
    ap.add_argument("--invincible-clones", action="store_true",
                    help="torna invencíveis os clones dos outros jogadores")
    ap.add_argument("--passenger-key", default="G", metavar="LETRA", help="entra como passageiro no carro de outro jogador")
    ap.add_argument("--control", help="arquivo de comandos para testes: linha `passenger`")
    ap.add_argument("--allow-unverified", action="store_true",
                    help="aceita do servidor vida 0, dano letal, vida de veículo e assentos 3+: nunca executados, pode derrubar o jogo")
    ap.add_argument("--allow-natives", action="store_true",
                    help="aceita do servidor chamadas a qualquer native da build; pode derrubar o jogo")
    ap.add_argument("--open", action="store_true", help="servidor aberto (VITA_PUBLIC=1): entra sem token")
    ap.add_argument("--wait-world", action="store_true", help="espera o mundo e os primeiros passos antes de conectar")
    ap.add_argument("--stop-on-stdin", action="store_true", help="sai de forma limpa quando a entrada padrão fecha (launcher)")
    a = ap.parse_args()
    if (a.clear_wanted or a.invincible_clones) and not a.engine_teleport:
        ap.error("--clear-wanted/--invincible-clones exigem --engine-teleport")
    if (a.allow_unverified or a.allow_natives) and not a.engine_teleport:
        ap.error("--allow-unverified/--allow-natives exigem --engine-teleport")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    stop = threading.Event()
    if a.stop_on_stdin:
        stop_on_stdin(stop)
    if a.wait_world:
        code = wait_world(a.pid, stop)
        if code or stop.is_set():
            sys.exit(code)
    bridge = Bridge(a)
    if a.stop_on_stdin:
        bridge.stop = stop
    bridge.run()
    sys.exit(bridge.exit_code)


if __name__ == "__main__":
    main()
