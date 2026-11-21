"""Build the five-country test world offline, into a throwaway FL27-shaped game folder.

    python tools/build_world_conmebol.py

Prints the folder of the generated world. Nothing is installed in a real game.
"""

import os
import sys

sys.path.insert(0, "tools")
import conmebol_world_lines as W
import leaguebuilder as B
import mkworld_conmebol as M

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GAME = os.path.join(ROOT, "out", "world-conmebol-game")
BASE = os.environ.get("FL26_PESDB") or os.path.join(
    os.path.dirname(ROOT), "pesdb", "_base"
)


def main():
    os.makedirs(os.path.join(GAME, "SiderAddons", "livecpk"), exist_ok=True)
    exe = os.path.join(GAME, "FL_2027.exe")
    if not os.path.exists(exe):
        with open(exe, "wb") as f:
            f.write(b"MZ")
    B.FL27 = True
    B.CLUBS_MIN = 4
    recipe = M.recipe()
    pl = B.plan(recipe, B.base_dir(BASE))
    said = []
    B.build(pl, B.base_dir(BASE), GAME, True, log=said.append)
    world = os.path.join(GAME, "SiderAddons", "livecpk", recipe["world"])
    W.wire(os.path.join(world, "fl26world.txt"))
    print("WORLD", world)
    print("LOG", len(said), "lines")
    for line in said[:20]:
        print(line)


if __name__ == "__main__":
    main()
