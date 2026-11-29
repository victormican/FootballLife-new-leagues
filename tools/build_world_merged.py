"""Build the merged world: the author's Argentina (PR #171) plus CONMEBOL, Mexico and USA."""

import json
import os
import shutil
import sys

os.environ["FL26_CIDWIDE"] = "1"
sys.path.insert(0, "tools")
import conmebol_groups as G
import conmebol_world_lines as W
import leaguebuilder as B
import mkworld_conmebol as M

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.environ.get("FL26_PESDB") or os.path.join(
    os.path.dirname(ROOT), "pesdb", "_base"
)
GAME = os.path.join(ROOT, "out", "world-south-america-arg")
CAPS_GAME = os.environ.get("FL26_CAPS_GAME") or r"D:\SP Football Life 2027 - pruebas"
WORLD = "_FL26SouthAmerica"
AUTHOR_PLAN = os.path.join(
    ROOT,
    "out",
    "argentina-pr171-20261123-134746",
    "world",
    "SiderAddons",
    "livecpk",
    "_FL26ArgentinaPack",
    "leaguebuilder-plan.json",
)


def merged_recipe():
    author = B.recipe_from_plan(
        json.load(open(AUTHOR_PLAN, encoding="utf-8-sig")), B.base_dir(BASE)
    )
    for L in author.get("leagues") or []:
        L["mover"] = L.get("mover") or "regional"
    ours = M.recipe()
    return {
        "world": WORLD,
        "leagues": (author.get("leagues") or [])
        + [
            L
            for L in (ours.get("leagues") or [])
            if str(L.get("country", "")).lower() != "argentina"
        ],
        "edits": author.get("edits") or {},
        "players": author.get("players") or {},
        "uecl": author.get("uecl"),
        "uecl_logo": author.get("uecl_logo"),
        "uecl_name": author.get("uecl_name"),
        "editable_kits": author.get("editable_kits"),
        "game_seasons": author.get("game_seasons"),
        "cafsc": author.get("cafsc"),
        "club_money": author.get("club_money"),
        "conmebol_associations": author.get("conmebol_associations"),
        "squad": author.get("squad"),
        "trophies": author.get("trophies"),
        "trophy_variants": author.get("trophy_variants"),
        "country_rules": ["argentina"],
    }


def main():
    os.makedirs(os.path.join(GAME, "SiderAddons", "livecpk"), exist_ok=True)
    modules = os.path.join(GAME, "SiderAddons", "modules")
    os.makedirs(modules, exist_ok=True)
    srcmods = os.path.join(B.siderdir.find(CAPS_GAME), "modules")
    for name in ("fl26caps.lua", "fl26match.lua", "fl26slots250.lua"):
        src = os.path.join(srcmods, name)
        if not os.path.exists(src):
            raise SystemExit("missing installed module: " + src)
        shutil.copy2(src, os.path.join(modules, name))
    with open(os.path.join(GAME, "FL_2027.exe"), "wb") as f:
        f.write(b"MZ")
    B.use_game(GAME)
    # The build folder copies the installed caps set (8000 clubs, 180017 players
    # with pk32), so the European pyramids fit without shrinking every squad.
    B.SQUAD_FIT = 17
    recipe = G.annotate(merged_recipe())
    pl = B.plan(recipe, B.base_dir(BASE))
    regional = [
        L
        for L in pl["leagues"]
        if L["country"] == 144 and L["name"].startswith("Regional ")
    ]
    assert len(regional) == 70, "Argentina must keep the author's 70 regional zones"
    assert not any("Major League Soccer" in L["name"] for L in pl["leagues"]), (
        "MLS is shipped; do not create a second one"
    )
    europe = {204, 208, 210, 215, 228, 236}
    eu_leagues = [L for L in pl["leagues"] if L.get("country") in europe]
    assert len(eu_leagues) >= 120, "six European pyramids are missing leagues"
    print(
        "CHECK Argentina regional zones=%d, MLS duplicated=%s, Europe leagues=%d"
        % (
            len(regional),
            any("Major League Soccer" in L["name"] for L in pl["leagues"]),
            len(eu_leagues),
        )
    )
    said = []
    B.build(pl, B.base_dir(BASE), GAME, True, log=said.append)
    world = os.path.join(GAME, "SiderAddons", "livecpk", WORLD)
    world_file = os.path.join(world, "fl26world.txt")
    G.apply(pl, world_file, said.append)
    W.wire(world_file)
    print("WORLD", world)
    print("LOG", len(said), "lines")
    for line in said[:40]:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
