import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import new_tournament_emblems as N
from PIL import Image


class NewTournamentEmblems(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_nine_competitions_six_variants_each(self):
        count = N.write(self.dir, log=lambda *a: None)
        self.assertEqual(count, 9 * 6)
        folder = os.path.join(self.dir, N.REL)
        for cid in N.TOURNAMENTS:
            for suffix, px in N.VARIANTS:
                path = os.path.join(folder, "emb_%04d%s.png" % (cid, suffix))
                self.assertTrue(os.path.isfile(path), path)
                with Image.open(path) as img:
                    self.assertEqual(img.size, (px, px))
                    self.assertEqual(img.mode, "RGBA")

    def test_sources_are_bundled(self):
        for source, _label, _sub in N.TOURNAMENTS.values():
            if source:
                self.assertTrue(os.path.isfile(os.path.join(N.DATA, source)), source)


if __name__ == "__main__":
    unittest.main()
