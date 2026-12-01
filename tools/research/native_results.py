"""Resume os registros dos ensaios em tools/native_trials_e95020b2.json.

Uso: python -I tools/research/native_results.py <data AAAA-MM-DD> <registro.jsonl> ...

Por hash: ["q", valor] consulta que executou; ["s", "antes -> depois"] ação conferida por leitura
independente; ["p", ...] ação que mudou algo, mas não para o valor pedido; ["n", ...] ação sem mudança
medida; ["x", ...] derrubou o jogo. Um retorno observado não prova que o nome de terceiros está certo.
"""
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# O que a leitura independente deu nas ações do ensaio de 01/12/2026 (a conta é de quem leu).
ACTIONS = {"SET_ENTITY_MAX_HEALTH 250": "p", "SET_VEHICLE_ENGINE_HEALTH 0.5": "p", "SET_VEHICLE_DOOR_OPEN porta 0": "n",
           "SET_VEHICLE_DOORS_SHUT": "n", "SET_VEHICLE_ALARM 1": "n", "SET_RAIN 0.7": "n", "SET_RAIN -1 (devolve)": "n",
           "FREEZE_ENTITY_POSITION + velocidade": "n", "GET_DRIVER_OF_VEHICLE": "q", "IS_VEHICLE_SEAT_FREE 0": "q",
           "apos CLEAR_PED_TASKS_IMMEDIATELY: em veiculo": "n", "GET_VEHICLE_PED_IS_USING -> GET_ENTITY_MODEL": "q",
           "SET_ENTITY_HEALTH 50": "p"}
ORDER = "nqps"


def text(v):
    return f"{v:.4g}" if isinstance(v, float) else json.dumps(v).replace('"', "")


def show(ret, v):
    if "raw" in v:
        n = int(v["raw"], 16)
        if ret == "f":
            v0 = struct.unpack("<f", struct.pack("<I", n & 0xFFFFFFFF))[0]
        elif ret == "b":
            v0 = bool(n & 0xFF)
        elif ret in "hq":
            v0 = f"0x{n & (0xFFFFFFFF if ret == 'h' else 2**64 - 1):x}"
        else:
            v0 = struct.unpack("<i", struct.pack("<I", n & 0xFFFFFFFF))[0]
        out = text(v0)
    elif "vec" in v:
        out = "(" + ", ".join(f"{x:.4g}" for x in v["vec"]) + ")"
    else:
        out = "ref" if v.get("ref") else "null"
    if v.get("out"):
        out += " out=" + ", ".join(text([round(x, 3) for x in o] if isinstance(o, list) else o) for o in v["out"])
    return out


def main():
    with open(os.path.join(HERE, "..", "native_catalog_e95020b2.json"), encoding="utf-8") as f:
        cat = json.load(f)["natives"]
    out = {}

    def put(h, kind, value):
        if h not in out or ORDER.find(kind) >= ORDER.find(out[h][0]):
            out[h] = [kind, value]
    for path in sys.argv[2:]:
        for line in open(path, encoding="utf-8"):
            r = json.loads(line)
            if "pair" in r:
                asked = r["asked"][-1] if isinstance(r["asked"], list) else r["asked"]
                same = abs(r["after"] - asked) <= abs(asked) * 0.02 + 1e-6
                kind = "s" if same else "n" if r["after"] == r["before"] else "p"
                put(r["set"], kind, f"{text(r['before'])} -> {text(r['after'])} ({text(asked)})")
            elif "check" in r:
                kind = ACTIONS.get(r["check"], "s")
                shown = f"{r['check']}: {text(r['before'])} -> {text(r['after'])}" if r["before"] != "" else f"{r['check']}: {text(r['after'])}"
                put(r["natives"][0], kind, shown)
            elif r.get("ok"):
                put(r["hash"], "q" if cat[r["hash"]][5] != "n" else "n", show(cat[r["hash"]][5], r["value"]) if cat[r["hash"]][5] != "n" else "")
            elif r.get("error") == "game_timeout":
                out[r["hash"]] = ["x", "game_timeout"]
    crashed = {h for h, v in out.items() if v[0] == "x"}
    with open(os.path.join(HERE, "..", "native_trials_e95020b2.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f'{{"date": "{sys.argv[1]}", "results": {{\n' + ",\n".join(f'"{h}":{json.dumps(v)}' for h, v in sorted(out.items())) + "\n}}\n")
    print(len(out), {k: sum(v[0] == k for v in out.values()) for k in "sqpnx"}, crashed, bool(re.match(r"\d{4}-\d\d-\d\d$", sys.argv[1])))


if __name__ == "__main__":
    main()
