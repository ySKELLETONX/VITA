"""História concluída (VITA_STORY_COMPLETE) sem o jogo: memória sintética e JSAV sintético."""
import json
import struct
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import test_bridge  # noqa: F401  instala o leitor sintético e o caminho de tools

import game_story
import game_unlocks
import story_save
import vita_bridge as bridge

BASE = 0x140000000


class Memory:
    """Espaço de endereços esparso: read/write como o Game e o escritor do processo."""

    def __init__(self):
        self.pid, self.base, self.bytes = 7, BASE, {}

    def put(self, addr, data):
        for i, b in enumerate(data):
            self.bytes[addr + i] = b

    def read(self, addr, size):
        if addr not in self.bytes:
            raise OSError(f"sem memória em {addr:#x}")
        return bytes(self.bytes.get(addr + i, 0) for i in range(size))


def game_with(contents, resources, active, running=(), unlocks=()):
    """contents {hash: flags}, resources {hash: tipo}, active [hash], unlocks {hash: estado}."""
    m = Memory()
    table = 0x10000000
    groups = 1
    raw = bytearray(game_story.GROUP)
    raw[:16] = b"\x80" * 16
    for s, (key, flags) in enumerate(contents.items()):
        raw[s] = key & 0x7F
        struct.pack_into("<I", raw, 16 + s * game_story.SLOT, key)
        struct.pack_into("<I", raw, 16 + s * game_story.SLOT + game_story.FLAGS, flags)
    m.put(table, raw)
    m.put(BASE + game_story.CONTENT_GROUPS, struct.pack("<I", groups))
    m.put(BASE + game_story.CONTENT_TABLE, struct.pack("<Q", table))
    res = 0x20000000
    grp = bytearray(0x110)
    grp[:16] = b"\x80" * 16
    for s, (key, kind) in enumerate(resources.items()):
        rec = res + 0x1000 + s * 0x40
        grp[s] = 0
        struct.pack_into("<QQ", grp, 16 + s * 16, key, rec)
        m.put(rec, bytes(0x10) + struct.pack("<I", key) + bytes(8) + struct.pack("<I", kind))
    m.put(res, grp)
    m.put(BASE + game_story.RESOURCES, struct.pack("<I", 1) + bytes(4) + struct.pack("<Q", res))
    lst = 0x30000000
    m.put(lst, struct.pack(f"<{max(len(active), 1)}I", *(active or [0])))
    m.put(BASE + game_story.ACTIVE_COUNT, struct.pack("<I", len(active)))
    m.put(BASE + game_story.ACTIVE_LIST, struct.pack("<Q", lst))
    arr = 0x40000000
    m.put(arr, b"".join(struct.pack("<8I", 1, 0, 0, 0, h, 0, 0, 0) for h in running) or bytes(0x20))
    m.put(BASE + game_story.MISSIONS_COUNT, struct.pack("<I", len(running)))
    m.put(BASE + game_story.MISSIONS, struct.pack("<Q", arr))
    mgr, ent = 0x50000000, 0x50001000
    cap = 4
    entries = bytearray(cap * 16)
    for i, (h, state) in enumerate(unlocks.items()):
        struct.pack_into("<IIQ", entries, i * 16, h, 0, ent + 0x100 + i)
        m.put(ent + 0x100 + i, bytes([state]))
    m.put(mgr, struct.pack("<I", cap) + bytes(4) + struct.pack("<Q", ent))
    m.put(ent, entries)
    m.put(BASE + game_unlocks.MANAGER, struct.pack("<Q", mgr))
    return m


class FakeWrites:
    def __init__(self, m):
        self.m = m

    def __call__(self, addr, data):
        self.m.put(addr, data)


STORY, OBJECTIVE, ACTIVITY = 0x303B6E25, 0xCBDE051F, 0x3E163046


class RuntimeStory(unittest.TestCase):
    def setUp(self):
        self.m = game_with(
            contents={0x5CB7DB5C: 321, 0xD244CB70: 256, 0x03DA4607: 128, 0x11111111: 0, 0x22222222: 320},
            resources={0x5CB7DB5C: OBJECTIVE, 0xD244CB70: OBJECTIVE, 0x03DA4607: STORY, 0x11111111: STORY,
                       0x22222222: ACTIVITY},
            active=[0x5CB7DB5C, 0x22222222, 0xD244CB70],
            running=[0x03DA4607],
            unlocks={game_unlocks.STORY_COMPLETE: 0, 0x1234: 9})
        self.s = game_story.Story(self.m)
        self.s.write = FakeWrites(self.m)

    def flags(self):
        return {k: self.s.u32(a) for k, a in self.s.contents()}

    def test_offered_missions_become_idle_and_leave_the_active_list(self):
        with patch.object(game_unlocks.Unlocks, "write", lambda u, a, d: self.m.put(a, d)):
            r = self.s.complete()
        self.assertEqual(sorted(r["deactivated"]), ["5cb7db5c", "d244cb70"])
        self.assertEqual(sorted(r["dropped"]), ["5cb7db5c", "d244cb70"])
        self.assertEqual(r["running"], ["03da4607"])
        f = self.flags()
        self.assertEqual(f[0x5CB7DB5C], 129)            # o bit 1 fica; 256|64 saem
        self.assertEqual(f[0xD244CB70], 128)
        self.assertEqual(f[0x11111111], 0)              # nunca visto continua nunca visto
        self.assertEqual(f[0x22222222], 320)            # atividade não é missão
        self.assertEqual(self.s.active(), [0x22222222])
        self.assertEqual(r["unlocked"], 2)
        states = game_unlocks.Unlocks(self.m).states()
        self.assertEqual(states[game_unlocks.STORY_COMPLETE], 6)
        self.assertEqual(states[0x1234], 15)

    def test_a_second_pass_changes_nothing(self):
        with patch.object(game_unlocks.Unlocks, "write", lambda u, a, d: self.m.put(a, d)):
            self.s.complete()
            r = self.s.complete()
        self.assertEqual((r["deactivated"], r["dropped"], r["unlocked"]), ([], [], 0))

    def test_unlock_hash_is_the_games(self):
        self.assertEqual(game_unlocks.joaat("unlock_flow_story000_story_complete"), 0xCA39875F)


def block(kind, h, body, script=True):
    wrap = "$0x24d043f2" if kind == "script" else "$0x7a47cb05"
    inner = {"$0x45a134ec": body} if script else body
    return json.dumps({wrap: {f"$0x{h:08x}": inner}}, separators=(",", ":")).encode()


def jsav(blocks):
    """JSAV v3 sintético: 2 blocos de código + 4 de script, com o descritor que o jogo usa."""
    code = [b for b in blocks if b[0] == "code"]
    script = [b for b in blocks if b[0] == "script"]
    ordered = code + script
    head = bytearray(b"JSAV" + struct.pack("<3I", 3, len(code), len(script)))
    start = 16 + 20 * len(ordered)
    start += -start % 16
    body, desc = bytearray(), []
    for kind, h, payload in ordered:
        desc.append((h, 0, 0, start + len(body), len(payload)))
        body += payload + b","
    out = head + b"".join(struct.pack("<5I", *d) for d in desc)
    out += b"\0" * (start - len(out)) + body + b"]}"
    return bytes(out + b"\0" * (-len(out) % 16))


class SaveEdit(unittest.TestCase):
    def test_the_save_is_left_with_no_missions_and_everything_unlocked(self):
        data = {"mission_content": {"story": ["03da4607", "62131f35"], "objective": ["5cb7db5c"]},
                "flow_mission_nodes": ["8584206e"], "flow_content_nodes": ["be16ef50"]}
        raw = jsav([
            ("code", 0x940E954D, block("code", 0x940E954D, {
                "$0x78807d00": [{"$data": "0x5cb7db5c"}, {"$data": "0x4fdf20e8"}],
                "$0x84a65919": [{"$data": "0x5cb7db5c"}],
                "$0xe7c7e525": [{"$0xacec22be": {"$data": "0x5cb7db5c"}, "$0x56df0684": 320},
                                {"$0xacec22be": {"$data": "0x4fdf20e8"}, "$0x56df0684": 1536}]}, script=False)),
            ("code", 0x749DFFA7, block("code", 0x749DFFA7, {"$0x948aee30": {"$content": "int64_array", "$data": [1]}},
                                       script=False)),
            ("code", 0x6DF5D2CF, block("code", 0x6DF5D2CF, {
                "$0xc17a88eb": {"$content": "int_array", "$data": [1, 2]},
                "$0xd681b464": {"$content": "char_array", "$data": [0, 9]}}, script=False)),
            ("script", 0xD9851844, block("script", 0xD9851844, {"$0xb1c573d9": {
                "$0x34a340f1": {"$0x8ef931f5": True},
                "$0xaabfe8db": [{"$0xe30a73b2": story_save.signed(0x8584206E), "$0xfd24cf9c": 1, "$0x7c27f103": 0},
                                {"$0xe30a73b2": 1, "$0xfd24cf9c": 1, "$0x7c27f103": 0}]}})),
            ("script", 0x86572177, block("script", 0x86572177, {"$0x94a3467d": [{"$0xe30a73b2": {"$data": "0x1"}}]})),
            ("script", 0x5299E475, block("script", 0x5299E475, {"$0x7ed0c5af": [
                {"$0xea0ddfb4": {"$data": "0x62131f35"}, "$0x56a4ee91": 1}]})),
        ])
        out, report = story_save.complete(raw, data)
        self.assertEqual(len(out) % 16, 0)
        _, b = story_save.load(out)
        flow = story_save.inner(json.loads(b[0xD9851844]), 0xD9851844)["$0xb1c573d9"]
        self.assertIs(flow["$0x34a340f1"]["$0x8ef931f5"], False)
        self.assertEqual([x["$0xe30a73b2"] for x in flow["$0xaabfe8db"]], [1])
        d = story_save.inner(json.loads(b[0x940E954D]), 0x940E954D)
        self.assertEqual(d["$0x78807d00"], [{"$data": "0x4fdf20e8"}])
        self.assertEqual(d["$0x84a65919"], [])
        self.assertEqual([x["$0x56df0684"] for x in d["$0xe7c7e525"]], [128, 1536])
        done = story_save.inner(json.loads(b[0x5299E475]), 0x5299E475)["$0x7ed0c5af"]
        self.assertEqual(sorted(x["$0xea0ddfb4"]["$data"] for x in done), ["0x03da4607", "0x62131f35"])
        u = story_save.inner(json.loads(b[0x6DF5D2CF]), 0x6DF5D2CF)
        self.assertEqual(u["$0xd681b464"]["$data"], [6, 15])
        self.assertEqual(story_save.inner(json.loads(b[0x749DFFA7]), 0x749DFFA7)["$0x948aee30"],
                         {"$content": "int64_array"})
        self.assertEqual(report["flow_nodes_removed"], 1)

    def test_a_save_without_the_blocks_is_refused(self):
        raw = jsav([("code", 0x940E954D, block("code", 0x940E954D, {}, script=False))])
        with self.assertRaisesRegex(ValueError, "blocos ausentes"):
            story_save.complete(raw, {"mission_content": {}, "flow_mission_nodes": [], "flow_content_nodes": []})

    def test_the_data_file_matches_the_build(self):
        data = json.loads(story_save.DATA.read_text(encoding="utf-8"))
        self.assertEqual(len(data["mission_content"]["story"]), 104)
        self.assertIn("03da4607", data["mission_content"]["story"])      # int_chase
        self.assertIn("8584206e", data["flow_mission_nodes"])            # nó de int_chase


class BridgeStory(unittest.TestCase):
    def test_welcome_with_completed_story_starts_the_loop_once(self):
        b = bridge.Bridge.__new__(bridge.Bridge)
        b.stop, b.g, b.story_thread = threading.Event(), object(), None
        calls, logs = [], []

        class FakeStory:
            def __init__(self, g):
                pass

            def complete(self, unlock=True):
                calls.append(unlock)
                if len(calls) >= 2:
                    b.stop.set()
                return {"deactivated": ["5cb7db5c"] if len(calls) == 1 else [], "dropped": [],
                        "unlocked": 3 if unlock else 0, "running": ["03da4607"]}

        with patch.dict("sys.modules", {"game_story": SimpleNamespace(Story=FakeStory)}), \
                patch.object(bridge, "STORY_EVERY", 0.001), \
                patch.object(bridge, "log", lambda **kw: logs.append(kw)):
            b.story_loop()
        self.assertEqual(calls, [True, False])
        self.assertEqual([x["kind"] for x in logs], ["story_applied", "story_mission_running"])


if __name__ == "__main__":
    unittest.main()
