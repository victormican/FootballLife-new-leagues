import os
import sys

os.environ["FL26_CIDWIDE"] = "1"
sys.path.insert(0, "tools")
import leaguebuilder as B
import mkworld as W
import mkworld_conmebol as M

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.environ.get("FL26_PESDB") or os.path.join(
    os.path.dirname(ROOT), "pesdb", "_base"
)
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
GAME = os.path.join(ROOT, "out", "world-conmebol-game")


def try_plan(tag, rec):
    try:
        pl = B.plan(rec, B.base_dir(BASE))
        print(tag, "OK leagues", len(pl.get("leagues") or []))
        return pl
    except Exception as e:
        print(tag, "FAIL", e)
        return None


author = (
    B.recipe_from_plan(
        json.load(open(AUTHOR_PLAN, encoding="utf-8-sig")), B.base_dir(BASE)
    )
    if False
    else None
)
import json

author = B.recipe_from_plan(
    json.load(open(AUTHOR_PLAN, encoding="utf-8-sig")), B.base_dir(BASE)
)
for L in author.get("leagues") or []:
    L["mover"] = L.get("mover") or "regional"
B.use_game(GAME)
print(
    "CID_MAX",
    W.CID_MAX,
    "B.FL27",
    B.FL27,
    "B.CLUBS_MIN",
    B.CLUBS_MIN,
    "B.CLUBS_MAX",
    B.CLUBS_MAX,
)
pl = try_plan(
    "author",
    {
        "world": WORLD,
        "leagues": author.get("leagues") or [],
        "country_rules": ["argentina"],
        **{
            k: v
            for k, v in author.items()
            if k not in ("leagues", "world", "country_rules")
        },
    },
)
ours_recipe = M.recipe()
merged = {
    "world": WORLD,
    "leagues": (author.get("leagues") or [])
    + [
        L
        for L in (ours_recipe or {}).get("leagues") or []
        if str(L.get("country", "")).lower() != "argentina"
    ],
    "edits": author.get("edits") or {},
    "players": author.get("players") or {},
}
pl2 = try_plan("merged2", merged)
print("merged2 list len", len(merged.get("leagues") or []))
