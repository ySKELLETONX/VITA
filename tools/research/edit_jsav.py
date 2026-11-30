"""Edita um JSAV v3 descompactado preservando o tamanho total (so copias locais).

Reconstroi os payloads e os descritores {hash, flags, extra, offset, tamanho}.
O tamanho final e mantido igual ao original porque o titulo guarda o tamanho
descompactado em ASAV+0x1c: sobra vira espaco JSON; falta e compensada removendo
linhas de valor zero do banco de estatisticas (bloco 0635cbd9).

Edicoes (podem ser combinadas):
  --complete HASH      acrescenta {HASH: 1} ao bloco 5299e475 (hipotese: concluidas)
  --deactivate HASH    bloco 940e954d: retira HASH das listas e devolve estado 128
  --last-mission GUID / --resume-mission GUID|none   bloco c99f0815 (GUIDs de missao)
  --swap-node DE PARA  bloco d9851844: no ativo do grafo de Story000
  --clear-checkpoint   bloco 7e56d644: esvazia o blob (hipotese: checkpoint de missao)
  --clear-active       bloco 749dffa7: esvazia 948aee30 (conteudo em andamento)
  --position X Y Z     bloco e528fe31: posicao do personagem
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

HDR, DESC = 16, 20
STATS, DONE, CONTENT, CHARACTER, MISSION, FLOW = 0x0635CBD9, 0x5299E475, 0x940E954D, 0xE528FE31, 0xC99F0815, 0xD9851844


def load(raw: bytes):
    if raw[:4] != b"JSAV" or struct.unpack_from("<I", raw, 4)[0] != 3:
        raise ValueError("esperado JSAV v3")
    n = sum(struct.unpack_from("<2I", raw, 8))
    desc = [struct.unpack_from("<5I", raw, HDR + i * DESC) for i in range(n)]
    return desc, {d[0]: raw[d[3]:d[3] + d[4]] for d in desc}


def dump(o) -> bytes:
    return json.dumps(o, separators=(",", ":"), ensure_ascii=False).encode()


def body(blocks, h):
    o = json.loads(blocks[h])
    inner = next(iter(o.values()))[f"$0x{h:08x}"]
    return o, inner.get("$0x45a134ec", inner)


def rebuild(raw, desc, blocks) -> bytes:
    """Mantem os bytes separadores entre blocos e a ordem original."""
    out = bytearray(raw[: desc[0][3]])
    for k, d in enumerate(desc):
        gap = raw[d[3] + d[4]: desc[k + 1][3] if k + 1 < len(desc) else len(raw)]
        p = blocks[d[0]]
        struct.pack_into("<5I", out, HDR + k * DESC, d[0], d[1], d[2], len(out), len(p))
        out += p + gap
    return bytes(out)


def trim_stats(blocks, rows):
    """Remove linhas finais de valor zero da tabela int64 do banco."""
    o, inner = body(blocks, STATS)
    t = inner["$0x97232209"]
    arrs = [t[k]["$data"] for k in ("$0x92f37a48", "$0x4d20ff5b", "$0x46be9d78", "$0x450ce2f0")]
    done = 0
    for i in range(len(arrs[3]) - 1, -1, -1):
        if done == rows:
            break
        if arrs[3][i] == 0:
            for a in arrs:
                del a[i]
            done += 1
    blocks[STATS] = dump(o)


def fit(raw, desc, blocks) -> bytes:
    out = rebuild(raw, desc, blocks)
    while len(out) > len(raw):
        trim_stats(blocks, 16)
        out = rebuild(raw, desc, blocks)
    spare = len(raw) - len(out)
    if spare:
        blocks[STATS] = blocks[STATS][:-1] + b" " * spare + b"}"
        out = rebuild(raw, desc, blocks)
    assert len(out) == len(raw)
    return out


def main():
    def h32(v):
        return int(v, 16)

    ap = argparse.ArgumentParser()
    ap.add_argument("--file", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--complete", type=h32, action="append", default=[])
    ap.add_argument("--deactivate", type=h32, action="append", default=[])
    ap.add_argument("--last-mission")
    ap.add_argument("--resume-mission")
    ap.add_argument("--stat", nargs=3, action="append", default=[], metavar=("STAT", "ESCOPO", "VALOR"),
                    help="bloco 0635cbd9: estatistica (hash) por escopo (hash); a linha deve existir")
    ap.add_argument("--swap-node", nargs=2, type=h32, action="append", default=[], metavar=("DE", "PARA"),
                    help="bloco d9851844: troca um no ativo do grafo de historia")
    ap.add_argument("--clear-checkpoint", action="store_true", help="bloco 7e56d644: esvazia a lista 74b31be3")
    ap.add_argument("--flow-flag", nargs=2, action="append", default=[], metavar=("CAMPO", "true|false"),
                    help="bloco d9851844: campo booleano do cabecalho 34a340f1")
    ap.add_argument("--empty", default="", help="bisseccao: blocos por indice/faixa (ex. 39-64,66) com corpo {}")
    ap.add_argument("--nodes", help="bloco d9851844: substitui todo o conjunto ativo (hashes separados por virgula, vazio = nenhum)")
    ap.add_argument("--clear-active", action="store_true", help="bloco 749dffa7: esvazia 948aee30 (conteudo em andamento)")
    ap.add_argument("--position", type=float, nargs=3)
    a = ap.parse_args()
    raw = a.file.read_bytes()
    desc, blocks = load(raw)
    if rebuild(raw, desc, blocks) != raw:
        raise SystemExit("reconstrucao identica falhou; formato nao compreendido")
    before = dict(blocks)
    if a.complete:
        o, b = body(blocks, DONE)
        for h in a.complete:
            b["$0x7ed0c5af"].append({"$0xea0ddfb4": {"$data": f"0x{h:08x}"}, "$0x56a4ee91": 1})
        blocks[DONE] = dump(o)
    if a.deactivate:
        o, b = body(blocks, CONTENT)
        for h in a.deactivate:
            key = f"0x{h:08x}"
            for f in ("$0x78807d00", "$0x84a65919"):
                b[f] = [x for x in b[f] if x["$data"] != key]
            for x in b["$0xe7c7e525"]:
                if x["$0xacec22be"]["$data"] == key:
                    x["$0x56df0684"] = 128
        blocks[CONTENT] = dump(o)
    if a.last_mission or a.resume_mission:
        zero = "00000000-0000-0000-0000-000000000000"
        o, b = body(blocks, MISSION)
        for field, v in (("$0xaa203bc7", a.last_mission), ("$0x3e00c071", a.resume_mission)):
            if v:
                b["$0xd1537274"][field] = {"$data": zero if v == "none" else v}
        blocks[MISSION] = dump(o)
    if a.stat:
        o, b = body(blocks, STATS)
        names, scopes = ([x & 0xFFFFFFFF for x in b[k]["$data"]] for k in ("$0x50983a95", "$0xe93457ea"))
        for st, sc, val in a.stat:
            gi, si, hits = names.index(int(st, 16)), scopes.index(int(sc, 16)), 0
            for t in b.values():
                if not (isinstance(t, dict) and "$0x92f37a48" in t):
                    continue
                g, n, c, v = (t[k].get("$data", []) if isinstance(t[k], dict) else t[k]
                              for k in ("$0x92f37a48", "$0x4d20ff5b", "$0x46be9d78", "$0x450ce2f0"))
                for i in range(len(g)):
                    if g[i] == gi and c[i] == si and b["$0x592f1d24"]["$data"][n[i]] == 0:
                        v[i], hits = int(val, 0), hits + 1
            if hits != 1:
                raise SystemExit(f"estatistica {st}/{sc}: {hits} linhas")
        blocks[STATS] = dump(o)
    if a.nodes is not None:
        o, b = body(blocks, FLOW)
        ids = sorted((v - (1 << 32) if v >> 31 else v) for v in (int(x, 16) for x in a.nodes.split(",") if x))
        b["$0xb1c573d9"]["$0xaabfe8db"] = [{"$0xe30a73b2": i, "$0xfd24cf9c": 1, "$0x7c27f103": 0} for i in ids]
        blocks[FLOW] = dump(o)
    if a.clear_active:
        o, b = body(blocks, 0x749DFFA7)
        b["$0x948aee30"] = {"$content": "int64_array"}
        blocks[0x749DFFA7] = dump(o)
    if a.clear_checkpoint:
        o, b = body(blocks, 0x7E56D644)
        b["$0x74b31be3"] = []
        blocks[0x7E56D644] = dump(o)
    for field, val in a.flow_flag:
        o, b = body(blocks, FLOW)
        hdr = b["$0xb1c573d9"]["$0x34a340f1"]
        if "$0x" + field not in hdr:
            raise SystemExit("campo desconhecido " + field)
        hdr["$0x" + field] = val == "true"
        blocks[FLOW] = dump(o)
    if a.swap_node:
        o, b = body(blocks, FLOW)
        lst = b["$0xb1c573d9"]["$0xaabfe8db"]
        for src, dst in a.swap_node:
            hit = [x for x in lst if x["$0xe30a73b2"] & 0xFFFFFFFF == src]
            if len(hit) != 1:
                raise SystemExit(f"no {src:08x} nao esta ativo")
            hit[0]["$0xe30a73b2"] = dst - (1 << 32) if dst >> 31 else dst
        lst.sort(key=lambda x: x["$0xe30a73b2"])  # o titulo grava em ordem com sinal
        blocks[FLOW] = dump(o)
    for part in filter(None, a.empty.split(",")):
        lo, _, hi = part.partition("-")
        for k in range(int(lo), int(hi or lo) + 1):
            h = desc[k][0]
            o = json.loads(blocks[h])
            root = next(iter(o.values()))
            root[f"$0x{h:08x}"] = {"$0x45a134ec": {}} if "$0x45a134ec" in root[f"$0x{h:08x}"] else {}
            blocks[h] = dump(o)
    if a.position:
        o, b = body(blocks, CHARACTER)
        b["$0x0c928991"] = dict(zip(("$x", "$y", "$z"), a.position))
        blocks[CHARACTER] = dump(o)
    out = fit(raw, desc, blocks)
    _, after = load(out)
    for p in after.values():
        json.loads(p)
    a.out.write_bytes(out)
    print("blocos alterados:", [f"{h:08x}" for h in before if before[h] != after[h]], "tamanho", len(out))


if __name__ == "__main__":
    main()
