import os
import tempfile
import unittest
from unittest.mock import patch

import fix_national_teams as F
import pesdb


class NationalNameLayoutTests(unittest.TestCase):
    def test_restores_locales_without_crossing_german_or_code_boundaries(self):
        original = bytearray(1532)
        original[0x9E:0xE4] = F._fit("Nueva Zelanda", 70)
        original[0x170:0x1B6] = F._fit("New Zealand", 70)
        original[0x1B6:0x1FC] = F._fit("Nueva Zelanda", 70)
        original[0x32C:0x372] = F._fit("Neuseeland", 70)
        original[0x372:0x375] = b"NZL"
        original[0x375:0x37C] = b"\x01\x02\x03\x04\x05\x06\x07"
        damaged = bytearray(original)
        for off in range(0x170, 1532 - 69, 70):
            damaged[off : off + 70] = F._fit("New Zealand", 70)
        damaged[0x372:0x375] = b"NZL"
        with tempfile.TemporaryDirectory() as world:
            db = os.path.join(world, "common", "etc", "pesdb")
            os.makedirs(db)
            team_path = os.path.join(db, "Team.bin")
            with open(os.path.join(db, "Country.bin"), "wb") as f:
                f.write(pesdb.wesys_pack(bytes(1420)))
            with open(os.path.join(world, "fl26world.txt"), "w") as f:
                f.write("confnames 166:New Zealand\n")
            with (
                patch.object(F, "canonical_names", return_value={166: "New Zealand"}),
                patch.object(
                    F,
                    "localized_team_sources",
                    return_value=({166: bytes(original)}, {}),
                ),
                patch.object(
                    F,
                    "national_rows",
                    return_value=(team_path, damaged, [(0, 166, 1141)]),
                ),
                patch.object(F, "_abbr", return_value="NZL"),
            ):
                F.install_names(world, log=lambda _: None)
            with open(team_path, "rb") as f:
                fixed = pesdb.wesys_unpack(f.read())
            self.assertEqual(len(fixed), 1532)
            self.assertEqual(fixed[:0x170], original[:0x170])
            self.assertEqual(fixed[0x1B6:0x5B6], original[0x1B6:0x5B6])
            self.assertEqual(pesdb.cstr(fixed[0x32C:0x372]), "Neuseeland")
            self.assertEqual(fixed[0x372:0x375], b"NZL")


if __name__ == "__main__":
    unittest.main()
