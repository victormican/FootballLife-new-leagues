import sys

sys.path.insert(0, "tools")
import leaguebuilder as B
import mkworld_conmebol as M

B.FL27 = True
B.CLUBS_MIN = 4
r = M.recipe()
base = B.base_dir("C:/Users/viarm/test-carpeta/pesdb/_base")
try:
    pl = B.plan(r, base)
    print("OK", len(pl["leagues"]), "leagues", len(pl.get("gsets", [])), "gsets")
except B.PlanProblems as e:
    print(len(e.problems), "problems")
    for t, w in e.problems:
        print(t)
