"""Executa comandos do protocolo v7 (game_command) no jogo, pela fila do Teleporter.

Build e95020b2... Cada operação é de um de dois níveis:

- VERIFIED: caminho já executado no jogo (docs/reverse-engineering.md): teleporte,
  criar/remover ped, andar, parar, heading, criar/remover veículo (vehicles.py),
  vida e dano não letal em ped; e leitura de memória já usada (missões).
- UNVERIFIED: nunca executado por este projeto (vida 0, dano letal, vida de veículo,
  assentos 3+). Recusado sem allow_unverified=True (--allow-unverified).

`native.call` chama um handler arbitrário da build pelo hash; assinatura errada pode
derrubar o jogo. Só é anunciado com allow_natives=True (--allow-natives). O servidor
não pode enviar endereços: o hash é procurado em natives_e95020b2.json.

Evidência estática de vida e dano: docs/evidence/csharp-game-api-static-20261129.md
"""
from __future__ import annotations

import json
import math
import os
import queue
import struct
import threading
import time

from puppet_ctl import engine_heading
from vita_ui import UiError, UiProcess

GET_ENTITY_HEALTH, SET_ENTITY_HEALTH, DAMAGE_PED = 0x3C09F50, 0x3C13BE0, 0x4BD88B0
# mov rax,[rcx]; mov rdx,[rax+10h]; add rax,18h; mov [rcx],rax; jmp rdx
# args: +0 referência (gravada pelo stub), +0x10 handler, +0x18 argumentos da native.
THUNK = bytes.fromhex("488b01488b50104883c018488901ffe2")
MAX_NPCS, MAX_VEHICLES, MAX_HEALTH, TIMEOUT, VEHICLE_TIMEOUT = 32, 16, 100_000, 5.0, 7.0
SPAWN_TIMEOUT = 8.0                                        # s, com streaming do modelo
GIVE_COLLECTION, LOADOUT = 0x4A87EA0, 0x066532DD
# Natives que só funcionam dentro de uma thread de script: fora dela derrubam o jogo.
# PAUSE_CLOCK caiu em 0x29974e8 em 30/11/2026 (tools/research/script_context_check.py).
NATIVE_DENY = frozenset((0x3CD53C0,))
HERE = os.path.dirname(os.path.abspath(__file__))


class CommandError(Exception):
    """str(e) é o código devolvido ao servidor."""


def num(args, key, lo, hi, default=None):
    v = args.get(key, default)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not lo <= v <= hi:
        raise CommandError("invalid_command")
    return v


def integer(args, key, lo, hi, default=None):
    v = num(args, key, lo, hi, default)
    if v != int(v):
        raise CommandError("invalid_command")
    return int(v)


def point(args):
    return num(args, "x", -20000, 20000), num(args, "y", -20000, 20000), num(args, "z", -5000, 5000)


class EngineApi:
    def __init__(self, engine, local_pose, teleport, allow_unverified=False, allow_natives=False,
                 natives=None, vehicles=None, ui=None, spawner=None, world=None):
        """engine: player_teleport.Teleporter; local_pose(): (ped, (x,y,z), heading) ou None;
        teleport((x,y,z,h)) -> bool, com a confirmação por leitura da ponte;
        vehicles: vehicles.Vehicles com engine (opcional); ui: UiProcess (VITA_UI=0 desliga)."""
        self.engine, self.local_pose, self.teleport = engine, local_pose, teleport
        self.vehicles, self.spawner, self.world = vehicles, spawner, world
        self.allow_unverified = allow_unverified
        pid = getattr(engine.p.g, "pid", None)
        if ui is None and pid and os.environ.get("VITA_UI") != "0":
            ui = UiProcess(pid)
        self.ui = ui
        self.handles: dict[int, tuple[int, int, str]] = {}  # handle -> (entidade, arquétipo, tipo)
        self.next_handle = 0
        self.thunk = None
        self.ops = {"player.teleport": self.player_teleport, "mission.state": self.mission_state,
                    "npc.create": self.npc_create, "npc.go_to": self.npc_go_to, "npc.stand": self.npc_stand,
                    "npc.heading": self.npc_heading, "entity.delete": self.entity_delete,
                    "player.state": self.player_state, "player.set_health": self.player_set_health,
                    "player.damage": self.player_damage, "entity.get_health": self.entity_get_health,
                    "entity.set_health": self.entity_set_health, "npc.damage": self.npc_damage}
        if vehicles is not None:
            self.ops["vehicle.create"] = self.vehicle_create
            self.ops["vehicle.seat"] = self.vehicle_seat
        self.ops["npc.weapon"] = self.npc_weapon
        if ui is not None:
            self.ops.update(ui.ops)  # janela acima do jogo; não toca na memória dele
        if allow_natives:
            if natives is None:
                with open(os.path.join(HERE, "natives_e95020b2.json"), encoding="utf-8") as f:
                    natives = {int(k, 16): int(v, 16) for k, v in json.load(f)["handlers"].items()}
            self.natives = natives
            self.ops["native.call"] = self.native_call

    def execute(self, op, args):
        """(ok, código de erro, valor). Nunca devolve ok sem a chamada ter rodado no jogo."""
        f = self.ops.get(op)
        if f is None:
            return False, "unsupported", None
        try:
            return True, "", f(args)
        except (CommandError, UiError) as e:
            return False, str(e), None
        except (OSError, KeyError, TypeError, ValueError, OverflowError, struct.error):
            return False, "adapter_error", None

    def cleanup(self):
        """Remove os NPCs criados por comandos (fim da sessão)."""
        for handle in list(self.handles):
            self.execute("entity.delete", {"handle": handle})

    # ---- apoio ------------------------------------------------------------
    def me(self):
        lp = self.local_pose()
        if lp is None:
            raise CommandError("no_local_player")
        return lp[0]

    def add(self, entity, kind):
        self.next_handle += 1
        self.handles[self.next_handle] = (entity, self.engine.p.q(entity + 0x20), kind)
        return {"handle": self.next_handle}

    def count(self, kind):
        return sum(k == kind for _, _, k in self.handles.values())

    def entity(self, args, kind=None):
        handle = integer(args, "handle", 1, 2**53)
        ent, arch, actual = self.handles.get(handle, (0, 0, ""))
        p = self.engine.p
        live = self.vehicles.all() if actual == "vehicle" else p.g.peds()
        # O slot pode ter sido reutilizado: exige slot vivo e o mesmo arquétipo.
        if not ent or ent not in live or p.q(ent + 0x20) != arch:
            self.handles.pop(handle, None)
            raise CommandError("invalid_handle")
        if kind and actual != kind:
            raise CommandError("wrong_entity_type")
        return ent

    def call(self, ped, func, args=b"", nargs=2):
        """Chama func(ctx) com a referência de ped nos 2 primeiros slots; devolve o retorno (u64)."""
        ticket = self.engine.post(ped, 1, func, bytes(16) + args, 0, nargs)
        if ticket is None:
            raise CommandError("game_busy")
        entry, done, skip = ticket
        end = time.monotonic() + TIMEOUT
        while time.monotonic() < end:
            d, s, _ = struct.unpack("<3Q", self.engine.p.g.read(entry + 0x38, 24))
            if d != done:
                return self.engine.p.q(entry + 0x70)
            if s != skip:
                raise CommandError("invalid_handle")  # o stub recusou: entidade não existe mais
            time.sleep(0.005)
        raise CommandError("game_timeout")  # continua na fila do jogo; pode rodar depois

    def handler(self, ped, rva, args=b"", nargs=2):
        return self.call(ped, self.engine.p.g.base + rva, args, nargs)

    def unverified(self):
        if not self.allow_unverified:
            raise CommandError("unsupported")

    def damageable(self, args):
        ent = self.entity(args)
        if self.handles[int(args["handle"])][2] == "vehicle":
            self.unverified()
        return ent

    @staticmethod
    def check(ok):
        if not ok:
            raise CommandError("game_rejected")

    # ---- verificado no jogo -----------------------------------------------
    def player_teleport(self, args):
        x, y, z = point(args)
        self.check(self.teleport((x, y, z, num(args, "heading", -360, 360, 0))))

    def mission_state(self, _args):
        from story_watch import state
        s = state(self.engine.p.g)
        return {"activeContent": s["content"][:64], "telemetry": s["missions"][:32]}

    def npc_create(self, args):
        if self.count("npc") >= MAX_NPCS:
            raise CommandError("limit")
        own = self.engine.model_id(self.me())
        at, heading = point(args), engine_heading(num(args, "heading", -360, 360, 0))
        if args.get("model") is None:
            ped = self.engine.create_ped(own, *at, heading)
            self.check(ped)
            return self.add(ped, "npc")
        # Hash de 64 bits; o id muda a cada execução. O jogo carrega o modelo se preciso.
        from spawner import IS_MODEL_A_PED
        mid = self.model(args["model"], IS_MODEL_A_PED)
        slot = self.spawner.ped(mid, at, (0, 0, math.sin(heading / 2), math.cos(heading / 2)))
        if slot is None:
            raise CommandError("game_busy")
        end = time.monotonic() + SPAWN_TIMEOUT
        while time.monotonic() < end:
            ped = self.spawner.poll(slot)
            if ped:
                return self.add(ped, "npc")
            time.sleep(0.05)
        self.spawner.abandon(slot)
        raise CommandError("game_timeout")

    def model(self, text, native):
        """Id do modelo, conferido pelo próprio jogo como ped ou veículo."""
        if self.spawner is None or self.vehicles is None:
            raise CommandError("unsupported")
        h = int(text, 16)
        mid = self.vehicles.id_of(h)
        if mid is None:
            raise CommandError("unknown_model")
        kind = self.spawner.model_is(native, h, self.world)
        if kind is None:
            raise CommandError("game_timeout")
        if not kind:
            raise CommandError("wrong_model_type")
        return mid

    def npc_weapon(self, args):
        """Dá ao NPC uma coleção de armas do jogo (hash de 32 bits do nome)."""
        npc = self.entity(args, "npc")
        self.handler(npc, GIVE_COLLECTION, struct.pack("<qq", integer(args, "collection", 1, 2**32 - 1), LOADOUT), 4)

    def npc_go_to(self, args):
        self.check(self.engine.go_straight(self.entity(args, "npc"), *point(args), num(args, "speed", 0.5, 3, 1)))

    def npc_stand(self, args):
        self.check(self.engine.stand_still(self.entity(args, "npc"), -1))

    def npc_heading(self, args):
        self.check(self.engine.set_heading(self.entity(args, "npc"), engine_heading(num(args, "heading", -360, 360))))

    def entity_delete(self, args):
        ent = self.entity(args)
        if self.handles[int(args["handle"])][2] == "vehicle":
            if self.vehicles.seats(ent):
                raise CommandError("occupied")
            self.check(self.vehicles.destroy(ent))
        else:
            self.check(self.engine.destroy_ped(ent))
        del self.handles[int(args["handle"])]

    def vehicle_create(self, args):
        if self.count("vehicle") >= MAX_VEHICLES:
            raise CommandError("limit")
        from spawner import IS_MODEL_A_VEHICLE
        model = self.model(args["model"], IS_MODEL_A_VEHICLE)  # o jogo carrega o modelo se preciso
        veh = self.vehicles.create(model, *point(args), engine_heading(num(args, "heading", -360, 360, 0)), VEHICLE_TIMEOUT)
        if not veh:
            raise CommandError("game_timeout")  # recusado, ou atrasado: o carro pode surgir parado no ar
        return self.add(veh, "vehicle")

    # ---- vida e dano (letal e veículo: não executados) ----------------------------------------------
    def get_health(self, ped):
        return struct.unpack("<i", struct.pack("<Q", self.handler(ped, GET_ENTITY_HEALTH))[:4])[0]

    def set_health(self, ped, args):
        # slots: 2 vida, 3-4 agressor (referência nula), 5 respeitar invulnerabilidade, 6 tratar como dano
        health = integer(args, "health", 0, MAX_HEALTH)
        if not health:
            self.unverified()
        self.handler(ped, SET_ENTITY_HEALTH, struct.pack("<q16xqq", health, 0, 1), 7)

    def damage(self, ped, args):
        # slots: 2 dano, 3 componente, 4-5 agressor (referência nula), 6 opção, 7 tipo (-1 = padrão)
        amount = integer(args, "amount", 1, MAX_HEALTH)
        if not self.allow_unverified and amount >= self.get_health(ped):
            self.unverified()
        self.handler(ped, DAMAGE_PED, struct.pack("<qq16xqq", amount, 0, 1, -1), 8)

    def player_state(self, _args):
        lp = self.local_pose()
        if lp is None:
            raise CommandError("no_local_player")
        ped, (x, y, z), h = lp
        return {"pose": {"x": x, "y": y, "z": z, "heading": h}, "health": self.get_health(ped)}

    def player_set_health(self, args):
        self.set_health(self.me(), args)

    def player_damage(self, args):
        self.damage(self.me(), args)

    def entity_get_health(self, args):
        return self.get_health(self.damageable(args))

    def entity_set_health(self, args):
        self.set_health(self.damageable(args), args)

    def npc_damage(self, args):
        self.damage(self.entity(args, "npc"), args)

    def vehicle_seat(self, args):
        veh = self.entity(args, "vehicle")
        seat = integer(args, "seat", 0, 15)
        if seat > 2 and not self.allow_unverified:  # só 0, 1 e 2 foram executados no jogo
            raise CommandError("unsupported")
        if seat in self.vehicles.seats(veh):
            raise CommandError("occupied")
        self.check(self.vehicles.seat(self.me(), veh, seat))

    def native_call(self, args):
        rva = self.natives.get(int(args["hash"], 16))
        if rva is None:
            raise CommandError("unknown_native")
        if rva in NATIVE_DENY:
            raise CommandError("needs_script_thread")
        values = args["args"]
        if not isinstance(values, list) or len(values) > 12:
            raise CommandError("invalid_command")
        ped = None
        if values and values[0]["t"] in ("local_ped", "entity"):
            ped = self.me() if values[0]["t"] == "local_ped" else self.entity({"handle": values[0]["v"]})
            values = values[1:]
        out, slots = b"", 0
        for a in values:
            if a["t"] == "int":
                out, slots = out + struct.pack("<q", integer(a, "v", -2**31, 2**32 - 1)), slots + 1
            elif a["t"] == "float":
                out, slots = out + struct.pack("<fI", num(a, "v", -3e38, 3e38), 0), slots + 1
            elif a["t"] == "vec3" and len(a["v"]) == 3:
                out += struct.pack("<3fI", *(num({"v": v}, "v", -3e38, 3e38) for v in a["v"]), 0)
                slots += 2
            else:
                raise CommandError("invalid_command")  # entidade só como primeiro argumento
        if len(out) > 0x68:
            raise CommandError("too_large")
        target = self.engine.p.g.base + rva
        if ped is not None:
            return f"{self.call(ped, target, out, slots + 2):016x}"
        if self.thunk is None:
            self.thunk = self.engine.p.alloc(0x1000)
            self.engine.p.write(self.thunk, THUNK)
        return f"{self.call(self.me(), self.thunk, struct.pack('<Q', target) + out, slots):016x}"


class CommandWorker:
    """Executa em ordem, fora da thread de rede. send(dict) é chamado na thread deste worker."""

    def __init__(self, api: EngineApi, send):
        self.api, self.send = api, send
        self.queue: queue.Queue = queue.Queue(maxsize=64)
        self.closed = threading.Event()
        if api.ui is not None:
            api.ui.on_event = self.ui_event
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def capabilities(self):
        return {"type": "capabilities", "ops": sorted(self.api.ops)}

    def ui_event(self, e):
        if not self.closed.is_set():
            self.send({"type": "ui_event", **e})

    def submit(self, m):
        try:
            self.queue.put_nowait(m)
        except queue.Full:
            self.send(self.result(m["id"], False, "busy", None))

    @staticmethod
    def result(i, ok, error, value):
        return {"type": "game_result", "id": i, "ok": ok, "error": error, "value": value}

    def _run(self):
        while not self.closed.is_set():
            try:
                m = self.queue.get(timeout=0.2)
            except queue.Empty:
                continue
            r = self.result(m["id"], *self.api.execute(m["op"], m["args"]))
            if len(json.dumps(r)) > 3500:
                r = self.result(m["id"], False, "result_too_large", None)
            if not self.closed.is_set():
                self.send(r)

    def close(self):
        """Encerra e remove os NPCs criados; a sessão não responde mais."""
        self.closed.set()
        if self.api.ui is not None:
            self.api.ui.close()
        self.thread.join(40)  # um teleporte distante leva ~25 s
        if not self.thread.is_alive():
            self.api.cleanup()
