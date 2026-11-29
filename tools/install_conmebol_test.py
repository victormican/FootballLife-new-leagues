"""Install the compiled Conmebol pack and world in the throwaway FL27 copy only.

    python tools/install_conmebol_test.py

Uses leaguebuilder's own install_modules and switch_on, so every replaced file is kept as a
restore point. The original D:\\SP Football Life 2027 is never a valid destination.
"""

import os
import shutil
import sys

sys.path.insert(0, "tools")
import leaguebuilder as B

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GAME = "D:/SP Football Life 2027 - pruebas"
PACK = os.path.join(ROOT, "out", "lbpack-south-america")
WORLD = "_FL27ConmebolTest"
SRC = os.path.join(ROOT, "out", "world-conmebol-game", "SiderAddons", "livecpk", WORLD)


def main():
    if not os.path.isdir(GAME):
        raise SystemExit("missing test game: " + GAME)
    if GAME.rstrip("/\\").lower().endswith("football life 2027"):
        raise SystemExit("refusing to touch the original game")
    if not os.path.exists(os.path.join(PACK, "modules.txt")):
        raise SystemExit(
            "compile the pack first: python tools/lbpack.py out/lbpack-south-america"
        )
    if not os.path.exists(os.path.join(SRC, B.MARK)):
        raise SystemExit("build the world first: python tools/build_world_conmebol.py")
    dst = os.path.join(B.siderdir.find(GAME), "livecpk", WORLD)
    if os.path.exists(dst):
        bak = dst + ".old"
        if os.path.exists(bak):
            shutil.rmtree(bak)
        os.rename(dst, bak)
        print("old world kept as", bak)
    shutil.copytree(SRC, dst)
    print("world copied to", dst)

    B.pack_dir = lambda: PACK
    B.install_modules(GAME, log=print)
    B.switch_on(WORLD, GAME, log=print)
    live = B.live_world(GAME)
    print("live world:", live)
    if live != WORLD:
        raise SystemExit("switch_on did not activate " + WORLD)
    with open(os.path.join(dst, B.MARK), encoding="utf-8") as f:
        head = [ln for ln in f if ln.startswith("world ")]
    print("world line:", head[:1])


if __name__ == "__main__":
    main()
