"""Gera o catálogo de natives da build e95020b2 usado pela ponte, pelo host C# e pelas páginas.

Uso: python -I tools/build_native_catalog.py <natives.json> <commit> <fatos.json>

natives.json: NativeDB do ScriptHook VI (CC BY 4.0), só lido. fatos.json: saída de
tools/research/native_facts.py. Lê também tools/native_trials_e95020b2.json (ensaios no jogo) e
tools/native_inference_e95020b2.json (deduções de tools/research/native_infer.py, para as sem nome). Recusa a tabela se algum par hash/RVA divergir de natives_e95020b2.json.

Saídas:
  tools/native_catalog_e95020b2.json    [rva, nome, namespace, confiança, tipos, retorno, opções, nomes dos parâmetros, dedução]
  gamemodes/csharp/Host/Natives.g.cs    constantes por namespace das natives com nome
  docs/developers/natives-catalog.js    o mesmo, mais uso pelos scripts do jogo e fatos do código

Tipos (um por parâmetro): i int32, h hash de 32 bits, b bool, f float, q 64 bits, v Vector3,
P Ped, V Vehicle, O Object, E Entity; saída: I int, H hash, B bool, F float, W Vector3;
p ponteiro de estrutura, s texto do script, A 16 bytes que não são referência nem vetor. Retorno: n, b, i, h, f, q, v, P, V, O, E, A, X (mais de 16 bytes).
Opções: 1 alcança a thread de script corrente; 2 derrubou o jogo num ensaio.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_native_names import LEVELS, PE_TIMESTAMP, SOURCE  # noqa: E402

IN = {"int": "i", "Hash": "h", "BOOL": "b", "float": "f", "Vector3": "v", "Ped": "P", "Vehicle": "V", "Object": "O",
      "Entity": "E", "int*": "I", "Hash*": "H", "BOOL*": "B", "float*": "F", "Vector3*": "W", "const char*": "s"}
OUT = {"void": "n", "BOOL": "b", "int": "i", "Hash": "h", "float": "f", "Vector3": "v", "Ped": "P", "Vehicle": "V",
       "Object": "O", "Entity": "E"}
THREAD, CRASHED = 1, 2


def param(p, cells, evidence):
    t = p["type"]
    if t in IN:
        if cells != (2 if IN[t] in "vPVOE" else 1):
            return "A" if cells == 2 else "p"
        return IN[t]
    if t.endswith("*"):
        return "p"
    # identificadores (Cam, Blip, ...) e Any: pelo tamanho que o handler lê
    return "A" if cells == 2 else "q" if t == "Any" or "i64" in evidence else "i"


def result(t, cells):
    if t in OUT:
        return OUT[t]
    return "X" if cells > 2 else "A" if cells == 2 else "q" if t == "Any" else "i"


def convert(db, ours, facts, trials=None):
    trials = trials or {}
    out = {}
    for ns, group in db.items():
        for h, v in group.items():
            key = f"{int(h, 16):016x}"
            if int(h, 16) not in ours:
                continue
            vi = v["vi"]
            if key in out or ours[int(h, 16)] != int(vi["rva"], 16):
                raise ValueError(f"hash repetido ou RVA divergente: {key}")
            level = None
            if vi["confidence"] != "unnamed":
                level = LEVELS.index(vi["confidence"])
                if not re.fullmatch(r"[A-Z0-9_]{2,100}", v["name"]):
                    raise ValueError(f"nome inesperado: {v['name']!r}")
            if not re.fullmatch(r"[A-Z0-9_]{1,40}", ns):
                raise ValueError(f"namespace inesperado: {ns!r}")
            names = [p["name"] for p in v["params"]]
            if not all(re.fullmatch(r"\w{1,60}", n) for n in names) or len(vi["cells"]) != len(names):
                raise ValueError(f"parâmetros inesperados: {key}")
            sig = "".join(param(p, c, e) for p, c, e in zip(v["params"], vi["cells"], vi["param_evidence"]))
            f = facts.get(key, {})
            at, kinds = 0, []
            for t, c in zip(sig, vi["cells"]):
                kinds.append("A" if c == 2 and at in f.get("packed", ()) else t)
                at += c
            sig = "".join(kinds)
            out[key] = {"rva": ours[int(h, 16)], "name": v["name"] if level is not None else None,
                        "ns": None if ns == "_UNNAMED" else ns, "level": level, "sig": sig,
                        "ret": result(v["return_type"], vi["retc"]), "flags": flags(f, trials.get(key)), "params": names,
                        "sites": vi.get("call_sites", 0), "programs": vi.get("programs", 0),
                        "candidates": [c["name"] for c in vi.get("candidates", []) if re.fullmatch(r"[A-Z0-9_]{2,100}", c["name"])][:2] if level is None else [],
                        "comment": v["comment"] if level is None else "", "facts": f}
    return out


def flags(facts, trial):
    if trial and trial[0] == "x":
        return (THREAD if "thread" in facts else 0) | CRASHED
    # Executou fora da VM sem cair: a dependência encontrada por calls diretos tolera a ausência.
    return THREAD if "thread" in facts and not trial else 0


def likely(e, cat):
    """Uma linha para as sem nome: o que se deduziu, sem afirmar o nome."""
    d, out = e["d"], []
    if e["name"]:
        return None
    if d.get("m"):
        return "calculation: " + d["m"]
    if d.get("b") == ["nop"]:
        return "does nothing in this build"
    if d.get("p"):
        out.append(d["p"] + "_*")
    if d.get("w"):
        out.append("same state as " + ", ".join(cat[h]["name"] for h in d["w"][:2]))
    if d.get("u") and not d.get("w"):
        out.append("shares code with " + ", ".join(cat[h]["name"] for h in d["u"][0][1][:2]))
    if d.get("s"):
        out.append("mentions " + ", ".join(d["s"][:3]))
    if d.get("n"):
        out.append(("about " if d["n"][1] > 1 else "maybe about ") + d["n"][0])
    if d.get("t") or d.get("T"):
        out.append(("about " if d.get("t") else "maybe about ") + (d.get("t") or d["T"]))
    return "; ".join(out) or None


def related(cat):
    """{hash: [hashes]}: natives que tocam o mesmo campo ou global, ou usam a mesma função de comando."""
    by = {}
    for k, e in cat.items():
        f = e["facts"]
        keys = {("c", f.get("cmd"))} | {("f", x) for x in f.get("r", []) + f.get("w", []) if not x.endswith("+0x9c")}
        keys |= {("g", x) for x in f.get("gr", []) + f.get("gw", [])}
        for x in keys:
            by.setdefault(x, set()).add(k)
    out = {}
    for x, members in by.items():
        if 2 <= len(members) <= 6 and x[1] is not None:
            for k in members:
                out.setdefault(k, set()).update(members - {k})
    return {k: sorted(v, key=lambda h: (cat[h]["name"] is None, h))[:6] for k, v in out.items()}


WORDS = {"i": "int", "h": "uint (hash)", "b": "bool", "f": "float", "q": "long", "v": "Vector3", "P": "Ped", "V": "Vehicle",
         "O": "Object", "E": "Entity", "I": "out int", "H": "out hash", "B": "out bool", "F": "out float",
         "W": "out Vector3", "p": "struct", "s": "string", "A": "16 bytes", "n": "void", "X": "struct"}


def csharp(cat, commit):
    lines = ["// Gerado por tools/build_native_catalog.py; nao editar.",
             f"// Names and parameters: GTA VI NativeDB from ScriptHook VI ({SOURCE}, {commit}), CC BY 4.0, subset and",
             "// converted. Not confirmed by VITA unless docs/developers says so.", "namespace Vita.Server;", "",
             "/// <summary>Native hashes of build e95020b2, by namespace. Use with Player.CallNativeAsync; details in docs/developers/natives.html.</summary>",
             "public static class NativeHash", "{"]
    spaces = {}
    for k, e in cat.items():
        if e["name"]:
            spaces.setdefault(e["ns"] or "UNKNOWN", []).append((e["name"], k, e))
    for ns in sorted(spaces):
        lines += [f"    public static class {ns}", "    {"]
        for name, k, e in sorted(spaces[ns]):
            args = ", ".join(f"{WORDS[t]} {n}" for t, n in zip(e["sig"], e["params"]))
            note = " Needs a script thread: refused." if e["flags"] & THREAD else ""
            lines += [f"        /// <summary>({args}) : {WORDS[e['ret']]}. Name: {LEVELS[e['level']]}.{note}</summary>",
                      f"        public const ulong {'_' + name if name[0].isdigit() or name == ns else name} = 0x{k};"]
        lines += ["    }"]
    return "\n".join(lines + ["}", ""])


def main():
    commit = sys.argv[2]
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        sys.exit("commit inválido")
    with open(sys.argv[1], encoding="utf-8") as f:
        db = json.load(f)
    with open(sys.argv[3], encoding="utf-8") as f:
        facts = json.load(f)
    with open(os.path.join(HERE, "natives_e95020b2.json"), encoding="utf-8") as f:
        ours = {int(h, 16): int(r, 16) for h, r in json.load(f)["handlers"].items()}
    with open(os.path.join(HERE, "native_trials_e95020b2.json"), encoding="utf-8") as f:
        trials = json.load(f)
    cat = dict(sorted(convert(db, ours, facts, trials["results"]).items()))
    path = os.path.join(HERE, "native_inference_e95020b2.json")
    guess = {"measured": {}, "natives": {}}
    if os.path.exists(path):  # native_infer.py lê o catálogo: na primeira vez ainda não existe
        with open(path, encoding="utf-8") as f:
            guess = json.load(f)
    for k, e in cat.items():
        e["d"] = guess["natives"].get(k, {})
        e["likely"] = likely(e, cat)
    build = {"build_timestamp": PE_TIMESTAMP, "source": SOURCE, "commit": commit, "license": "CC BY 4.0", "levels": LEVELS}

    def write(path, text):
        with open(os.path.join(HERE, "..", *path), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    rows = ",\n".join(f'"{k}":' + json.dumps([f"{e['rva']:x}", e["name"], e["ns"], e["level"], e["sig"], e["ret"], e["flags"],
                                             e["params"], e["likely"]], separators=(",", ":")) for k, e in cat.items())
    write(("tools", "native_catalog_e95020b2.json"), json.dumps(build)[:-1] + ',\n"natives":{\n' + rows + "\n}}\n")
    write(("gamemodes", "csharp", "Host", "Natives.g.cs"), csharp(cat, commit))
    rel = related(cat)
    lines = []
    for k, e in cat.items():
        f = e["facts"]
        hexes = lambda xs: [f"{x:x}" for x in xs[:4]]  # noqa: E731
        code = {"c": f"{f['cmd']:x}" if f.get("cmd") else None, "r": f.get("r", [])[:5], "w": f.get("w", [])[:5],
                "gr": hexes(f.get("gr", [])), "gw": hexes(f.get("gw", [])), "n": f.get("size"), "t": f.get("thread")}
        code = {a: b for a, b in code.items() if b}
        row = {"e": trials["results"].get(k), "p": e["params"], "s": e["sig"], "t": e["ret"], "u": [e["sites"], e["programs"]], "f": code,
               "ns": e["ns"], "o": e["flags"], "k": e["candidates"], "m": e["comment"], "x": rel.get(k, []), "d": e["d"]}
        lines.append(f'"{k}":' + json.dumps({a: b for a, b in row.items() if b}, separators=(",", ":"), ensure_ascii=False))
    write(("docs", "developers", "natives-catalog.js"),
          "// Gerado por tools/build_native_catalog.py; não editar.\n"
          f"// GTA VI NativeDB from ScriptHook VI ({SOURCE}, {commit}), licensed under CC BY 4.0\n"
          "// (https://creativecommons.org/licenses/by/4.0/). Changed: subset of fields, converted to JS; \"f\" and \"x\" come from VITA's own analysis.\n"
          f"window.VITA_TRIAL_DATE = {json.dumps(trials['date'])};\n"
          f"window.VITA_MEASURED = {json.dumps(guess['measured'])};\n"
          "window.VITA_CATALOG = {\n" + ",\n".join(lines) + "\n};\n")
    print(json.dumps({"natives": len(cat), "named": sum(e["name"] is not None for e in cat.values()),
                      "thread": sum(e["flags"] & THREAD for e in cat.values()), "related": len(rel)}))


if __name__ == "__main__":
    main()
