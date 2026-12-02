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
import pesdb

GIGA_ZIP = os.environ.get("FL26_GIGA_ZIP") or r"D:\GigaPack-1.0.zip"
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


def _by_name(plan):
    """{club name (casefolded): team id} of a plan, from club_names beside teams"""
    out = {}
    for league in plan.get("leagues") or []:
        names = league.get("club_names") or []
        teams = league.get("teams") or []
        for i, tid in enumerate(teams):
            if not tid or i >= len(names):
                continue
            n = (names[i] or "").strip().casefold()
            if n:
                out.setdefault(n, int(tid))
    return out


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
    # the rebuilt plan shares no league ids with GigaPack's, so the club's own name is what
    # carries its crest across: same name, same club, whatever league it plays in now
    for n, tid in _by_name(giga).items():
        if tid in kept or tid in teams:
            continue
        other = _by_name(final).get(n)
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


def map_from_world(giga_plan, world, log=print):
    """{giga club id: world club id} by the club's name in the built Team.bin.

    The plan a build writes before B.build has no team ids yet, so the match by name against
    the table the build finally wrote is the only one that sees every club."""
    giga = bigjson.load_path(giga_plan)
    by_name = _by_name(giga)
    if not by_name:
        by_name = {}
        for L in giga.get("leagues") or []:
            tids, names = L.get("teams") or [], L.get("club_names") or []
            for i, tid in enumerate(tids):
                if tid and i < len(names) and names[i]:
                    by_name.setdefault(names[i].strip().casefold(), int(tid))
    db = os.path.join(world, "common", "etc", "pesdb")
    raw = open(os.path.join(db, "Team.bin"), "rb").read()
    t = pesdb.wesys_unpack(raw)
    world_of = {}
    for o in range(0, len(t) - 1532 + 1, 1532):
        tid = int.from_bytes(t[o + 8 : o + 12], "little")
        nm = t[o + 368 : o + 368 + 70].split(b"\0")[0].decode("utf-8", "replace")
        nm = nm.strip().casefold()
        if nm:
            world_of.setdefault(nm, tid)
    teams = {}
    for nm, gid in by_name.items():
        wid = world_of.get(nm)
        if wid is not None:
            teams[gid] = wid
    leagues = {}
    names = {}
    wf = os.path.join(world, "fl26world.txt")
    if os.path.isfile(wf):
        for line in open(wf, encoding="utf-8", errors="replace"):
            if line.startswith("league ") and " name=" in line:
                m = re.search(r"\bcid=(\d+)", line)
                if m:
                    names[line.split(" name=", 1)[1].strip().casefold()] = int(
                        m.group(1)
                    )
    for L in giga.get("leagues") or []:
        nm = (L.get("name") or "").strip().casefold()
        cid = L.get("cid")
        if isinstance(cid, int) and nm in names:
            leagues[cid] = names[nm]
    log(
        "GigaPack from the built world: %d clubs, %d competitions"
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


def _copy_pictures(items, world, teams, leagues):
    """items: [(group, file name, png bytes)] -> pictures written under final ids."""
    copied = 0
    for group, base, data in items:
        crest = group.startswith(GROUPS[0])
        m = CREST.match(base) if crest else EMBLEM.match(base)
        if not m:
            continue
        target_id = (teams if crest else leagues).get(int(m.group(1)))
        if target_id is None:
            continue
        fmt = "e_%06d%s" if crest else "emb_%04d%s"
        rel = group[: group.rindex("/") + 1] + fmt % (target_id, m.group(2))
        out = os.path.join(world, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "wb") as dst:
            dst.write(data)
        copied += 1
        # FL27 reads _r_w / _r_b for ids below 71578; the packs ship only
        # _w_l / _b_l there, so the drawn placeholders left by Build still win.
        if crest and m.group(2) == "_r.png":
            folder = os.path.dirname(out)
            for extra in ("_r_w", "_r_b"):
                alt = os.path.join(folder, "e_%06d%s.png" % (target_id, extra))
                if os.path.isfile(alt):
                    with open(alt, "wb") as dst:
                        dst.write(data)
                    copied += 1
    return copied


def carry_from_world(src, dst, log=print):
    """Carry the crests and emblems of a shipped world (Argentina) into `dst`."""
    a, b = (
        os.path.join(src, "leaguebuilder-plan.json"),
        os.path.join(dst, "leaguebuilder-plan.json"),
    )
    if not os.path.isfile(a) or not os.path.isfile(b):
        log("pack visuals: plan not found in " + src)
        return 0
    teams, leagues = _map_ids(bigjson.load_path(a), bigjson.load_path(b), log)
    items = []
    for group in GROUPS:
        folder = os.path.join(src, group.replace("/", os.sep))
        if not os.path.isdir(folder):
            continue
        for name in os.listdir(folder):
            path = os.path.join(folder, name)
            if os.path.isfile(path):
                items.append((group, name, open(path, "rb").read()))
    copied = _copy_pictures(items, dst, teams, leagues)
    log("pack visuals: %d pictures carried from %s" % (copied, os.path.basename(src)))
    return copied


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

    with zipfile.ZipFile(giga_zip) as z:
        items = []
        for info in z.infolist():
            name = info.filename
            if info.is_dir() or not name.startswith(PREFIX + "common/render/symbol/"):
                continue
            group = name[len(PREFIX) :]
            if group.startswith(GROUPS):
                items.append((group, group.rsplit("/", 1)[-1], z.read(info)))
    copied = _copy_pictures(items, world, teams, leagues)
    log("GigaPack visuals: %d pictures carried to the combined world's ids" % copied)
    return copied


CONF_NAMES = ("UEFA", "CONMEBOL", "CONCACAF", "AFC", "CAF", "OFC")


def prepare_confederation_logos(out_dir, giga_zip=GIGA_ZIP, log=print):
    """Real pictures for the plan's confederation_logos, so Build writes emblems=."""
    folder = os.path.join(out_dir, "conf-emblems")
    os.makedirs(folder, exist_ok=True)
    found = {}
    with zipfile.ZipFile(giga_zip) as z:
        names = z.namelist()
        for i, nm in enumerate(CONF_NAMES):
            for name in names:
                if name.endswith("/emb_%04d_l.png" % (9900 + i)):
                    path = os.path.join(folder, "emb_%04d_l.png" % (9900 + i))
                    with open(path, "wb") as f:
                        f.write(z.read(name))
                    found[nm] = path
                    break
    log("GigaPack confederation logos: %d/6 ready" % len(found))
    return found


def install_confederation_emblems(world, extra=None, giga_zip=GIGA_ZIP, log=print):
    """GigaPack's confederation logos need `emblems=` in fl26world.txt to show.

    Its emb_9900..9905 files are already served from the livecpk root; Build drops
    the line because the recipe's source/ paths are not on this PC (B447).
    """
    folder = os.path.join(world, "common/render/symbol/emblemLc")
    os.makedirs(folder, exist_ok=True)
    with zipfile.ZipFile(giga_zip) as z:
        names = z.namelist()
        for i in range(6):
            for name in names:
                if name.endswith("/emb_%04d_l.png" % (9900 + i)):
                    with open(os.path.join(folder, os.path.basename(name)), "wb") as f:
                        f.write(z.read(name))
                    break
    tag = " emblems=" + ",".join("%d:%d" % (g, 9900 + g) for g in range(6))
    for path in [os.path.join(world, "fl26world.txt")] + ([extra] if extra else []):
        if not path or not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8-sig") as f:
            lines = f.read().splitlines()
        changed = False
        for i, line in enumerate(lines):
            if line.startswith("confgroups ") and " emblems=" not in line:
                lines[i] = line + tag
                changed = True
        if changed:
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                f.write("\n".join(lines) + "\n")
            log("confederation emblems enabled in", path)
    return 0


def main(argv=None):
    argv = argv or sys.argv[1:]
    game = os.environ.get("FL26_CAPS_GAME") or r"D:\SP Football Life 2027 - pruebas"
    world = (
        argv[0]
        if argv
        else os.path.join(game, "SiderAddons", "livecpk", "_FL26SouthAmerica")
    )
    carry(world)
    live = os.path.join(game, "SiderAddons", "livecpk")
    for name in ("_FL26ArgentinaPack", "_FL26ArgentinaPack.old"):
        pack = os.path.join(live, name)
        if os.path.isdir(pack):
            carry_from_world(pack, world)
            break
    install_confederation_emblems(
        world, os.path.join(game, "SiderAddons", "modules", "fl26world.txt")
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
