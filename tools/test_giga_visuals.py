import os
import tempfile
import unittest
import zipfile

from giga_visuals import _copy_pictures, _map_ids, install_confederation_emblems


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


class MapIdsTest(unittest.TestCase):
    def test_matches_crests_and_emblems_after_renumbering(self):
        giga = {
            "leagues": [
                {
                    "name": "Primera B de Colombia",
                    "cid": 226,
                    "teams": [73464, 71673],
                    "newlife": {"clubs": [104042, 106303]},
                    "game_clubs": {"1": {"id": 71673, "keep": True}},
                },
                {
                    "name": "Primera C",
                    "cid": 300,
                    "teams": [73480],
                    "newlife": {"clubs": [999001]},
                },
                {"name": "Liga BetPlay", "cid": 200, "teams": []},
            ],
            "ccups": [{"name": "Copa Colombia", "cid": 126}],
            "home_cups": [],
        }
        final = {
            "leagues": [
                {
                    "name": "Primera B de Colombia",
                    "cid": 226,
                    "teams": [70950, 71673],
                    "newlife": {"clubs": [104042, 106303]},
                    "game_clubs": {"1": {"id": 71673, "keep": True}},
                },
                {
                    "name": "Primera C Grupo 1",
                    "cid": 301,
                    "teams": [68900],
                    "newlife": {"clubs": [999001]},
                },
                {"name": "Liga BetPlay", "cid": 210, "teams": []},
            ],
            "ccups": [{"name": "Copa Colombia", "cid": 130}],
            "home_cups": [],
        }
        teams, leagues = _map_ids(giga, final, log=lambda _: None)
        self.assertEqual(teams[73464], 70950)  # renumbered club
        self.assertEqual(teams[73480], 68900)  # moved to a numbered group
        self.assertNotIn(71673, teams)  # a game club keeps its own crest
        self.assertEqual(leagues[226], 226)  # same cid: still overwrite the placeholder
        self.assertEqual(leagues[200], 210)  # a renamed competition keeps its emblem
        self.assertNotIn(300, leagues)  # the 27 groups are new competitions
        self.assertEqual(leagues[126], 130)  # cup emblem followed the cup


class CarryPicturesTest(unittest.TestCase):
    def test_overwrites_the_light_and_dark_variants_fl27_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            flag = os.path.join(tmp, "common", "render", "symbol", "flag")
            for suffix in ("_r_w", "_r_b"):
                _write(os.path.join(flag, "e_070950%s.png" % suffix), b"placeholder")
            items = [("common/render/symbol/flag/", "e_073464_r.png", b"real crest")]
            copied = _copy_pictures(items, tmp, {73464: 70950}, {})
            self.assertEqual(copied, 3)
            for name in ("e_070950_r.png", "e_070950_r_w.png", "e_070950_r_b.png"):
                self.assertEqual(_read(os.path.join(flag, name)), b"real crest")


class ConfederationEmblemsTest(unittest.TestCase):
    def test_adds_emblem_line_and_pictures(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = os.path.join(tmp, "giga.zip")
            with zipfile.ZipFile(archive, "w") as z:
                for i in range(6):
                    z.writestr(
                        "giga/common/render/symbol/emblemLc/emb_%04d_l.png"
                        % (9900 + i),
                        b"logo%d" % i,
                    )
            world = os.path.join(tmp, "world")
            os.makedirs(world)
            extra = os.path.join(tmp, "fl26world.txt")
            for path in (os.path.join(world, "fl26world.txt"), extra):
                with open(path, "w", encoding="utf-8-sig", newline="") as f:
                    f.write("confgroups slots=1:0\n")
            install_confederation_emblems(
                world, extra, giga_zip=archive, log=lambda *_: None
            )
            for path in (os.path.join(world, "fl26world.txt"), extra):
                with open(path, encoding="utf-8-sig") as f:
                    self.assertEqual(
                        f.read().strip(),
                        "confgroups slots=1:0 emblems="
                        "0:9900,1:9901,2:9902,3:9903,4:9904,5:9905",
                    )
            emblem = os.path.join(world, "common", "render", "symbol", "emblemLc")
            self.assertEqual(_read(os.path.join(emblem, "emb_9903_l.png")), b"logo3")


if __name__ == "__main__":
    unittest.main()
