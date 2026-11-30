"""Verifica a codificação de pose do Writer real usando memória sintética."""
import struct
import unittest

from test_bridge import Game, bridge


class WriterTests(unittest.TestCase):
    def test_sector_heading_and_matrix_w_are_preserved(self):
        game = Game(77)
        ped = game.remote
        game.mem[ped + bridge.ROW_RIGHT] = struct.pack("<4f", 0, 0, 0, 7.5)
        game.mem[ped + bridge.ROW_FWD] = struct.pack("<4f", 0, 1, 0, 8.5)
        writer = object.__new__(bridge.Writer)
        writer.g = game

        def write(addr, data):
            previous = game.mem.get(addr, bytes(16))
            game.mem[addr] = data + previous[len(data):]

        writer.write = write
        writer.place(ped, 1536.25, -1024.5, 5.0, 90)
        lx, ly, z, sx, sy = struct.unpack("<3f2h", game.read(ped + bridge.PED_POS, 16))
        self.assertEqual((sx, sy), (48, -32))
        self.assertEqual((lx, ly, z), (0.25, -0.5, 5.0))
        self.assertEqual(game.ped_pos(ped)[1], (1536.25, -1024.5, 5.0))
        right = struct.unpack("<4f", game.read(ped + bridge.ROW_RIGHT, 16))
        fwd = struct.unpack("<4f", game.read(ped + bridge.ROW_FWD, 16))
        self.assertAlmostEqual(right[0], 0, delta=1e-6)
        self.assertAlmostEqual(right[1], -1, delta=1e-6)
        self.assertEqual(right[3], 7.5)
        self.assertAlmostEqual(fwd[0], 1, delta=1e-6)
        self.assertAlmostEqual(fwd[1], 0, delta=1e-6)
        self.assertEqual(fwd[3], 8.5)


if __name__ == "__main__":
    unittest.main()
