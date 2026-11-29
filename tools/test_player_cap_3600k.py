import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import lbplayers as P


class PlayerCap3600k(unittest.TestCase):
    def test_pid_max_matches_generated_caps(self):
        self.assertEqual(P.PID_MAX, 3598848)
        with open(
            os.path.join(ROOT, "sider", "fl26caps.fl27.lua"), encoding="utf-8"
        ) as f:
            head = f.read(4096)
        m = re.search(r"^Caps:\s*(.+)$", head, re.M)
        self.assertIsNotNone(m)
        caps = dict(kv.split("=", 1) for kv in m.group(1).split() if "=" in kv)
        self.assertEqual(int(caps["players"]), 3598865)
        self.assertEqual(int(caps["players"]), P.PID_MAX + 17)
        self.assertEqual(int(caps["players"]) % 32, 17)
        self.assertEqual(caps["pk32"], "1")

    def test_verifier_and_build_agree(self):
        with open(
            os.path.join(HERE, "verify_world_combined.py"), encoding="utf-8"
        ) as f:
            self.assertIn('("players", 3598865)', f.read())
        with open(os.path.join(HERE, "build_world_combined.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("B.SQUAD_BASE = B.SQUAD = B.SQUAD_FIT = 30", text)
        self.assertIn('merged["squad"] = 30', text)


if __name__ == "__main__":
    unittest.main()
