import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import leaguebuilder as B
import mkworld_conmebol as M

GAME = os.path.join(ROOT, "out", "world-conmebol-game")
BASE = os.path.join(ROOT, "out", "conmebol-base")
B.use_game(GAME)
r = M.recipe()
base = B.base_dir(BASE)
try:
    pl = B.plan(r, base)
    print("OK", len(pl["leagues"]), "leagues", len(pl.get("gsets", [])), "gsets")
except B.PlanProblems as e:
    print(len(e.problems), "problems")
    for t, w in e.problems:
        print(t)
