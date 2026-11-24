"""Install the merged world (CONMEBOL + Mexico + USA) into the FL27 test copy."""

import os
import re
import shutil
import sys

sys.path.insert(0, "tools")
import leaguebuilder as B

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GAME = "D:/SP Football Life 2027 - pruebas"
PACK = os.path.join(ROOT, "out", "lbpack-south-america")
WORLD = "_FL26SouthAmerica"
SRC = os.path.join(
    ROOT, "out", "world-south-america-arg", "SiderAddons", "livecpk", WORLD
)


def normalize_roots():
    """Keep exactly one league-builder world active in Sider's cpk.root list."""
    ini = os.path.join(B.siderdir.find(GAME), "sider.ini")
    with open(ini, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    keep = 'cpk.root = ".\\livecpk\\%s"' % WORLD
    kept = []
    quoted = re.compile(r'"([^"]+)"')
    for line in lines:
        stripped = line.strip()
        if stripped.lower().startswith("cpk.root"):
            m = quoted.search(stripped)
            target = os.path.basename(m.group(1).replace("/", "\\")) if m else ""
            if target.lower() == WORLD.lower():
                if keep not in kept:
                    kept.append(keep)
                continue
            if target.lower().startswith(("_fl26", "_fl27")):
                continue
        kept.append(line)
    with open(ini, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(kept) + "\n")
    print("sider.ini: one active world:", WORLD)


def main():
    if not os.path.isdir(GAME):
        raise SystemExit("missing test game: " + GAME)
    if GAME.rstrip("/\\").lower().endswith("football life 2027"):
        raise SystemExit("refusing to touch the original game")
    if not os.path.exists(os.path.join(PACK, "modules.txt")):
        raise SystemExit("compile the pack first")
    if not os.path.exists(os.path.join(SRC, B.MARK)):
        raise SystemExit("build the world first")
    dst = os.path.join(B.siderdir.find(GAME), "livecpk", WORLD)
    if os.path.exists(dst):
        bak = dst + ".old"
        if os.path.exists(bak):
            shutil.rmtree(bak)
        os.rename(dst, bak)
        print("old world kept as", bak)
    arg_dst = os.path.join(B.siderdir.find(GAME), "livecpk", "_FL26ArgentinaPack")
    if os.path.exists(arg_dst):
        bak = arg_dst + ".old"
        if os.path.exists(bak):
            shutil.rmtree(bak)
        os.rename(arg_dst, bak)
        print("Argentina world kept as", bak)
    shutil.copytree(SRC, dst)
    print("world copied to", dst)

    B.pack_dir = lambda: PACK
    B.install_modules(GAME, log=print)
    moddir = os.path.join(B.siderdir.find(GAME), "modules")
    native = os.path.join(ROOT, "tools", "native")
    sider = os.path.join(ROOT, "sider")
    for name in (
        "fl26join.dll",
        "fl26swiss.dll",
        "fl26chain.dll",
        "fl26confgroups.dll",
    ):
        srcp = os.path.join(native, name)
        if os.path.exists(srcp):
            shutil.copy2(srcp, os.path.join(moddir, name))
            print("copied", name)
    lua_map = {
        "fl26joindll.lua": os.path.join(sider, "fl26joindll.lua"),
        "fl26swiss.lua": os.path.join(sider, "experimental", "fl26swiss.lua"),
        "fl26confgroups.lua": os.path.join(sider, "experimental", "fl26confgroups.lua"),
    }
    for name, srcp in lua_map.items():
        if os.path.exists(srcp):
            shutil.copy2(srcp, os.path.join(moddir, name))
            print("copied", lua_map and name)
    B.switch_on(WORLD, GAME, log=print)
    normalize_roots()
    live = B.live_world(GAME)
    print("live world:", live)
    if live != WORLD:
        raise SystemExit("switch_on did not activate " + WORLD)
    print("INSTALLED", live)


if __name__ == "__main__":
    main()
