"""Carry GigaPack's crests and league emblems to the ids the combined world uses.

GigaPack's pictures are named after the team and competition ids of its own plan
(e_073464_r.png, emb_0226_l.png).  Building the combined world renumbers almost
every Giga club (3,694 of 4,583), and leaguebuilder draws a placeholder for the
new id, so the game shows badges instead of the real crests even though every
GigaPack file is present in the livecpk root.  This module copies each Giga
picture under the id the installed plan actually names.

The match is by the stable NewLife club id first and (league, place) second, so
the 19 Primera C clubs now spread over our 27 groups and the Serie D moves keep
their pictures.  Game clubs we gave back (game_clubs with keep=True) are left
alone: their crest is the game's.  The match is saved as giga-visual-map.json
beside the plan, so installs never need the 286 MB GigaPack plan again.
"""

import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import bigjson

GIGA_ZIP = (
    os.environ.get("FL26_GIGA_ZIP") or r"C:\Users\viarm\Downloads\GigaPack-1.0.zip"
)
GIGA_PLAN = os.environ.get("FL26_GIGA_PLAN") or os.path.join(
    os.environ.get("TEMP", r"C:\Users\viarm\AppData\Local\Temp"),
    "opencode",
    "gigapack",
    "SiderAddons",
    "livecpk",
    "_FL26Megapack",
    "leaguebuilder-plan.json",
)
CREST = re.compile(r"^e_(\d{6})(.*)$")
EMBLEM = re.compile(r"^emb_(\d{4})(.*)$")
PREFIX = "SiderAddons/livecpk/_FL26Megapack/"
GROUPS = ("common/render/symbol/flag/", "common/render/symbol/emblemLc/")
MAP_FILE = "giga-visual-map.json"


def _index(plan):
    """{(league, place): team id}, {newlife id: team id}, {league: cid}, kept places."""
    by_place, by_nl, cids, kept = {}, {}, {}, {}
    for cup in (plan.get("ccups") or []) + (plan.get("home_cups") or []):
        name, cid = cup.get("name"), cup.get("cid")
        if name and cid:
            cids[name] = int(cid)
    for league in plan.get("leagues") or []:
        name = league.get("name")
        cid = league.get("cid")
        if name and cid:
            cids[name] = int(cid)
        teams = league.get("teams") or []
        nls = (league.get("newlife") or {}).get("clubs") or []
        for i, tid in enumerate(teams):
            if not tid:
                continue
            tid = int(tid)
            if name:
                by_place[(name, i)] = tid
            if i < len(nls) and nls[i]:
                by_nl.setdefault(int(nls[i]), tid)
            g = (league.get("game_clubs") or {}).get(str(i)) or {}
            if isinstance(g, dict) and g.get("keep"):
                kept[tid] = True
    return by_place, by_nl, cids, kept


def _map_ids(giga, final, log):
    gp, gn, gc, kept = _index(giga)
    fp, fn, fc, _ = _index(final)
    teams, leagues = {}, {}
    # NewLife id is stable across leagues, so it wins: Primera C's 19 clubs went
    # into our 27 numbered groups and Serie D moved, but kept their identities.
    for nl, tid in gn.items():
        if tid in kept:
            continue
        other = fn.get(nl)
        if other is not None:
            teams[tid] = other
    for key, tid in gp.items():
        if tid in kept or tid in teams:
            continue
        other = fp.get(key)
        if other is not None:
            teams[tid] = other
    for name, cid in gc.items():
        other = fc.get(name)
        if other is not None:
            leagues[cid] = other
    log(
        "GigaPack visual ids: %d clubs, %d competitions matched"
        % (len(teams), len(leagues))
    )
    return teams, leagues


def make_map(final_plan, out_path, giga_plan=GIGA_PLAN, log=print):
    """Save the id match beside the built plan, so an install needs no 286 MB plan."""
    giga = bigjson.load_path(giga_plan)
    final = bigjson.load_path(final_plan)
    teams, leagues = _map_ids(giga, final, log)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"teams": teams, "leagues": leagues}, f, ensure_ascii=False)
    log("GigaPack visual map written:", out_path)
    return teams, leagues


def carry(world, log=print, giga_zip=GIGA_ZIP, giga_plan=GIGA_PLAN, visual_map=None):
    """Overwrite the placeholders in `world` with GigaPack's real pictures."""
    visual_map = visual_map or os.path.join(world, MAP_FILE)
    if os.path.isfile(visual_map):
        with open(visual_map, encoding="utf-8") as f:
            saved = json.load(f)
        teams = {int(k): int(v) for k, v in saved["teams"].items()}
        leagues = {int(k): int(v) for k, v in saved["leagues"].items()}
        log(
            "GigaPack visual map: %d clubs, %d competitions"
            % (len(teams), len(leagues))
        )
    else:
        plan = os.path.join(world, "leaguebuilder-plan.json")
        if not os.path.isfile(plan) or not os.path.isfile(giga_plan):
            log("GigaPack visuals: plan not found, nothing to carry")
            return 0
        final = bigjson.load_path(plan)
        giga = bigjson.load_path(giga_plan)
        teams, leagues = _map_ids(giga, final, log)
        del giga, final

    copied = 0
    with zipfile.ZipFile(giga_zip) as z:
        for info in z.infolist():
            name = info.filename
            if info.is_dir() or not name.startswith(PREFIX + "common/render/symbol/"):
                continue
            group = name[len(PREFIX) :]
            if not group.startswith(GROUPS):
                continue
            base = group.rsplit("/", 1)[-1]
            m = CREST.match(base) if group.startswith(GROUPS[0]) else EMBLEM.match(base)
            if not m:
                continue
            ids = teams if m is not None and group.startswith(GROUPS[0]) else leagues
            target_id = ids.get(int(m.group(1)))
            if target_id is None:
                continue
            fmt = "e_%06d%s" if group.startswith(GROUPS[0]) else "emb_%04d%s"
            rel = group[: group.rindex("/") + 1] + fmt % (target_id, m.group(2))
            out = os.path.join(world, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with z.open(info) as src, open(out, "wb") as dst:
                dst.write(src.read())
            copied += 1
    log("GigaPack visuals: %d pictures carried to the combined world's ids" % copied)
    return copied


def main(argv=None):
    argv = argv or sys.argv[1:]
    game = os.environ.get("FL26_CAPS_GAME") or r"D:\SP Football Life 2027 - pruebas"
    world = (
        argv[0]
        if argv
        else os.path.join(game, "SiderAddons", "livecpk", "_FL26SouthAmerica")
    )
    carry(world)
    return 0


if __name__ == "__main__":
    sys.exit(main())
