"""Extrai, por análise estática, o que o código de cada native faz (build e95020b2...).

Uso: python -I -B tools/research/native_facts.py <game_scarlett_master.exe> <saida.json>

Todo handler trava um mutex (0x4b40), separa os argumentos, chama uma função de comando, guarda o
retorno e solta o mutex (0x4d9dab0). Para cada native sai:
  cmd     função de comando (a última chamada direta do handler)
  r / w   campos lidos e gravados a partir da entidade resolvida ("P+0x1234", "P+0x10f0>0x24");
          "C4ec2d10+0xfc" é um campo do componente que a função 0x4ec2d10 devolve
  gr / gw globais lidos e gravados (RVA); só entram em gr os que alguma native grava
  call    outras funções chamadas diretamente pelo comando
  thread  número de calls até a thread de script corrente (0xa54d90, ou 0x4f61f30 com o id corrente), ou ausente
  size    instruções do comando
  packed  slots copiados de 16 em 16 bytes para a área de argumentos da pilha: são dois valores de
          8 bytes, não uma referência nem um Vector3. Foi a causa da queda de 0x3e858b0 em 01/12/2026
A leitura é em linha reta, sem seguir valores por desvios, e acompanha a entidade por até duas chamadas: lista campos tocados, não a condição em
que são tocados. "thread" ausente não prova que a native dispensa a thread (chamadas virtuais ficam de fora).
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
from build_native_reference import RESOLVERS, VOLATILE, Image, wide  # noqa: E402

LOCK, UNLOCK, THREAD = 0x4B40, 0x4D9DAB0, 0xA54D90
# id do script corrente (0 fora da VM) e thread pelo id (nula para 0). Quem usa os dois derruba o
# jogo fora da VM: 0x4bf2500 em 01/12/2026, leitura de 0x3a8 em 0x4c0e6c9.
SCRIPT_ID, RAW_ID, BY_ID = 0x4F61E80, 0x4F61F00, 0x4F61F30
SAFE = (LOCK, UNLOCK, SCRIPT_ID, RAW_ID, BY_ID)
DEPTH, FOLLOW = 3, 2
HANDLE = 0x9C  # campo da entidade usado para achar os componentes
RIP = re.compile(r"\[rip ([+-]) (0x[0-9a-f]+)\]")
MEM = re.compile(r"(byte|word|dword|qword|xmmword) ptr \[(\w+)(?: ([+-]) (0x[0-9a-f]+|\d+))?\]")
FLOW = ("cmp", "test", "push", "call", "jmp", "ucomiss", "vucomiss", "vcomiss", "bt", "prefetchw")


class Facts:
    def __init__(self, exe):
        self.img = Image(exe)
        self.fn = {}
        self.memo = {}

    def body(self, rva):
        """Instruções alcançáveis por saltos locais: [(endereço, tamanho, mnemônico, operandos)]."""
        if rva in self.fn:
            return self.fn[rva]
        todo, seen = [rva], {}
        while todo and len(seen) < 600:
            at = todo.pop()
            while at not in seen and len(seen) < 600:
                try:
                    o = self.img.off(at)
                except ValueError:
                    break
                x = next(self.img.md.disasm_lite(self.img.d[o:o + 16], at, 1), None)
                if x is None:
                    break
                _, size, m, ops = x
                seen[at] = (at, size, m, ops)
                direct = ops.startswith("0x")
                if m in ("ret", "int3", "ud2"):
                    break
                if m == "jmp":
                    if direct and abs(int(ops, 16) - rva) < 0x3000 and int(ops, 16) not in self.img.ends:
                        at = int(ops, 16)
                        continue
                    break
                if m[0] == "j" and direct:
                    todo.append(int(ops, 16))
                at += size
        self.fn[rva] = out = [seen[k] for k in sorted(seen)]
        return out

    def calls(self, rva):
        inner = {i[0] for i in self.body(rva)}
        return [int(o, 16) for _, _, m, o in self.body(rva)
                if o.startswith("0x") and (m == "call" or (m == "jmp" and int(o, 16) not in inner))]

    def thread(self, rva, depth=DEPTH):
        """Menor número de calls até THREAD, ou None."""
        key = rva, depth
        if key in self.memo:
            return self.memo[key]
        self.memo[key] = None
        best, calls = None, set(self.calls(rva))
        if BY_ID in calls and calls & {SCRIPT_ID, RAW_ID}:
            best = 1
        for c in calls:
            if c == THREAD:
                n = 0
            elif depth <= 1 or c in SAFE or c in RESOLVERS:
                n = None
            else:
                n = self.thread(c, depth - 1)
            if n is not None and (best is None or n + 1 < best):
                best = n + 1
        self.memo[key] = best
        return best

    def command(self, handler):
        todo = [c for c in self.calls(handler) if c not in (LOCK, UNLOCK) and c not in RESOLVERS]
        return todo[-1] if todo else None

    def entry(self, handler, cmd):
        """Classe já resolvida pelo handler ao chamar o comando, se houver."""
        last = None
        for _, _, m, o in self.body(handler):
            if m == "call" and o.startswith("0x"):
                t = int(o, 16)
                if t in RESOLVERS:
                    last = RESOLVERS[t]
                elif t == cmd:
                    return last
        return None

    def packed(self, handler):
        """Slots lidos como 16 bytes cuja cópia na pilha nunca tem o endereço tomado."""
        args, value, stored, taken = set(), {}, {}, set()
        for _, _, m, o in self.body(handler):
            ops = o.split(", ")
            x = re.fullmatch(r"(\w+), \[rsp(?: \+ (0x[0-9a-f]+|\d+))?\]", o)
            if m == "lea" and x:
                taken.add(int(x[2] or "0", 0))
                args.discard(x[1])
                continue
            if m == "mov" and len(ops) == 2 and ops[1] == "rsp":
                taken.add(0)
                continue
            mem = MEM.search(o)
            if not mem:
                continue
            disp = int(mem[4] or "0", 0)
            if m == "mov" and mem[1] == "qword" and mem.start() and disp == 0 and mem[2] in ("rcx", "rsi", "rdi", "rbx", "r14", "r15", "rbp", "r12"):
                args.add(ops[0])  # args = [ctx]
            elif mem[1] == "xmmword" and mem.start() and mem[2] in args and m in ("vmovups", "vmovaps", "movups", "movaps"):
                value[ops[0]] = disp // 8
            elif mem[1] == "xmmword" and not mem.start() and mem[2] == "rsp" and ops[-1] in value:
                stored[value.pop(ops[-1])] = disp
        return sorted(s for s, at in stored.items() if at not in taken)

    def touched(self, rva, first=None, start=None, out=None, depth=0):
        """(r, w, gr, gw); segue a entidade pelas rotinas que a recebem em registrador, até FOLLOW níveis."""
        regs = dict(start) if start else {"rcx": first} if first else {}
        r, w, gr, gw = out = out or ([], [], [], [])

        def put(to, v):
            if v not in to and len(to) < 12:
                to.append(v)
        for at, size, m, o in self.body(rva):
            ops = o.split(", ")
            g = RIP.search(o)
            if g and m not in ("lea", "call") and not m.startswith("j"):
                target = at + size + int(g[2], 16) * (1 if g[1] == "+" else -1)
                put(gw if g.start() < len(ops[0]) and m not in FLOW else gr, target)
            mem = MEM.search(o)
            load = None
            if mem and mem[2] in regs and m != "lea":
                disp = int(mem[4] or "0", 0) * (-1 if mem[3] == "-" else 1)
                base = regs[mem[2]]
                path = f"{base}{'>' if '+' in base else '+'}{disp:#x}"
                store = mem.start() == 0 and m not in FLOW
                if disp >= 0x10 or ">" in path:
                    put(w if store else r, path)
                if m == "mov" and not store and mem[1] == "qword" and disp >= 0x10 and ">" not in path:
                    load = path
                elif m == "mov" and not store and disp == HANDLE and ">" not in path:
                    load = path  # identificador que leva aos componentes da entidade
            target = int(o, 16) if o.startswith("0x") and m in ("call", "jmp") else 0
            if target and depth < FOLLOW and target not in RESOLVERS and (m == "call" or target in self.img.ends):
                passed = {k: v for k, v in regs.items() if k in ("rcx", "rdx", "r8", "r9") and ">" not in v}
                if passed:
                    self.touched(target, None, passed, out, depth + 1)
            if m == "call":
                component = regs.get("rcx", "").endswith(f"+{HANDLE:#x}") and target and target not in RESOLVERS
                for k in list(regs):
                    if k in VOLATILE:
                        regs.pop(k)
                if o.startswith("0x") and int(o, 16) in RESOLVERS:
                    regs["rax"] = RESOLVERS[int(o, 16)]
                elif component:  # componente da entidade, identificado pela função que o devolve
                    regs["rax"] = f"C{target:x}"
                continue
            if not ops or "[" in ops[0] or m in FLOW:
                continue
            src = regs.get(ops[1]) if m == "mov" and len(ops) == 2 else None
            dst = wide(ops[0])
            regs.pop(dst, None)
            if load or src:
                regs[dst] = load or src
        return r, w, gr, gw


def main():
    f = Facts(sys.argv[1])
    with open(os.path.join(HERE, "..", "natives_e95020b2.json"), encoding="utf-8") as fh:
        table = {h: int(r, 16) for h, r in json.load(fh)["handlers"].items()}
    out = {}
    for h, rva in table.items():
        if rva not in f.img.ends:
            continue
        cmd = f.command(rva)
        e = {"rva": rva, "cmd": cmd}
        first = f.entry(rva, cmd) if cmd else None
        r, w, gr, gw = f.touched(cmd or rva, first)
        e.update(r=r, w=w, gr=gr, gw=gw, cls=first, size=len(f.body(cmd or rva)))
        e["call"] = [c for c in dict.fromkeys(f.calls(cmd or rva)) if c not in (LOCK, UNLOCK) and c not in RESOLVERS][:12]
        if packed := f.packed(rva):
            e["packed"] = packed
        t = f.thread(rva)
        if t is not None:
            e["thread"] = t
        out[h] = e
        if len(out) % 1000 == 0:
            print(len(out), file=sys.stderr, flush=True)
    written = {g for e in out.values() for g in e["gw"]}
    for e in out.values():
        e["gr"] = [g for g in e["gr"] if g in written]
    with open(sys.argv[2], "w", encoding="utf-8") as fh:
        json.dump(out, fh)
    print(len(out), collections.Counter(e.get("thread") for e in out.values()),
          [sum(bool(e[k]) for e in out.values()) for k in ("r", "w", "gr", "gw")])


if __name__ == "__main__":
    main()
