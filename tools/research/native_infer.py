"""Deduz, sem executar nada, para que serve cada native sem nome (build e95020b2...).

Uso: python -I -B tools/research/native_infer.py <game_scarlett_master.exe> <fatos.json> <script_hashes.tsv> <matematica.json>
Grava tools/native_inference_e95020b2.json e imprime a precisão de cada método, medida escondendo nomes conhecidos.

  p  prefixo do nome: dentro de um bloco os handlers vêm em ordem alfabética do nome interno, então o
     que está entre dois nomes que dividem um prefixo também o tem
  b  comportamento exato de funções curtas: ["nop"], ["const", valor], ["get", campo, bit ou tamanho],
     ["set", campo, bit ou tamanho], ["gget", global], ["gset", global], ["jump", função]
  t, T  assunto (namespace) pelas funções internas em comum com natives nomeadas, e as mais parecidas
  n  [assunto, sinais] para quem não tem t nem T: quantos de três sinais de posição concordam (seção do bloco,
     código vizinho do comando, globais e funções quase exclusivos de um namespace), sem empate entre eles
  w  natives com nome que leem ou gravam exatamente o mesmo campo e bit
  m  operação matemática exata, identificada por native_math.py ao executar o handler com valores conhecidos
  s  textos e hashes com nome dentro do código (até 2 níveis), só os que aparecem em no máximo 5 natives
  u  funções internas que ela chama diretamente e quem mais as chama: ["função", [natives com nome]]
  l  textos que os scripts do jogo passam perto da chamada, só os que aparecem com no máximo 3 natives
"""
import bisect
import collections
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
from build_native_reference import RESOLVERS  # noqa: E402
from native_facts import LOCK, RIP, UNLOCK, Facts  # noqa: E402

ORDERED = (0, 1, 4)          # nomes usados como régua da ordem
NEAR_MIN = 0.15
TIERS = ((0.6, 0.35), (0.45, 0.12))   # (fração dos votos, semelhança da mais próxima): assunto provável e possível
SIZES = {"byte": "8 bits", "word": "16 bits", "dword": "32 bits", "qword": "64 bits", "xmmword": "128 bits"}


def prefix(a, b):
    out = []
    for x, y in zip(a.split("_"), b.split("_")):
        if x != y:
            break
        out.append(x)
    return out


def blocks(root):
    with open(os.path.join(root, "docs", "developers", "natives-data.js"), encoding="utf-8") as f:
        t = f.read()
    return [[r[0] for r in g["rows"]] for g in json.loads(t[t.index("= ") + 2:].rstrip().rstrip(";"))["groups"] if not g.get("other")]


def prefixes(groups, cat):
    out, tests = {}, {"order": collections.Counter(), "guide": collections.Counter()}
    bare = lambda h: cat[h][1].lstrip("_")  # noqa: E731
    for rows in groups:
        idx = [i for i, h in enumerate(rows) if cat[h][1] and cat[h][3] in ORDERED]
        for i, h in enumerate(rows):
            j = bisect.bisect_left(idx, i)
            same = j < len(idx) and idx[j] == i
            lo, hi = j - 1, j + 1 if same else j
            if not 0 <= lo < hi < len(idx):
                continue
            p = prefix(bare(rows[idx[lo]]), bare(rows[idx[hi]]))
            if not p:
                continue
            if cat[h][1] is None:
                out[h] = "_".join(p)
            elif same or cat[h][3] == 7:  # nomes "guide" não foram aceitos pela ordem: teste independente
                kind = "order" if same else "guide"
                tests[kind][len(p[:3]), bare(h).split("_")[:len(p)] == p] += 1
    return out, tests


def follow(facts, rva):
    """Segue funções que são um único salto."""
    for _ in range(4):
        body = facts.body(rva) if rva else []
        if len(body) == 1 and body[0][2] == "jmp" and body[0][3].startswith("0x"):
            rva = int(body[0][3], 16)
        else:
            break
    return rva


def empty(facts, handler):
    """O handler só trava e solta o mutex, sem ler argumentos nem gravar retorno."""
    if set(facts.calls(handler)) - {LOCK, UNLOCK}:
        return False
    inside = [(m, o) for _, _, m, o in facts.body(handler)]
    reads = [o for m, o in inside if "ptr [" in o and "[rsp" not in o and "[rcx + 0x10]" not in o]
    return all(o.startswith(("qword ptr [rax], rcx", "rax, qword ptr [r")) for o in reads) and len(reads) <= 2


def words_in_code(facts, cat, data, known):
    """{hash: textos e nomes de hash} alcançados pelo comando em até 2 níveis."""
    img, cache = facts.img, {}

    def scan(rva):
        if rva in cache:
            return cache[rva]
        cache[rva] = out = set()
        for at, size, m, o in facts.body(rva):
            x = re.search(r"lea \w+, \[rip ([+-]) (0x[0-9a-f]+)\]", m + " " + o)
            if x:
                target = at + size + int(x[2], 16) * (1 if x[1] == "+" else -1)
                try:
                    raw = img.d[img.off(target):img.off(target) + 64]
                except ValueError:
                    continue
                s = re.match(rb"[A-Za-z][A-Za-z0-9_ .:%/()-]{4,60}\0", raw)
                if s:
                    out.add("\"" + s[0][:-1].decode() + "\"")
            for imm in re.findall(r"(?:, |^)0x([0-9a-f]{7,8})$", o):
                name = known.get(int(imm, 16))
                if name and m in ("mov", "cmp"):
                    out.add(name)
        return out
    reach = {}
    for h in cat:
        cmd = follow(facts, data[h]["cmd"]) if h in data and data[h]["cmd"] else None
        if cmd:
            near = {cmd, *[c for c in facts.calls(cmd) if c not in (LOCK, UNLOCK) and c not in RESOLVERS][:20]}
            reach[h] = set().union(*(scan(c) for c in near))
    count = collections.Counter(w for s in reach.values() for w in s)
    return {h: sorted(w for w in s if count[w] <= 5)[:5] for h, s in reach.items() if any(count[w] <= 5 for w in s)}


def users(facts, cat, data):
    """{hash: [[função, [natives com nome que também a chamam]]]}, só funções chamadas por até 25 natives."""
    by = collections.defaultdict(set)
    for h in cat:
        cmd = follow(facts, data[h]["cmd"]) if h in data and data[h]["cmd"] else None
        if cmd:
            for c in {cmd, *facts.calls(cmd)}:
                if c not in (LOCK, UNLOCK) and c not in RESOLVERS:
                    by[c].add(h)
    out = collections.defaultdict(list)
    for c, members in by.items():
        if 2 <= len(members) <= 25:
            named = sorted((h for h in members if cat[h][1]), key=lambda h: (cat[h][3] > 5, cat[h][1]))
            for h in members:
                if cat[h][1] is None and named:
                    out[h].append((len(members), f"{c:x}", named[:3]))
    return {h: [[c, n] for _, c, n in sorted(v)[:3]] for h, v in out.items()}


class Place:
    """Assunto pela posição. Nunca usa o nome da própria native, para poder ser medido nas que têm nome."""

    def __init__(self, facts, cat, data, groups):
        self.cat, self.groups = cat, groups
        self.where = {h: (rows, i) for rows in groups for i, h in enumerate(rows)}
        self.cmd = {h: follow(facts, data[h]["cmd"]) for h in cat if h in data and data[h]["cmd"]}
        self.code = sorted((r, h) for h, r in self.cmd.items() if cat[h][1])
        self.feat, self.by, seen = {}, collections.defaultdict(list), {}

        def globs(rva):
            if rva not in seen:
                seen[rva] = {("g", at + n + int(x[2], 16) * (1 if x[1] == "+" else -1))
                             for at, n, m, o in facts.body(rva) if m[0] not in "jc" and (x := RIP.search(o))}
            return seen[rva]
        for h, rva in self.cmd.items():
            calls = [c for c in facts.calls(rva) if c not in (LOCK, UNLOCK) and c not in RESOLVERS]
            self.feat[h] = {("f", c) for c in [rva, *calls]}.union(*(globs(c) for c in [rva, *calls[:12]]))
            if cat[h][1]:
                for x in self.feat[h]:
                    self.by[x].append(h)

    def section(self, h):
        if h not in self.where:
            return None
        rows, i = self.where[h]
        good = lambda o: self.cat[o][1] and self.cat[o][3] in ORDERED  # noqa: E731
        lo = next((o for o in reversed(rows[:i]) if good(o)), None)
        hi = next((o for o in rows[i + 1:] if good(o)), None)
        return self.cat[lo][2] if lo and hi and self.cat[lo][2] == self.cat[hi][2] else None

    def code_near(self, h):
        if h not in self.cmd:
            return None
        rva = self.cmd[h]
        at = bisect.bisect_left(self.code, (rva, ""))
        close = sorted((abs(r - rva), o) for r, o in self.code[max(0, at - 3):at + 3] if o != h)[:2]
        ns = {self.cat[o][2] for _, o in close}
        return ns.pop() if len(close) == 2 and close[1][0] <= 0x1000 and len(ns) == 1 else None

    def exclusive(self, h):
        best = None
        for x in self.feat.get(h, ()):
            votes = collections.Counter(self.cat[o][2] for o in self.by[x] if o != h)
            total = sum(votes.values())
            if total >= 3:
                ns, n = votes.most_common(1)[0]
                if n / total >= 0.9:
                    best = max(best or (0, 0, ""), (n / total, total, ns))
        return best and best[2]

    def read(self, h):
        votes = collections.Counter(ns for ns in (self.section(h), self.code_near(h), self.exclusive(h)) if ns).most_common(2)
        if not votes or len(votes) == 2 and votes[0][1] == votes[1][1]:
            return None
        return list(votes[0])


class Behaviour:
    """Só funções sem desvio além do teste de nulo: o que não se encaixa fica sem resposta."""

    def __init__(self, facts):
        self.f = facts

    def read(self, rva, handler):
        body = [x for x in self.f.body(rva)]
        ops = [(m, o) for _, _, m, o in body]
        if not ops or ops[-1][0] != "ret" or len(ops) > 30:
            if len(ops) == 1 and ops[0][0] == "jmp" and ops[0][1].startswith("0x"):
                return self.read(int(ops[0][1], 16), handler)
            return None
        real = [(m, o) for m, o in ops if m not in ("push", "pop", "ret", "nop", "int3", "vzeroupper") and not re.match(r"(sub|add) rsp|(add|sub)$", m + " " + o) and not (m in ("sub", "add") and o.startswith("rsp"))]
        if not real:
            return ["nop"]
        if len(real) == 1 and not any(m == "call" for m, _ in real):
            m, o = real[0]
            x = re.fullmatch(r"(?:eax|al|rax), (0x[0-9a-f]+|\d+)", o)
            if m == "mov" and x:
                return ["const", int(x[1], 0)]
            if m == "xor" and o in ("eax, eax", "al, al"):
                return ["const", 0]
            if m == "vxorps" and o.startswith("xmm0, xmm0"):
                return ["const", 0]
        calls = [int(o, 16) for m, o in real if m == "call" and o.startswith("0x")]
        if any(m == "call" and not o.startswith("0x") for m, o in real) or len(calls) > 2:
            return None
        if calls and calls[0] in RESOLVERS:
            at = [i for i, (m, o) in enumerate(ops) if m == "call"]
            if len(calls) == 1:
                return self.field(ops[at[0] + 1:], RESOLVERS[calls[0]])
            # entidade -> identificador em +0x9c -> função que devolve o componente -> um campo dele
            between = [o for m, o in ops[at[0] + 1:at[1]] if m == "mov" and "ptr [" in o]
            if calls[1] not in RESOLVERS and len(between) == 1 and re.fullmatch(r"ecx, dword ptr \[rax \+ 0x9c\]", between[0]):
                return self.field(ops[at[1] + 1:], f"C{calls[1]:x}")
            return None
        if calls:
            return None
        return self.globe(body, real)

    @staticmethod
    def field(tail, cls):
        """Depois de achar a entidade ou o componente (em rax): um único campo lido ou gravado."""
        if sum(m[0] == "j" for m, _ in tail) > 2:
            return None
        ents, touched, stored, bit = {"rax"}, [], [], None
        for m, o in tail:
            mv = re.fullmatch(r"(r\w+), (r\w+)", o)
            if m == "mov" and mv and mv[2] in ents:
                ents.add(mv[1])
                continue
            x = re.search(r"(byte|word|dword|qword|xmmword) ptr \[(r\w+) \+ (0x[0-9a-f]+)\]", o)
            if not x or x[2] not in ents:
                if re.search(r"ptr \[(?!rsp)", o):
                    return None
                continue
            store = x.start() == 0 and m not in ("cmp", "test", "bt")
            (stored if store else touched).append((x[3], x[1]))
            imm = re.search(r", (0x[0-9a-f]+|\d+)$", o)
            if m in ("test", "and", "or") and imm and bin(int(imm[1], 0)).count("1") == 1:
                bit = int(imm[1], 0).bit_length() - 1
            if m == "bt" and imm:
                bit = int(imm[1], 0)
        fields = {f for f, _ in touched + stored}
        if len(fields) != 1 or fields & {"0x9c"}:
            return None
        field, size = (stored or touched)[0]
        if not stored:  # um shr/and isola o bit
            masks = [o for m, o in tail if m == "and" and re.fullmatch(r"\w+, 1", o)]
            shifts = [re.fullmatch(r"\w+, (0x[0-9a-f]+|\d+)", o) for m, o in tail if m == "shr"]
            if bit is None and masks and len(shifts) == 1 and shifts[0]:
                bit = int(shifts[0][1], 0)
        elif bit is None:
            masks = [int(o.split(", ")[1], 0) for m, o in tail if m == "mov" and re.fullmatch(r"e\w+, 0x[f][0-9a-f]{7}", o)]
            free = [~v & 0xFFFFFFFF for v in masks]
            if len(free) == 1 and bin(free[0]).count("1") == 1:
                bit = free[0].bit_length() - 1
        return ["set" if stored else "get", cls + "+" + field, f"bit {bit}" if bit is not None else SIZES[size]]

    @staticmethod
    def globe(body, real):
        mems = [(a, n, m, o) for a, n, m, o in body if re.search(r"ptr \[", o) and "[rsp" not in o]
        if len(mems) != 1 or len(real) > 8 or any(m[0] == "j" for m, _ in real):
            return None
        a, n, m, o = mems[0]
        x = re.search(r"(byte|word|dword|qword|xmmword) ptr \[rip ([+-]) (0x[0-9a-f]+)\]", o)
        if not x:
            return None
        target = a + n + int(x[3], 16) * (1 if x[2] == "+" else -1)
        return ["gset" if x.start() == 0 and m not in ("cmp", "test") else "gget", f"{target:x}", SIZES[x[1]]]


def vectors(facts, cat, data):
    """{hash: {função interna: peso}}: calls diretos até 3 níveis a partir do comando, pesados pela raridade."""
    sets, memo = {}, {}

    def callees(rva):
        if rva not in memo:
            memo[rva] = {c for c in facts.calls(rva) if c not in (LOCK, UNLOCK) and c not in RESOLVERS}
        return memo[rva]
    for h in cat:
        cmd = follow(facts, data[h]["cmd"]) if h in data and data[h]["cmd"] else None
        if not cmd:
            continue
        level, seen = {cmd}, {cmd: 1.0}
        for depth in (1, 2):
            level = {c for r in level for c in callees(r)} - set(seen)
            if len(level) > 80:
                level = set()
            seen.update({c: 1.0 / (depth + 1) for c in level})
        sets[h] = seen
    count = collections.Counter(c for s in sets.values() for c in s)
    total = len(sets)
    return {h: {c: w * math.log(total / count[c]) for c, w in s.items() if 2 <= count[c] <= 120} for h, s in sets.items()}


def neighbours(vec):
    where = collections.defaultdict(list)
    for h, v in vec.items():
        for c in v:
            where[c].append(h)
    norm = {h: math.sqrt(sum(x * x for x in v.values())) or 1 for h, v in vec.items()}

    def near(h, allowed):
        score = collections.Counter()
        for c, w in vec[h].items():
            for o in where[c]:
                if o != h and o in allowed:
                    score[o] += w * vec[o][c]
        return sorted(((s / norm[h] / norm[o], o) for o, s in score.items()), reverse=True)[:6]
    return near


def topic(found, cat):
    """(namespace, fração dos pontos) pelos vizinhos."""
    votes = collections.Counter()
    for s, o in found:
        votes[cat[o][2]] += s
    if not votes:
        return None, 0, 0
    ns, v = votes.most_common(1)[0]
    return ns, v / sum(votes.values()), found[0][0]


def tier(ns, share, best):
    for n, (s, b) in enumerate(TIERS):
        if ns and share >= s and best >= b:
            return ns, n
    return None, 0


def literals(path, cat, names):
    out = collections.defaultdict(list)
    with open(path, encoding="utf-8") as f:
        next(f)
        for line in f:
            _, _, name, sites, programs, alike, natives, _ = line.rstrip("\n").split("\t")
            users = [n for n in natives.split(",") if n != "-"]
            if not users or len(users) > 3 or int(alike) > 1 or not re.fullmatch(r"\w{4,48}", name):
                continue
            for u in users:
                h = u[3:].lower() if u.startswith("_0x") else names.get(u)
                if h in cat and cat[h][1] is None and set(cat[h][4]) & set("hiq"):
                    out[h].append((len(users), -int(sites), name))
    return {h: [n for _, _, n in sorted(v)[:4]] for h, v in out.items()}


def main():
    root = os.path.join(HERE, "..", "..")
    with open(os.path.join(HERE, "..", "native_catalog_e95020b2.json"), encoding="utf-8") as f:
        cat = json.load(f)["natives"]
    with open(sys.argv[2], encoding="utf-8") as f:
        data = json.load(f)
    facts = Facts(sys.argv[1])
    report = {}
    pre, tests = prefixes(blocks(root), cat)
    for kind, c in tests.items():
        report["prefix_" + kind] = {n: [c[n, True], c[n, True] + c[n, False]] for n in (1, 2, 3)}
    behaviour, b = {}, Behaviour(facts)
    agree = collections.Counter()
    for h, e in cat.items():
        f = data.get(h)
        got = b.read(follow(facts, f["cmd"]), f["rva"]) if f and f["cmd"] else ["nop"] if f and empty(facts, f["rva"]) else None
        # stub que devolve um valor fixo: só trava, grava o retorno e solta
        if f and not f["cmd"] and not got and not [c for c in facts.calls(f["rva"]) if c not in (LOCK, UNLOCK)]:
            fixed = [x for _, _, m, o in facts.body(f["rva"]) if m == "mov" and (x := re.fullmatch(r"(?:byte|dword|qword) ptr \[rax\], (0x[0-9a-f]+|\d+)", o))]
            if len(fixed) == 1:
                got = ["const", int(fixed[0][1], 0)]
        if got:
            behaviour[h] = got
            if e[1] and got[0] in ("get", "set"):
                verb = e[1].lstrip("_").split("_")[0]
                if verb in ("GET", "IS", "HAS", "DOES", "CAN", "WAS") or verb == "SET":
                    agree[got[0], (verb == "SET") == (got[0] == "set")] += 1
    report["behaviour_verb"] = {k: [agree[k, True], agree[k, True] + agree[k, False]] for k in ("get", "set")}
    # Um campo raro tocado por poucas natives: quem o grava e quem o lê tratam do mesmo estado.
    touch = collections.defaultdict(set)
    for h, f in data.items():
        if h in cat:
            for x in f["r"] + f["w"]:
                if not x.endswith("+0x9c") and not re.fullmatch(r"[A-Z]\+0x[0-9a-f]{2}", x):
                    touch["f", x].add(h)
            for x in f["gr"] + f["gw"]:
                touch["g", x].add(h)
    for h, g in behaviour.items():
        if g[0] in ("get", "set", "gget", "gset"):  # constante igual não é estado em comum
            touch["b", *map(str, g[1:])].add(h)
    twin, strong = collections.defaultdict(set), collections.defaultdict(set)
    for key, members in touch.items():
        limit = 6 if key[0] == "b" else 4
        if 2 <= len(members) <= limit:
            for h in members:
                (strong if key[0] == "b" else twin)[h] |= {o for o in members if o != h and cat[o][1]}
    said = collections.Counter()
    for h, others in twin.items():
        if cat[h][1]:
            said[any(cat[o][2] == cat[h][2] for o in others)] += 1 if others else 0
    report["twin_namespace"] = [said[True], said[True] + said[False]]
    vec = vectors(facts, cat, data)
    near = neighbours(vec)
    named = {h for h in vec if cat[h][1]}
    held = collections.Counter()
    for h in named:
        ns, n = tier(*topic(near(h, named), cat))
        if ns:
            held[n, ns == cat[h][2]] += 1
    report["topic"], report["topic_wide"] = ([held[n, True], held[n, True] + held[n, False]] for n in (0, 1))
    place = Place(facts, cat, data, blocks(root))
    spot = collections.Counter()
    for h, e in cat.items():
        if e[1] and (got := place.read(h)):
            spot[got[1], got[0] == e[2]] += 1
    report["place"] = {n: [spot[n, True], spot[n, True] + spot[n, False]] for n in (1, 2, 3)}
    lit = literals(sys.argv[3], cat, {e[1]: h for h, e in cat.items() if e[1]})
    with open(sys.argv[4], encoding="utf-8") as f:
        maths = json.load(f)
    joaat = {}
    with open(sys.argv[3], encoding="utf-8") as f:
        for line in list(f)[1:]:
            kind, value, name, _, _, alike, *_ = line.split("\t")
            if kind == "i32" and alike == "1" and len(name) >= 5:
                joaat[int(value, 16)] = name
    inside, shared = words_in_code(facts, cat, data, joaat), users(facts, cat, data)
    out = {}
    for h, e in cat.items():
        row = {}
        if h in maths:
            row["m"] = maths[h]
        if e[1] is None:
            if h in pre:
                row["p"] = pre[h]
            found = near(h, named) if h in vec else []
            ns, n = tier(*topic(found, cat))
            if ns:
                row["tT"[n]] = ns
            elif at := place.read(h):
                row["n"] = at
            close = [o for s, o in found if s >= NEAR_MIN][:3]
            if close:
                row["c"] = close
            both = sorted(strong.get(h, ())) + sorted(twin.get(h, set()) - strong.get(h, set()))
            if both:
                row["w"] = both[:4]
            if h in inside:
                row["s"] = inside[h]
            if h in shared:
                row["u"] = shared[h]
            if h in lit:
                row["l"] = lit[h]
        if h in behaviour:
            row["b"] = behaviour[h]
        if row:
            out[h] = row
    with open(os.path.join(HERE, "..", "native_inference_e95020b2.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f'{{"measured": {json.dumps(report)}, "natives": {{\n' + ",\n".join(f'"{h}":{json.dumps(v)}' for h, v in out.items()) + "\n}}\n")
    blank = [h for h, e in cat.items() if e[1] is None]
    print(json.dumps(report))
    print({k: sum(k in out.get(h, {}) for h in blank) for k in "pbtTcwlsumn"}, "de", len(blank), "sem nada:", sum(h not in out for h in blank),
          collections.Counter(out[h]["b"][0] for h in out if "b" in out[h]), collections.Counter(len(pre[h].split("_")) for h in pre))


if __name__ == "__main__":
    main()
