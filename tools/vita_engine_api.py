"""Executa comandos do protocolo v7 (game_command) no jogo, pela fila do Teleporter.

Build e95020b2... Cada operação é de um de dois níveis:

- VERIFIED: caminho já executado no jogo (docs/reverse-engineering.md): teleporte,
  criar/remover ped, andar, parar, heading, criar/remover veículo (vehicles.py),
  vida e dano não letal em ped; e leitura de memória já usada (missões).
- UNVERIFIED: nunca executado por este projeto (vida 0, dano letal, vida de veículo,
  assentos 3+). Recusado sem allow_unverified=True (--allow-unverified).

`native.call` chama uma native da build pelo hash, com os argumentos conferidos pelo catálogo
(native_call.py). Ainda assim pode derrubar o jogo, e por isso só é anunciado com
allow_natives=True (--allow-natives). O servidor não pode enviar endereços.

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

import native_call as nc
from game_blips import MAX_BLIPS, STYLES as BLIP_STYLES, GameBlips
from game_hud import STYLES as HUD, GameHud
from game_prompts import BUTTONS, GameMenu, GamePrompts
from puppet_ctl import engine_heading
from vita_ui import UiError, UiProcess, hud_menu, hud_message, hud_prompt, ident, name as ui_name, notice, text as ui_text

GET_ENTITY_HEALTH, SET_ENTITY_HEALTH, DAMAGE_PED = 0x3C09F50, 0x3C13BE0, 0x4BD88B0
MAX_NPCS, MAX_VEHICLES, MAX_HEALTH, TIMEOUT, VEHICLE_TIMEOUT = 32, 16, 100_000, 5.0, 7.0
SPAWN_TIMEOUT = 8.0                                        # s, com streaming do modelo
GIVE_COLLECTION, LOADOUT = 0x4A87EA0, 0x066532DD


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
        self.block = None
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
        self.hud = GameHud(engine)
        # HUD do próprio jogo
        self.prompts = GamePrompts(engine, self.hud.calls)
        self.menu, self.blips = GameMenu(self.hud, self.prompts), GameBlips(engine, self.hud.calls)
        self.on_hud_event = lambda screen, element, kind: None
        self.menu.on_event = lambda *e: self.on_hud_event(*e)
        self.ops.update({"ui.notify": self.ui_notify, "ui.message": self.ui_message, "ui.message_cancel": self.ui_message_cancel,
                         "ui.spinner": self.ui_spinner, "ui.prompt": self.ui_prompt, "ui.prompt_hide": self.ui_prompt_hide,
                         "ui.menu": self.ui_menu, "ui.menu_hide": self.ui_menu_hide, "blip.create": self.blip_create,
                         "blip.update": self.blip_update, "blip.delete": self.blip_delete})
        if ui is not None:
            self.ops.update(ui.ops)  # janela acima do jogo; não toca na memória dele
        self.ops["ui.clear"] = self.ui_clear
        if allow_natives:
            if natives is None:
                natives = nc.load()
            self.natives = natives
            self.refs: dict[int, tuple[bytes, str]] = {}  # entidades devolvidas por natives
            self.next_ref = self.out_frame = 0
            self.ops["native.call"] = self.native_call

    def execute(self, op, args):
        """(ok, código de erro, valor). Nunca devolve ok sem a chamada ter rodado no jogo."""
        f = self.ops.get(op)
        if f is None:
            return False, "unsupported", None
        try:
            return True, "", f(args)
        except (CommandError, UiError, nc.NativeError) as e:
            return False, str(e), None
        except (OSError, KeyError, TypeError, ValueError, OverflowError, struct.error):
            return False, "adapter_error", None

    def cleanup(self):
        """Remove os NPCs criados por comandos (fim da sessão)."""
        for handle in list(self.handles):
            self.execute("entity.delete", {"handle": handle})
        if self.hud.spinning:
            self.execute("ui.spinner", {})
        try:
            self.menu.hide()
            self.prompts.close()
            self.blips.clear()
        except (OSError, BlockingIOError):
            pass  # jogo fechado ou ocupado
        if self.hud.objective:
            self.hud.clear_objective()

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

    def call(self, ped, func, args=b"", nargs=2, wide=False):
        """Chama func(ctx) com a referência de ped nos 2 primeiros slots; devolve o retorno (u64, ou 16 bytes)."""
        ticket = self.engine.post(ped, 1, func, bytes(16) + args, 0, nargs)
        if ticket is None:
            raise CommandError("game_busy")
        entry, done, skip = ticket
        end = time.monotonic() + TIMEOUT
        while time.monotonic() < end:
            d, s, _ = struct.unpack("<3Q", self.engine.p.g.read(entry + 0x38, 24))
            if d != done:
                return self.engine.p.g.read(entry + 0x70, 16) if wide else self.engine.p.q(entry + 0x70)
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

    def ui_notify(self, args):
        message, seconds = notice(args)
        self.on_hud(self.hud.message, message, seconds)

    def ui_message(self, args):
        style, texts, seconds, extra = hud_message(args)
        self.on_hud(lambda timeout: self.hud.feed(style, texts, seconds, timeout, **extra))
        return {"id": self.hud.last_id}

    def ui_message_cancel(self, args):
        if args.get("style") not in HUD:
            raise CommandError("invalid_command")
        ident_ = integer(args, "id", 1, 2**31 - 1)
        self.on_hud(lambda timeout: self.hud.cancel(args["style"], ident_, timeout))

    def ui_prompt(self, args):
        key, label, button, hold = hud_prompt(args, BUTTONS)
        if key.startswith("menu-"):
            raise CommandError("invalid_command")
        if self.menu.menu and button in GameMenu.LABELS:
            raise CommandError("busy")
        self.on_hud(lambda _t: self.prompts.show(key, label, button, hold, lambda: self.on_hud_event(key, "prompt", "click")))

    def ui_prompt_hide(self, args):
        key = ident(args.get("id"))
        self.on_hud(lambda _t: self.prompts.hide(key))

    def ui_menu(self, args):
        menu, labels = hud_menu(args)
        self.on_hud(lambda _t: self.menu.show(menu, labels))

    def ui_menu_hide(self, _args):
        self.on_hud(lambda _t: self.menu.hide())

    def ui_clear(self, args):
        if self.ui is not None:
            self.ui.clear(args)
        if self.menu.menu:
            self.ui_menu_hide(args)
        if self.prompts.shown:
            self.on_hud(lambda _t: self.prompts.clear())

    # ---- ícones do mapa ---------------------------------------------------
    @staticmethod
    def blip_look(args):
        return {"name": None if args.get("name") is None else ui_text(args["name"], 60),
                "sprite": None if args.get("sprite") is None else ui_name(args["sprite"]),
                "scale": None if args.get("scale") is None else num(args, "scale", 0.1, 5)}

    def blip_create(self, args):
        if args.get("style") not in BLIP_STYLES:
            raise CommandError("invalid_command")
        at, look = point(args), self.blip_look(args)
        if len(self.blips.blips) >= MAX_BLIPS:
            raise CommandError("limit")
        out = []
        self.on_hud(lambda _t: out.append(self.blips.create(args["style"], at, **look)) or out[0])
        return {"handle": out[0]}

    def blip_handle(self, args):
        handle = integer(args, "handle", 1, 2**53)
        if handle not in self.blips.blips:
            raise CommandError("invalid_handle")
        return handle

    def blip_update(self, args):
        handle, look = self.blip_handle(args), self.blip_look(args)
        at = point(args) if args.get("x") is not None else None
        self.on_hud(lambda _t: self.blips.update(handle, at, **look))

    def blip_delete(self, args):
        handle = self.blip_handle(args)
        self.on_hud(lambda _t: self.blips.delete(handle))

    def ui_spinner(self, args):
        self.on_hud(self.hud.spinner, ui_text(args.get("text", ""), 60, True))

    def on_hud(self, show, *args):
        self.me()
        try:
            shown = show(*args, TIMEOUT)
        except BlockingIOError:
            raise CommandError("game_busy") from None
        if shown == "limit":
            raise CommandError("limit")
        if shown is None:
            raise CommandError("game_timeout")  # jogo pausado: pode aparecer depois
        self.check(shown)

    def native_call(self, args):
        entry = self.natives.get(int(args["hash"], 16))
        if entry is None:
            raise CommandError("unknown_native")
        if why := nc.refusal(entry):
            raise CommandError(why)
        sig, ret = entry[4:6]
        values = args["args"]
        if not isinstance(values, list) or len(values) > nc.MAX_ARGS:
            raise CommandError("invalid_command")
        if sum(16 if t in "vPVOE" else 8 for t in sig) > 0x68:  # o mesmo limite, com ou sem entidade primeiro
            raise CommandError("too_large")
        p, me = self.engine.p, self.me()
        if self.block is None:
            block = p.alloc(0x1000)
            p.write(block, nc.THUNK)
            p.write(block + nc.COPY_AT, nc.COPY_REF)
            self.block = block
        # Uma chamada que estourou o prazo ainda pode gravar no quadro dela: os quadros se revezam.
        self.out_frame = (self.out_frame + 1) % nc.OUT_FRAMES
        outs_at = self.block + nc.OUT_AT + nc.OUT_FRAME * self.out_frame
        data, first, outs = nc.Args(self.refs, self.native_entity, self.native_reference, outs_at).encode(sig, values)
        target, slots = p.g.base + int(entry[0], 16), len(data) // 8
        if outs:
            p.write(outs_at, bytes(nc.OUT_FRAME))
        if first:
            raw = self.call(first, target, data[16:], slots, True)
        else:
            raw = self.call(me, self.block, struct.pack("<Q", target) + data, slots, True)
        result = nc.decode(ret, raw)
        if outs:
            frame = p.g.read(outs_at, nc.OUT_FRAME)
            result["out"] = [nc.decode_out(t, frame[0x10 * i:]) for i, t in enumerate(outs)]
        if ret in nc.ENTITY:
            result["ref"] = self.native_keep(raw, ret)
        return result

    def native_entity(self, kind, handle):
        if kind == "local_ped":
            return self.me(), "P"
        address = self.entity({"handle": handle})
        return address, "V" if self.handles[handle][2] == "vehicle" else "P"

    def native_reference(self, address):
        """Referência de 16 bytes feita pelo jogo, na thread dele."""
        return self.call(address, self.block + nc.COPY_AT, b"", 2, True)

    def native_keep(self, raw, cls):
        """Guarda a referência devolvida por uma native; 0 = nenhuma entidade."""
        if not any(raw[:8]):
            return 0
        self.next_ref += 1
        self.refs[self.next_ref] = raw, cls
        if len(self.refs) > nc.MAX_REFS:
            del self.refs[next(iter(self.refs))]
        return self.next_ref


class CommandWorker:
    """Executa em ordem, fora da thread de rede. send(dict) é chamado na thread deste worker."""

    def __init__(self, api: EngineApi, send):
        self.api, self.send = api, send
        self.queue: queue.Queue = queue.Queue(maxsize=64)
        self.closed = threading.Event()
        if api.ui is not None:
            api.ui.on_event = self.ui_event
        api.on_hud_event = lambda screen, element, kind: self.ui_event(
            {"screen": screen, "element": element, "kind": kind, "value": ""})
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
