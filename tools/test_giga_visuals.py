import unittest

from giga_visuals import _map_ids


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


if __name__ == "__main__":
    unittest.main()
