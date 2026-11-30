"""Ciclo de vida da marionete criada, com jogo e engine falsos."""
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
if "read_player" not in sys.modules or not hasattr(sys.modules["read_player"], "k32"):
    fake = types.ModuleType("read_player")
    fake.PED_POS, fake.Game = 0x70, object
    fake.k32 = SimpleNamespace(WriteProcessMemory=SimpleNamespace(argtypes=None))
    sys.modules["read_player"] = fake
import vita_bridge as bridge  # noqa: E402

ME, ARCH = 0x1000, 0xA


class World:
    def __init__(self):
        self.arch, self.next, self.serial, self.destroyed = {ME: ARCH, 0x2000: 0xB}, 0x3000, 0, []
        self.invincible, self.calls, self.wanted = [], [], 0
        self.p = SimpleNamespace(q=self.q)

    def q(self, a):
        base, off = a & ~0xFF, a & 0xFF
        if off == 0x20:
            return self.arch[base]
        self.serial += 1        # +8 muda sozinho: não pode servir de identidade
        return self.serial

    def peds(self):
        return list(self.arch)

    def ped_pos(self, p=None):
        return p or ME, (0.0, 0.0, 0.0)

    def health(self, ped):
        return self.hp

    def heal(self, ped, v):
        self.healed.append(ped)

    def set_invincible(self, ped, on):
        self.invincible.append((ped, on))
        return True

    def wanted_level(self, ped):
        self.calls.append("read")
        return self.wanted

    def clear_wanted(self, ped):
        self.calls.append("clear")
        self.wanted = 0
        return True

    def ped(self):
        return ME

    def model_id(self, ped):
        return 7

    def create_ped(self, model, x, y, z, h):
        p, self.next = self.next, self.next + 0x1000
        self.arch[p] = ARCH
        return p

    def destroy_ped(self, p):
        self.arch.pop(p)
        self.destroyed.append(p)
        return True


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.w = World()
        b = self.b = bridge.Bridge.__new__(bridge.Bridge)
        b.g = b.engine = self.w
        b.a = SimpleNamespace(invincible_clones=False, clear_wanted=False)
        b.puppets, b.controllers, b.owned, b.created = {}, {}, {}, []
        b.create_fail, b.create_at = 0, -10.0
        b.health_checks = {}

    def spawn(self):
        ped = self.b.spawn("r", (1, 2, 3, 0), set(), ME, (0, 0, 0))
        if ped:
            self.b.puppets["r"] = ped
        return ped

    def test_puppet_stays_alive_between_checks(self):
        ped = self.spawn()
        for _ in range(50):
            self.assertTrue(self.b.alive("r", ped, set(self.w.peds())))

    def test_dead_clone_is_detected_after_two_zero_readings(self):
        ped = self.spawn()
        self.w.hp, self.w.healed = 130, []
        self.assertFalse(any(self.b.dead("r", ped, t / 10) for t in range(100)))
        self.assertEqual(self.w.healed, [])
        self.w.hp = 60
        self.b.dead("r", ped, 14.0)
        self.assertEqual(self.w.healed, [ped])
        self.w.hp = None                       # leitura perdida não conta como morte
        self.assertFalse(self.b.dead("r", ped, 18.0))
        self.w.hp = 0
        self.assertFalse(self.b.dead("r", ped, 22.0))
        self.assertTrue(self.b.dead("r", ped, 22.6))

    def test_release_destroys_owned_puppet(self):
        ped = self.spawn()
        self.b.release("r", set(self.w.peds()))
        self.assertEqual(self.w.destroyed, [ped])
        self.assertEqual((self.b.puppets, self.b.owned), ({}, {}))

    def test_reused_slot_is_not_destroyed(self):
        ped = self.spawn()
        self.w.arch[ped] = 0xB
        self.assertFalse(self.b.alive("r", ped, set(self.w.peds())))
        self.b.release("r", set(self.w.peds()))
        self.assertEqual(self.w.destroyed, [])

    def test_orphans_keep_player_puppets_and_pedestrians(self):
        mine = self.spawn()
        self.w.arch.update({0x8000: ARCH, 0x9000: ARCH})
        self.b.remove_orphans()
        self.assertEqual(self.w.destroyed, [0x8000, 0x9000])
        self.assertEqual(sorted(self.w.arch), [ME, 0x2000, mine])

    def test_clone_invincibility_is_opt_in(self):
        self.spawn()
        self.assertEqual(self.w.invincible, [])
        self.b.a.invincible_clones, self.b.create_at = True, -10.0
        ped = self.spawn()
        self.assertEqual(self.w.invincible, [(ped, True)])

    def test_wanted_is_cleared_only_when_enabled_and_needed(self):
        self.w.wanted = 3
        self.b.clear_wanted()
        self.assertEqual(self.w.calls, [])
        self.b.a.clear_wanted = True
        self.b.clear_wanted()
        self.assertEqual((self.w.calls, self.w.wanted), (["read", "clear", "read"], 0))
        self.w.calls.clear()
        self.b.clear_wanted()
        self.assertEqual(self.w.calls, ["read", "read"])

    def test_wanted_failure_is_not_fatal(self):
        self.b.a.clear_wanted = True

        def fail(ped):
            raise OSError("leitura falhou")
        self.w.wanted_level = fail
        self.b.clear_wanted()

    def test_creation_is_rate_limited(self):
        n = 0
        for _ in range(30):
            self.b.create_at = -10.0
            n += bool(self.spawn())
        self.assertEqual(n, 8)


if __name__ == "__main__":
    unittest.main()
