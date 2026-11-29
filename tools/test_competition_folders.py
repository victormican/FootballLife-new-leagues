import pathlib
import tempfile
import unittest

import competition_folders as F


def league(slot, country, tier, name):
    return "league %d cid=%d country=%d tier=%d slot=%d name=%s" % (
        slot,
        slot,
        country,
        tier,
        slot,
        name,
    )


class CompetitionFoldersTests(unittest.TestCase):
    def test_only_groups_get_folders_and_countries_do_not_mix(self):
        lines = [
            league(7, 204, 1, "Premier League"),
            league(229, 204, 5, "National League"),
            league(230, 204, 6, "National League North"),
            league(393, 204, 6, "National League South"),
            league(199, 146, 4, "Brasileirao Serie D 01"),
            league(551, 146, 4, "Brasileirao Serie D 02"),
            league(524, 148, 4, "Primera C 01"),
            league(525, 148, 4, "Primera C 02"),
            league(412, 144, 4, "Primera C (Argentina)"),
            league(413, 144, 4, "Primera C Zona B"),
        ]
        subs, folders = F.build(lines, {})
        self.assertNotIn(7, subs)
        self.assertNotIn(229, subs)
        self.assertEqual(subs[230], subs[393])
        self.assertEqual(subs[199], subs[551])
        self.assertEqual(folders[subs[199]][2], "Brasileirao Serie D")
        self.assertEqual(subs[412], subs[413])
        self.assertNotEqual(subs[412], subs[524])
        self.assertTrue(all(parent == 0 for parent, _, _ in folders.values()))

    def test_repair_is_idempotent_and_preserves_competitions(self):
        lines = [
            "confgroups slots=7:0,199:1,551:1 countries=7:204,199:146,551:146",
            league(7, 204, 1, "Premier League"),
            league(199, 146, 4, "Brasileirao Serie D 01"),
            league(551, 146, 4, "Brasileirao Serie D 02"),
            "ccup 850 ko=851 groups=8 name=FIFA Club World Cup",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "fl26world.txt"
            path.write_text(
                "\n".join(
                    lines + ["confsub slots=7:1", "confsubnames 1:0:204:LEVEL 1"]
                ),
                encoding="utf-8",
            )
            F.apply({}, path, log=lambda _: None)
            first = path.read_bytes()
            F.apply({}, path, log=lambda _: None)
            self.assertEqual(first, path.read_bytes())
            actual = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines, actual[:-2])
            self.assertNotIn("LEVEL ", "\n".join(actual))


if __name__ == "__main__":
    unittest.main()
