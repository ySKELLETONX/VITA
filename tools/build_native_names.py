"""Gera docs/developers/natives-names.js com os nomes de terceiros do ScriptHook VI.

Uso: python -I tools/build_native_names.py <native_table_full.json> <commit de origem>

Só entram hash, nome, namespace e confiança declarada; nada do arquivo é executado.
Recusa a tabela se a build ou algum par hash/RVA divergir de natives_e95020b2.json.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PE_TIMESTAMP = 1794606036
SOURCE = "https://github.com/modpapi/scripthook-vi"
LEVELS = ("verified-high", "verified-medium", "verified-descriptive", "verified-deny", "corroborated",
          "inferred-high", "inferred-medium", "guide", "guide-order-conflict")


def convert(table, ours):
    """{hash: [nome, namespace, índice em LEVELS]}; ours: {hash: rva} da build."""
    if table["build"]["pe_timestamp"] != PE_TIMESTAMP:
        raise ValueError("outra build")
    out, checked = {}, set()
    for name, v in table["natives"].items():
        h = int(v["id"], 16)
        if h not in ours:
            continue
        if h in checked or ours[h] != int(v["rva"], 16):
            raise ValueError(f"hash repetido ou RVA divergente: {h:016x}")
        checked.add(h)
        if v["confidence"] == "unnamed":
            continue
        if v["confidence"] not in LEVELS or not re.fullmatch(r"[A-Z0-9_]{2,100}", name):
            raise ValueError(f"entrada inesperada: {name!r}")
        if not re.fullmatch(r"[A-Z0-9_]{1,40}", v["namespace"]):
            raise ValueError(f"namespace inesperado: {v['namespace']!r}")
        out[f"{h:016x}"] = [name, v["namespace"], LEVELS.index(v["confidence"])]
    return dict(sorted(out.items())), len(checked)


def main():
    commit = sys.argv[2]
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        sys.exit("commit inválido")
    with open(sys.argv[1], encoding="utf-8") as f:
        table = json.load(f)
    with open(os.path.join(HERE, "natives_e95020b2.json"), encoding="utf-8") as f:
        ours = {int(h, 16): int(r, 16) for h, r in json.load(f)["handlers"].items()}
    names, checked = convert(table, ours)
    data = {"source": SOURCE, "commit": commit, "license": "CC BY 4.0", "levels": LEVELS, "names": names}
    path = os.path.join(HERE, "..", "docs", "developers", "natives-names.js")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("// Gerado por tools/build_native_names.py; não editar.\n"
                f"// GTA VI NativeDB from ScriptHook VI ({SOURCE}, {commit}), licensed under CC BY 4.0\n"
                "// (https://creativecommons.org/licenses/by/4.0/). Changed: subset of fields, converted to JS.\n"
                "window.VITA_NAMES = ")
        f.write(json.dumps(data, separators=(",", ":")).replace('],"', '],\n"') + ";\n")
    print(json.dumps({"names": len(names), "hash_rva_checked": checked}))


if __name__ == "__main__":
    main()
