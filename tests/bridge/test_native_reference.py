"""Gerador da referência de natives (código sintético) e coerência das páginas com a API C#."""
import json
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
try:
    import build_native_reference as ref
except ImportError:  # capstone é opcional fora da máquina de análise
    ref = None
HASH = 0x1122334455667788


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def image(functions):
    """Image sem executável: {rva: [(mnemônico, operandos)]}."""
    img = ref.Image.__new__(ref.Image)
    img.cache = {}

    def code(rva, limit=0x100):
        if rva not in functions:
            raise ValueError(hex(rva))
        return [(rva + i, m, o) for i, (m, o) in enumerate(functions[rva])]
    img.code = code
    return img


def handler(body, value=HASH, stored=True):
    h = [("cmp", "dword ptr [rcx + 0x10], 0"), ("mov", "rsi, rcx"), None, ("mov", "rax, qword ptr [rsi]"),
         *body, ("ret", "")]
    h[2] = ("js", hex(0x1000 + len(h)))
    return h + [("movabs", f"rcx, {value:#x}") if stored else ("nop", ""), ("jmp", "0x1003")]


@unittest.skipIf(ref is None, "capstone não instalado")
class AnalyseTests(unittest.TestCase):
    def run_one(self, body, extra=None, **kw):
        return ref.analyse(image({0x1000: handler(body, **kw), **(extra or {})}), 0x1000, HASH)

    def test_requires_full_pattern(self):
        self.assertIsNone(self.run_one([], value=5))
        self.assertIsNone(self.run_one([], stored=False))
        self.assertEqual(self.run_one([]), ("", "n"))

    def test_scalars_gaps_and_returns(self):
        body = [("mov", "ecx, dword ptr [rax]"), ("vmovss", "xmm1, dword ptr [rax + 0x10]"),
                ("cmp", "dword ptr [rax + 0x18], 0"), ("setne", "r8b"), ("mov", "rdx, qword ptr [rax + 0x20]"),
                ("call", "0x9000"), ("movzx", "eax, al"), ("mov", "rcx, qword ptr [rsi + 8]"),
                ("mov", "qword ptr [rcx], rax")]
        self.assertEqual(self.run_one(body), ("i_fbq", "b"))

    def test_reference_resolved_through_copy_and_thunk(self):
        body = [("lea", "rcx, [rsp + 0x20]"), ("vmovups", "xmm0, xmmword ptr [rax]"),
                ("vmovaps", "xmmword ptr [rcx], xmm0"), ("call", "0x9000")]
        callee = [("mov", "rax, qword ptr [rcx]"), ("mov", "qword ptr [rsp + 0x28], rax"),
                  ("lea", "rcx, [rsp + 0x28]"), ("call", "0xd35050"), ("ret", "")]
        self.assertEqual(self.run_one(body, {0x9000: [("jmp", "0x9100")], 0x9100: callee})[0], "V")
        # Outro ponteiro chegando ao resolvedor não diz nada sobre o argumento.
        callee[2] = ("lea", "rcx, [rsp + 0x60]")
        self.assertEqual(self.run_one(body, {0x9000: callee})[0], "x")

    def test_vector_use(self):
        body = [("lea", "rdx, [rsp + 0x20]"), ("vmovups", "xmm0, xmmword ptr [rax]"),
                ("vmovaps", "xmmword ptr [rdx], xmm0"), ("mov", "r8d, dword ptr [rax + 0x10]"), ("call", "0x9000")]
        callee = [("vmovss", "xmm1, dword ptr [rdx + 4]"), ("ret", "")]
        self.assertEqual(self.run_one(body, {0x9000: callee})[0], "vi")


class PagesTests(unittest.TestCase):
    def test_listed_api_exists_in_csharp(self):
        source = read("gamemodes", "csharp", "Host", "Api.cs") + read("gamemodes", "csharp", "Host", "Ui.cs") + read("gamemodes", "csharp", "Host", "World.cs") + read("gamemodes", "csharp", "Host", "Natives.cs")
        names = re.findall(r'^      \["(\w+)[(<"]', read("docs", "developers", "natives-info.js"), re.M)
        self.assertGreater(len(names), 40)
        self.assertEqual([n for n in names if not re.search(rf"\b{n}\b", source)], [])

    def test_known_natives_are_in_data(self):
        text = read("docs", "developers", "natives-data.js")
        data = json.loads(text[text.index("= ") + 2:].rstrip().rstrip(";"))
        hashes = {r[0] for g in data["groups"] for r in g["rows"]}
        self.assertEqual(len(hashes), data["total"])
        known = re.findall(r'^    "([0-9a-f]{16})": ', read("docs", "developers", "natives-info.js"), re.M)
        self.assertGreater(len(known), 10)
        self.assertEqual([h for h in known if h not in hashes], [])

    def test_catalog_agrees_everywhere(self):
        cat = json.loads(read("tools", "native_catalog_e95020b2.json"))["natives"]
        text = read("docs", "developers", "natives-catalog.js")
        page = json.loads(text[text.index("VITA_CATALOG = ") + 15:].rstrip().rstrip(";"))
        self.assertEqual(set(cat), set(page))
        for h, (rva, name, _, _, sig, ret, flags, params, _) in cat.items():
            row = page[h]
            self.assertEqual((row.get("s", ""), row["t"], row.get("o", 0), row.get("p", [])), (sig, ret, flags, params), h)
        data = read("docs", "developers", "natives-data.js")
        rows = {r[0]: r[1] for g in json.loads(data[data.index("= ") + 2:].rstrip().rstrip(";"))["groups"] for r in g["rows"]}
        self.assertEqual(rows, {h: v[0] for h, v in cat.items()})
        source = read("gamemodes", "csharp", "Host", "Natives.g.cs")
        constants = dict(re.findall(r"const ulong (\w+) = 0x([0-9a-f]{16});", source))
        self.assertEqual(sorted(re.findall(r"= 0x([0-9a-f]{16});", source)), sorted(h for h, v in cat.items() if v[1]))
        self.assertEqual(constants["GET_ENTITY_HEALTH"], "158c3f087dc97878")

    def test_trials_reach_the_catalog(self):
        trials = json.loads(read("tools", "native_trials_e95020b2.json"))["results"]
        cat = json.loads(read("tools", "native_catalog_e95020b2.json"))["natives"]
        self.assertGreater(len(trials), 800)
        for h, (kind, _) in trials.items():
            self.assertIn(kind, "qspnx")
            if kind == "x":
                self.assertTrue(cat[h][6] & 2, h)
            else:
                self.assertEqual(cat[h][6], 0, h)

    def test_inferences_are_measured_and_only_for_unnamed(self):
        data = json.loads(read("tools", "native_inference_e95020b2.json"))
        cat = json.loads(read("tools", "native_catalog_e95020b2.json"))["natives"]
        good, total = data["measured"]["prefix_guide"]["1"]
        self.assertGreater(good / total, 0.9)
        good, total = data["measured"]["topic"]
        self.assertGreater(good / total, 0.8)
        for votes, floor in (("1", 0.65), ("2", 0.85), ("3", 0.9)):
            good, total = data["measured"]["place"][votes]
            self.assertGreater(good / total, floor)
        for h, d in data["natives"].items():
            self.assertIn(h, cat)
            if cat[h][1]:
                self.assertLessEqual(set(d), {"b", "m"}, h)
            self.assertTrue(all(cat[x][1] for x in d.get("w", []) + d.get("c", [])), h)

    def test_texts_have_three_languages_and_real_names(self):
        text = read("docs", "developers", "natives-text.js")
        names = {v[1].lstrip("_") for v in json.loads(read("tools", "native_catalog_e95020b2.json"))["natives"].values() if v[1]}
        guides = text[text.index("  guides: {"):text.index("  ui: {")]
        used = re.findall(r"^    ([A-Z0-9_]+): \[", guides, re.M)
        self.assertGreater(len(used), 35)
        for line in guides.splitlines()[1:]:
            if line.startswith("    ") and not line.startswith("    //"):
                self.assertEqual(len(json.loads(line[line.index("["):].rstrip().rstrip(","))), 3, line[:40])
        topics = re.findall(r'"([A-Z]+_[A-Z0-9_]+)"', text[text.index("  topics: {"):])
        self.assertEqual([n for n in used + topics if n not in names], [])

    def test_third_party_names(self):
        import build_native_names as names
        text = read("docs", "developers", "natives-names.js")
        self.assertIn("CC BY 4.0", text)
        data = json.loads(text[text.index("= ") + 2:].rstrip().rstrip(";"))
        table = {int(h, 16) for h in json.loads(read("tools", "natives_e95020b2.json"))["handlers"]}
        self.assertGreater(len(data["names"]), 2000)
        self.assertTrue(all(int(h, 16) in table for h in data["names"]))

        def sample(name="GET_X", **kw):
            row = {"id": "0xa1", "rva": "0x10", "namespace": "PED", "confidence": "guide", **kw}
            return {"build": {"pe_timestamp": names.PE_TIMESTAMP}, "natives": {name: row}}
        self.assertEqual(names.convert(sample(), {0xA1: 0x10}), ({"00000000000000a1": ["GET_X", "PED", 7]}, 1))
        self.assertEqual(names.convert(sample(confidence="unnamed"), {0xA1: 0x10}), ({}, 1))
        for bad in (sample(rva="0x11"), sample(confidence="certo"), sample(namespace="<b>"), sample(name="<script>")):
            with self.assertRaises(ValueError):
                names.convert(bad, {0xA1: 0x10})

    def test_languages_share_structure(self):
        for files in (("index.html", "en.html", "ru.html"), ("natives.html", "natives.en.html", "natives.ru.html")):
            ids = [re.findall(r'\bid="([^"]+)"', read("docs", "developers", f)) for f in files]
            self.assertEqual(ids[0], ids[1], files)
            self.assertEqual(ids[0], ids[2], files)


if __name__ == "__main__":
    unittest.main()
