"""Gera um seed de saves com a história concluída e sem missões (VITA_STORY_COMPLETE).

    python tools/story_save.py --seed <saves de origem> --out <saves novos> [--codec <clone do ViceForge>]

Parte de um save que já saiu do prólogo (seed-pos-prologo) e muda o JSAV de cada slot de história
(SARC0000..0015, a versão mais recente). Os nomes dos blocos e campos vêm do dicionário de hashes do
ViceForge; o significado foi conferido no jogo (docs/reverse-engineering.md, "História concluída"):

- ScriptFlow (d9851844): FlowStateSaveData.IsRunning = false (o grafo de história para) e saem do
  conjunto ativo os nós de missão (tipo 774944e5) e os nós ligados a conteúdo de missão.
- Discovery (940e954d): conteúdos de missão saem de Discovered/DiscoveryOrder e ficam com
  FlagState 128, como uma missão concluída (int_chase).
- 749dffa7: lista de conteúdo em andamento (948aee30) esvaziada.
- ScriptAmbientObjective (86572177): objetivos ativos esvaziados.
- ScriptGameCompletion (5299e475): as 104 missões da história com CompletionType 1.
- 6df5d2cf: UnlockItemPackedDataArray recebe os bits 2 (liberado) e 4 (visível) em todos os itens,
  inclusive unlock_flow_story000_story_complete.
- Com --position (o aeroporto do servidor): PlayerPed.Position (e528fe31),
  ScriptInitialSpawn.LastSavePosition (ec2a7ce9) e SourceContent/TargetContent zerados (c99f0815).
- Cabeçalho ASAV: título e porcentagem exibidos no menu de carregar.

O lacre (LZ4, cifra e assinatura) é o do ViceForge, chamado por tools/story_save.mjs. Nada é
gravado na origem.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "story_data_e95020b2.json"
HDR, DESC = 16, 20
FLOW, DISCOVERY, ACTIVE, OBJECTIVES, COMPLETION, UNLOCKS, PLAYER = (
    0xD9851844, 0x940E954D, 0x749DFFA7, 0x86572177, 0x5299E475, 0x6DF5D2CF, 0xE528FE31)
INITIAL_SPAWN, RESUME = 0xEC2A7CE9, 0xC99F0815
NO_GUID = "00000000-0000-0000-0000-000000000000"
UNLOCKED, VISIBLE, IDLE = 2, 4, 128


# --- JSAV v3: cabeçalho, 82 descritores {hash, flags, extra, offset, tamanho} e um JSON por bloco ---

def load(raw: bytes):
    import struct
    if raw[:4] != b"JSAV" or struct.unpack_from("<I", raw, 4)[0] != 3:
        raise ValueError("esperado JSAV v3")
    n = sum(struct.unpack_from("<2I", raw, 8))
    desc = [struct.unpack_from("<5I", raw, HDR + i * DESC) for i in range(n)]
    return desc, {d[0]: raw[d[3]:d[3] + d[4]] for d in desc}


def rebuild(raw: bytes, desc, blocks) -> bytes:
    """Mesma ordem e separadores; o tamanho pode mudar (o lacre regrava o cabeçalho ASAV)."""
    import struct
    out = bytearray(raw[: desc[0][3]])
    for k, d in enumerate(desc):
        gap = raw[d[3] + d[4]: desc[k + 1][3] if k + 1 < len(desc) else len(raw)]
        p = blocks[d[0]]
        struct.pack_into("<5I", out, HDR + k * DESC, d[0], d[1], d[2], len(out), len(p))
        out += p + gap
    out = bytes(out).rstrip(b"\0")
    return out + b"\0" * (-len(out) % 16)   # o documento é alinhado a 16 com zeros


def dump(o) -> bytes:
    return json.dumps(o, separators=(",", ":"), ensure_ascii=False).encode()


def inner(o, h):
    root = next(iter(o.values()))[f"$0x{h:08x}"]
    return root.get("$0x45a134ec", root)


def signed(v: int) -> int:
    return v - (1 << 32) if v >> 31 else v


def complete(raw: bytes, data: dict, position: tuple[float, float, float] | None = None) -> tuple[bytes, dict]:
    desc, blocks = load(raw)
    if rebuild(raw, desc, blocks).rstrip(b"\0") != raw.rstrip(b"\0"):
        raise ValueError("reconstrução idêntica falhou; formato não compreendido")
    missing = [f"{h:08x}" for h in (FLOW, DISCOVERY, ACTIVE, OBJECTIVES, COMPLETION, UNLOCKS) if h not in blocks]
    if missing:
        raise ValueError("blocos ausentes: " + ", ".join(missing))
    content = {int(x, 16) for v in data["mission_content"].values() for x in v}
    nodes = {int(x, 16) for x in data["flow_mission_nodes"] + data["flow_content_nodes"]}
    report = {}

    o = json.loads(blocks[FLOW])
    flow = inner(o, FLOW)["$0xb1c573d9"]
    flow["$0x34a340f1"]["$0x8ef931f5"] = False                       # IsRunning
    lst = flow["$0xaabfe8db"]                                         # FlowCommandSaveData
    flow["$0xaabfe8db"] = [x for x in lst if x["$0xe30a73b2"] & 0xFFFFFFFF not in nodes]
    report["flow_nodes_removed"] = len(lst) - len(flow["$0xaabfe8db"])
    blocks[FLOW] = dump(o)

    o = json.loads(blocks[DISCOVERY])
    d = inner(o, DISCOVERY)
    off = lambda x: int(x["$data"], 16) in content
    n = len(d["$0x78807d00"]) + len(d["$0x84a65919"])
    d["$0x78807d00"] = [x for x in d["$0x78807d00"] if not off(x)]   # Discovered
    d["$0x84a65919"] = [x for x in d["$0x84a65919"] if not off(x)]   # DiscoveryOrder
    report["discovered_removed"] = n - len(d["$0x78807d00"]) - len(d["$0x84a65919"])
    report["flags_idle"] = 0
    for x in d["$0xe7c7e525"]:                                        # FlagState
        if int(x["$0xacec22be"]["$data"], 16) in content and x["$0x56df0684"] != IDLE:
            x["$0x56df0684"] = IDLE
            report["flags_idle"] += 1
    blocks[DISCOVERY] = dump(o)

    o = json.loads(blocks[ACTIVE])
    inner(o, ACTIVE)["$0x948aee30"] = {"$content": "int64_array"}
    blocks[ACTIVE] = dump(o)

    o = json.loads(blocks[OBJECTIVES])
    inner(o, OBJECTIVES)["$0x94a3467d"] = []                          # ActiveAmbientObjectiveSaveData
    blocks[OBJECTIVES] = dump(o)

    o = json.loads(blocks[COMPLETION])
    done = inner(o, COMPLETION)["$0x7ed0c5af"]
    have = {int(x["$0xea0ddfb4"]["$data"], 16) for x in done}
    for m in sorted(int(x, 16) for x in data["mission_content"]["story"]):
        if m not in have:
            done.append({"$0xea0ddfb4": {"$data": f"0x{m:08x}"}, "$0x56a4ee91": 1})   # CompletionType
    report["completed"] = len(done)
    blocks[COMPLETION] = dump(o)

    o = json.loads(blocks[UNLOCKS])
    u = inner(o, UNLOCKS)
    packed = u["$0xd681b464"]["$data"]                                # UnlockItemPackedDataArray
    u["$0xd681b464"]["$data"] = [v | UNLOCKED | VISIBLE for v in packed]
    report["unlocks"] = len(packed)
    blocks[UNLOCKS] = dump(o)

    if position:
        point = dict(zip(("$x", "$y", "$z"), map(float, position)))
        o = json.loads(blocks[PLAYER])
        inner(o, PLAYER)["$0x0c928991"] = dict(point)                         # Position
        blocks[PLAYER] = dump(o)
        if INITIAL_SPAWN in blocks:
            o = json.loads(blocks[INITIAL_SPAWN])
            inner(o, INITIAL_SPAWN)["$0xdee94c27"]["$0x2118c848"] = dict(point)  # LastSavePosition
            blocks[INITIAL_SPAWN] = dump(o)
        if RESUME in blocks:                                                   # conteúdo onde o save foi feito
            o = json.loads(blocks[RESUME])
            r = inner(o, RESUME)["$0xd1537274"]
            r["$0xaa203bc7"] = {"$data": NO_GUID}                              # SourceContent
            r["$0x3e00c071"] = {"$data": NO_GUID}                              # TargetContent
            blocks[RESUME] = dump(o)
        report["position"] = list(position)

    out = rebuild(raw, desc, blocks)
    _, after = load(out)
    for p in after.values():
        json.loads(p)
    return out, report


def codec_dir(arg: str | None) -> Path:
    p = Path(arg or os.environ.get("VITA_SAVE_CODEC", ""))
    if not (p / "src" / "core" / "data" / "codec-tables.bin").is_file():
        raise SystemExit("informe --codec ou VITA_SAVE_CODEC: clone de github.com/jessy-lua/gta_vi_save_editor")
    return p


def node(*args) -> str:
    r = subprocess.run(["node", str(HERE / "story_save.mjs"), *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"story_save.mjs falhou: {r.stderr.strip()[-600:]}")
    return r.stdout.strip()


def slots(saves: Path):
    """Pasta da versão mais recente de cada slot de história SARCnnnn."""
    for slot in sorted(saves.rglob("SARC00*")):
        versions = [v for v in slot.iterdir() if v.is_dir() and v.name[:1] == "v" and v.name[1:].isdigit()]
        if versions:
            yield max(versions, key=lambda v: int(v.name[1:]))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=Path, required=True, help="pasta saves de origem (não é alterada)")
    ap.add_argument("--out", type=Path, required=True, help="pasta saves nova")
    ap.add_argument("--codec", help="clone do ViceForge (ou VITA_SAVE_CODEC)")
    ap.add_argument("--title", default="VITA - Historia concluida")
    ap.add_argument("--position", type=float, nargs=3, metavar=("X", "Y", "Z"),
                    help="nascimento do personagem (o VITA_AIRPORT_ENGINE do servidor)")
    ap.add_argument("--force", action="store_true", help="substitui --out se já existir")
    a = ap.parse_args()
    codec, data = codec_dir(a.codec), json.loads(DATA.read_text(encoding="utf-8"))
    if a.out.resolve() == a.seed.resolve():
        raise SystemExit("--out não pode ser a origem")
    if a.out.exists():
        if not a.force:
            raise SystemExit(f"{a.out} já existe (use --force)")
        shutil.rmtree(a.out)
    found = list(slots(a.seed))
    if not found:
        raise SystemExit(f"nenhum slot SARC em {a.seed}")
    shutil.copytree(a.seed, a.out)
    with tempfile.TemporaryDirectory() as tmp:
        for i, version in enumerate(found):
            plain, edited = Path(tmp, f"{i}.jsav"), Path(tmp, f"{i}.out.jsav")
            meta = json.loads(node("decode", codec, version, plain))
            out, report = complete(plain.read_bytes(), data, a.position)
            edited.write_bytes(out)
            target = a.out / version.relative_to(a.seed)
            node("seal", codec, version, edited, target, a.title, 100)
            print(json.dumps({"slot": meta["slot"], "from": meta["title"], **report}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
