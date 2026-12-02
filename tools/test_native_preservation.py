import tempfile
import unittest
from pathlib import Path

import mkleague as M
import native_baseline as NB
import native_guard as NG
import pesdb


class NativePreservationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name)
        comp = bytearray(M.COMP)
        M.set_comp_cid(comp, 9)
        regs = bytearray()
        for rid in (17, 2065):
            row = bytearray(M.REG)
            row[2:4] = rid.to_bytes(2, "little")
            M.set_reg_cid(row, 9)
            M.put_names(row, 0, "Premier League")
            regs.extend(row)
        self.write("Competition", comp)
        self.write("CompetitionRegulation", regs)
        self.entries = pesdb.entry_pack(100, 1, 9, 1) + pesdb.entry_pack(101, 2, 9, 2)
        self.write("CompetitionEntry", self.entries)
        self.baseline = NB.baseline(str(self.db))

    def write(self, name, raw):
        (self.db / (name + ".bin")).write_bytes(pesdb.wesys_pack(bytes(raw)))

    def test_high_regulation_ids_are_distinct(self):
        self.assertEqual(
            set(self.baseline["native"]["9"]["regulations"]), {"17", "2065"}
        )
        self.assertEqual(NG.guard(str(self.db), self.baseline)["problems"], [])

    def test_recycled_native_name_is_rejected(self):
        raw = bytearray(
            pesdb.wesys_unpack((self.db / "CompetitionRegulation.bin").read_bytes())
        )
        for off in range(0, len(raw), M.REG):
            row = bytearray(raw[off : off + M.REG])
            M.put_names(row, 0, "Navarre")
            raw[off : off + M.REG] = row
        self.write("CompetitionRegulation", raw)
        self.assertTrue(
            any(
                p["what"] == "name"
                for p in NG.guard(str(self.db), self.baseline)["problems"]
            )
        )

    def test_same_count_with_different_clubs_is_rejected(self):
        self.write(
            "CompetitionEntry", pesdb.entry_pack(999, 1, 9, 1) + self.entries[12:]
        )
        self.assertTrue(
            any(
                p["what"] == "clubs"
                for p in NG.guard(str(self.db), self.baseline)["problems"]
            )
        )

    def test_calendar_change_is_allowed(self):
        raw = bytearray(
            pesdb.wesys_unpack((self.db / "CompetitionRegulation.bin").read_bytes())
        )
        raw[12] ^= 1
        self.write("CompetitionRegulation", raw)
        self.assertEqual(NG.guard(str(self.db), self.baseline)["problems"], [])


if __name__ == "__main__":
    unittest.main()
