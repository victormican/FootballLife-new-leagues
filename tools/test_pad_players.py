import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pad_players as PP
import pesdb


class PadPlayers(unittest.TestCase):
    def test_reserves_keep_the_world_and_fill_the_ids_in_order(self):
        with tempfile.TemporaryDirectory() as d:
            first = bytearray(bytes(PP.P_REC))
            first[PP.P_ID : PP.P_ID + 4] = (3).to_bytes(4, "little")
            first[PP.P_NAME : PP.P_NAME + 4] = b"one\0"
            second = bytearray(bytes(PP.P_REC))
            second[PP.P_ID : PP.P_ID + 4] = (7).to_bytes(4, "little")
            second[PP.P_NAME : PP.P_NAME + 4] = b"two\0"
            raw = bytes(first) + bytes(second)
            open(os.path.join(d, "Player.bin"), "wb").write(pesdb.wesys_pack(raw))
            assigns = b"assignments are untouched"
            open(os.path.join(d, "PlayerAssignment.bin"), "wb").write(assigns)

            n = PP.apply(d, target=6, pid_max=9, log=lambda s: None)

            self.assertEqual(n, 6)
            out = pesdb.wesys_unpack(open(os.path.join(d, "Player.bin"), "rb").read())
            self.assertEqual(len(out), 6 * PP.P_REC)
            ids = [
                int.from_bytes(out[o + PP.P_ID : o + PP.P_ID + 4], "little")
                for o in range(0, len(out), PP.P_REC)
            ]
            self.assertEqual(ids, [1, 2, 3, 4, 5, 7])
            self.assertEqual(out[2 * PP.P_REC : 3 * PP.P_REC], bytes(first))
            self.assertEqual(out[5 * PP.P_REC : 6 * PP.P_REC], bytes(second))
            for i in (0, 1, 3, 4):
                o = i * PP.P_REC
                self.assertEqual(out[o + PP.P_NAME : o + PP.P_NAME + 4], bytes(4))
            self.assertEqual(
                open(os.path.join(d, "PlayerAssignment.bin"), "rb").read(), assigns
            )

            self.assertEqual(PP.apply(d, target=6, pid_max=9, log=lambda s: None), 6)
            self.assertEqual(
                pesdb.wesys_unpack(open(os.path.join(d, "Player.bin"), "rb").read()),
                out,
            )

    def test_too_many_reserves_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            raw = bytes(PP.P_REC)
            open(os.path.join(d, "Player.bin"), "wb").write(pesdb.wesys_pack(raw))
            with self.assertRaises(SystemExit):
                PP.apply(d, target=5, pid_max=3, log=lambda s: None)


if __name__ == "__main__":
    unittest.main()
