"""Ensaia natives no jogo aberto, pelo mesmo caminho de native.call, e guarda o que voltou.

Uso: python -B tools/research/native_trial.py --pid N --facts fatos.json --log ensaio.jsonl [--phase a|b|c] [--seconds S]

  a  consultas (GET/IS/HAS/...) sem inteiros livres, sem gravação detectada nos fatos
  b  as mesmas com inteiros e hashes (sempre 0)
  d  sem nome, pequenas, sem gravação detectada, que só recebem uma entidade ou nada
  c  pares SET -> GET num NPC e num veículo criados para isso, e removidos no fim

Cada chamada é registrada ANTES de ser feita: se o jogo cair, a última linha sem resultado é a culpada.
Repetir o comando continua de onde parou. Não usar com outra ponte aberta no mesmo processo.
Resultado "executou e devolveu X" não prova que o nome está certo.
"""
import argparse
import json
import os
import re
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import native_call as nc  # noqa: E402
from player_teleport import Teleporter  # noqa: E402
from spawner import Spawner  # noqa: E402
from vehicles import Vehicles  # noqa: E402
from vita_bridge import local_pose  # noqa: E402
from vita_engine_api import EngineApi  # noqa: E402
from world_engine import WorldEngine  # noqa: E402

QUERY = re.compile(r"_?(GET|IS|HAS|DOES|CAN|ARE|WAS|COUNT)_")
LEVELS_OK = (0, 1, 2, 4, 5, 7)  # sem inferred-medium nem guide-order-conflict
SKIP = re.compile(r"NETWORK|SCRIPT|CLEAR|DELETE|RESET|REQUEST|CREATE")


def plan(cat, facts, phase):
    if phase == "d":
        for h, e in cat.items():
            f = facts.get(f"{h:016x}", {})
            if not e[1] and not nc.refusal(e) and e[4] in ("", "P", "E", "V") and e[5] in "bfv" and not f.get("w") and not f.get("gw") and f.get("size", 99) <= 45:
                yield h, "", e[4]
        return
    simple = "PEVbvfIHBFW" + ("ih" if phase == "b" else "")
    for h, e in cat.items():
        name, sig, ret = e[1], e[4], e[5]
        f = facts.get(f"{h:016x}", {})
        if not name or e[3] not in LEVELS_OK or nc.refusal(e) or not QUERY.match(name) or SKIP.search(name):
            continue
        if f.get("w") or f.get("gw") or not set(sig) <= set(simple) or ret == "n":
            continue
        if phase == "b" and not set(sig) & set("ih"):
            continue
        yield h, name, sig


class Trial:
    def __init__(self, a):
        self.engine = Teleporter(a.pid)
        g = self.engine.p.g
        self.vehicles = Vehicles(g, self.engine)
        self.api = EngineApi(self.engine, lambda: local_pose(g), lambda p: False, True, True,
                             vehicles=self.vehicles, spawner=Spawner(self.engine, self.vehicles), world=WorldEngine(self.engine))
        self.log_path = a.log
        self.done = {}
        if os.path.exists(a.log):
            for line in open(a.log, encoding="utf-8"):
                r = json.loads(line)
                if r.get("error") in ("game_timeout", "adapter_error"):
                    r.update(ok=False)
                if "start" in r:
                    self.done[r["start"], r["case"]] = None
                elif "hash" in r:
                    self.done[r["hash"], r["case"]] = r
        self.out = open(a.log, "a", encoding="utf-8")

    def write(self, r):
        self.out.write(json.dumps(r, ensure_ascii=False) + "\n")
        self.out.flush()
        os.fsync(self.out.fileno())

    def call(self, h, args, case="query", repeat=False):
        key = f"{h:016x}"
        if not repeat and (key, case) in self.done:
            return self.done[key, case]
        self.write({"start": key, "case": case})
        ok, error, value = self.api.execute("native.call", {"hash": key, "args": args})
        r = {"hash": key, "case": case, "ok": ok, "error": error, "value": value, "args": args}
        self.write(r)
        self.done[key, case] = r
        return r

    def args(self, sig, vehicle):
        _, (x, y, z), _ = local_pose(self.engine.p.g)
        pick = {"P": {"t": "local_ped"}, "E": {"t": "local_ped"}, "V": {"t": "entity", "v": vehicle}, "b": {"t": "int", "v": 1},
                "f": {"t": "float", "v": 1.0}, "v": {"t": "vec3", "v": [x, y, z]}, "i": {"t": "int", "v": 0}, "h": {"t": "int", "v": 0}}
        return [pick.get(t, {"t": "out"}) for t in sig]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--facts", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--phase", default="a", choices="abcd")
    ap.add_argument("--seconds", type=float, default=500)
    ap.add_argument("--vehicle-model", help="hash de 64 bits do modelo")
    a = ap.parse_args()
    t = Trial(a)
    cat = t.api.natives
    with open(a.facts, encoding="utf-8") as f:
        facts = json.load(f)
    end = time.monotonic() + a.seconds
    ped, veh = None, None
    try:
        _, (x, y, z), _ = local_pose(t.engine.p.g)
        ped = t.api.execute("npc.create", {"x": x + 3, "y": y + 3, "z": z})
        t.write({"npc": ped})
        ped = ped[2]["handle"] if ped[0] else None
        if a.vehicle_model:
            veh = t.api.execute("vehicle.create", {"model": a.vehicle_model, "x": x + 8, "y": y + 2, "z": z + 0.5})
            t.write({"vehicle": veh})
            veh = veh[2]["handle"] if veh[0] else None
        if a.phase in "abd":
            for h, name, sig in plan(cat, facts, a.phase):
                if time.monotonic() > end:
                    break
                if "V" in sig and veh is None:
                    continue
                if t.call(h, t.args(sig, veh))["error"] in ("game_timeout", "adapter_error"):
                    print("parou em", f"{h:016x}", name)
                    break
        else:
            pairs(t, cat, ped, veh)
    finally:
        for handle in (ped, veh):
            if handle:
                print("remove", t.api.execute("entity.delete", {"handle": handle}))
    ok = sum(1 for r in t.done.values() if r and r["ok"])
    print(len(t.done), "chamadas,", ok, "ok,", [k for k, r in t.done.items() if r is None], "sem resposta")


VALUES = {"SET_PED_MAX_HEALTH": 350, "SET_PED_ACCURACY": 37, "SET_PED_MONEY": 123, "SET_ENTITY_LOD_DIST": 321,
          "SET_PED_COMBAT_RANGE": 2, "SET_PED_COMBAT_MOVEMENT": 1, "SET_VEHICLE_ENGINE_HEALTH": 0.5, "SET_VEHICLE_BODY_HEALTH": 0.5,
          "SET_VEHICLE_PETROL_TANK_HEALTH": 0.5, "SET_ENTITY_HEADING": 1.0, "SET_ENTITY_VISIBLE": 0, "SET_ENTITY_CAN_BE_DAMAGED": 0,
          "SET_STAMINA_DEPLETION_MULTIPLIER": 0.5, "SET_STAMINA_RECHARGE_MULTIPLIER": 2.0, "SET_BLOCKING_OF_NON_TEMPORARY_EVENTS": 1,
          "SET_ACCURACY_AGAINST_LOCAL_PLAYER_MODIFIER": 0.5, "SET_PED_TO_PLAYER_WEAPON_DAMAGE_MODIFIER": 0.5,
          "SET_TOTAL_PED_DAMAGE_FROM_AI": 12.0, "SET_VEHICLE_TYRES_CAN_BURST": 0, "SET_PED_DAMAGE_CLEANLINESS": 2,
          "SET_PED_DESIRED_MOVE_BLEND_RATIO": 1.0, "SET_PED_CONFIG_FLAG": (6, 1), "SET_COMBAT_FLOAT": (0, 0.5)}
QUERIES = ("GET_", "IS_")


def as_float(raw):
    return struct.unpack("<f", struct.pack("<I", int(raw, 16) & 0xFFFFFFFF))[0]


def pairs(t, cat, ped, veh):
    by = {re.sub("^_", "", e[1]): h for h, e in cat.items() if e[1]}
    for name, value in VALUES.items():
        read = next((by[q + name[4:]] for q in QUERIES if q + name[4:] in by), None)
        e = cat[by[name]]
        handle = veh if e[4][0] == "V" else ped
        if read is None or handle is None or nc.refusal(e):
            continue
        ent = {"t": "entity", "v": handle}
        vals = list(value) if isinstance(value, tuple) else [value]
        typed = [{"t": "float" if k == "f" else "int", "v": v} for k, v in zip(e[4][1:], vals)]
        before = t.call(read, [ent, *typed[:-1]], name + ":before", True)
        t.call(by[name], [ent, *typed], name + ":set", True)
        time.sleep(0.5)
        after = t.call(read, [ent, *typed[:-1]], name + ":after", True)
        show = lambda r: r["error"] or (as_float(r["value"]["raw"]) if cat[read][5] == "f" else int(r["value"]["raw"], 16))  # noqa: E731
        t.write({"pair": name, "read": f"{read:016x}", "set": f"{by[name]:016x}", "asked": value, "before": show(before), "after": show(after)})
        print(name, value, show(before), "->", show(after), flush=True)


if __name__ == "__main__":
    main()
