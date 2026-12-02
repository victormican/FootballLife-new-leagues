"""Carry the Argentina PR171 author's kits and crests to the combined world's ids.

The author's world writes its uniform folders under `team id - 65536` (the old
low ids, e.g. folder 6045 is team 71664).  Those are not junk: with the bit 16
restored every folder is exactly one team of the author's own plan.  From there
the stable NewLife id, then club name and league, leads to the id the combined
plan actually uses, so the real uniforms can be installed instead of placeholders.

Only files whose id we can map are copied, and never over a GigaPack file that
the combined world already has.
"""

import os
import re
import shutil
from concurrent.futures import ThreadPoolExecutor

import bigjson

HERE = os.path.dirname(os.path.abspath(__file__))
PREFIX = "SiderAddons/livecpk/_FL26ArgentinaPack/"
BITS = 65536
UNIFORM = "common/character0/model/character/uniform/team/"
FLAG = "common/render/symbol/flag/"
EMBLEM = "common/render/symbol/emblemLc/"
CREST = re.compile(r"^e_(\d{6})(.*)$")
EMBLEM_RE = re.compile(r"^emb_(\d{4})(.*)$")


def _nl_maps(plan):
    """(NewLife id -> team id, team id -> NewLife id) of a plan."""
    by_nl, by_team = {}, {}
    for league in plan.get("leagues") or []:
        for nl, tid in (league.get("newlife_tid") or {}).items():
            try:
                nl, tid = int(nl), int(tid)
            except (TypeError, ValueError):
                continue
            by_nl[nl] = tid
            by_team[tid] = nl
    return by_nl, by_team


def _name_maps(plan, key="teams"):
    """{(league, club name): team id} and {club name: [team ids]} of a plan."""
    exact, by_name = {}, {}
    for league in plan.get("leagues") or []:
        teams = league.get(key) or league.get("prev_teams") or []
        names = league.get("club_names") or []
        for i, tid in enumerate(teams):
            if not isinstance(tid, int) or i >= len(names) or not names[i]:
                continue
            exact[(league.get("name") or "", names[i])] = tid
            by_name.setdefault(names[i], []).append(tid)
    return exact, by_name


def team_map(author, final, log=print):
    """{author team id: final team id}, by NewLife id first and name second."""
    an, a_by_team = _nl_maps(author)
    fn, _ = _nl_maps(final)
    mapped = {tid: fn[nl] for nl, tid in an.items() if nl in fn}

    a_exact, a_names = _name_maps(author)
    f_exact, f_names = _name_maps(final, "prev_teams")
    final_teams = {
        t
        for league in final.get("leagues") or []
        for t in (league.get("prev_teams") or league.get("teams") or [])
        if isinstance(t, int)
    }
    for (league, name), tid in a_exact.items():
        if tid in mapped:
            continue
        other = f_exact.get((league, name))
        if other is None:
            # A club kept in place keeps its old id: its kit folder already
            # uses that id (plus the high bit in the author's world).
            other = tid if tid in final_teams else None
        if other is None:
            candidates = f_names.get(name) or []
            other = candidates[0] if len(set(candidates)) == 1 else None
        if other is None and name:
            # The author sometimes shortens a name ("San Martín (SJ)"); the
            # combined plan spells it out ("San Martín de San Juan").
            head = re.split(r"\s*\(", name, 1)[0].strip().casefold()
            if head and head != name.casefold():
                # A qualifier in parentheses is usually a state/city hint
                # ("San Martín (SJ)" = San Juan): use it to pick the one
                # expanded name in the same league that starts with the head.
                hint = re.search(r"\(([^)]+)\)", name)
                hint = hint.group(1).casefold() if hint else ""
                in_league = [
                    (nm, t)
                    for (lg, nm), t in f_exact.items()
                    if lg == league and nm.casefold().startswith(head)
                ]
                if len(in_league) == 1:
                    other = in_league[0][1]
                elif hint:
                    found = {t for nm, t in in_league if hint[:3] in nm.casefold()}
                    if len(found) == 1:
                        other = found.pop()
        if other is not None:
            mapped[tid] = other
    log(
        "Argentina id map: %d author teams (%d by NewLife, %d by name)"
        % (
            len(mapped),
            sum(1 for tid in mapped if a_by_team.get(tid) in fn),
            len(mapped) - sum(1 for tid in mapped if a_by_team.get(tid) in fn),
        )
    )
    return mapped


def carry(world, log=print, plan=None):
    """Copy the author's unmistakable pictures and kits into `world`."""
    plan = plan or os.path.join(world, "leaguebuilder-plan.json")
    if not os.path.isfile(plan):
        log("Argentina assets: no combined plan")
        return 0
    author_plan_env = os.environ.get("FL26_AUTHOR_PLAN")
    if author_plan_env:
        source = os.path.dirname(author_plan_env)
    else:
        import glob

        app = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..",
            "out",
            "argentina-pr171-*",
            "world",
            "SiderAddons",
            "livecpk",
            "_FL26ArgentinaPack",
            "leaguebuilder-plan.json",
        )
        found = glob.glob(app)
        if not found:
            log("Argentina assets: no author plan")
            return 0
        source = os.path.dirname(max(found, key=os.path.getmtime))
    author_plan = os.path.join(source, "leaguebuilder-plan.json")
    if not os.path.isfile(author_plan):
        log("Argentina assets: no author plan at " + author_plan)
        return 0
    teams = team_map(bigjson.load_path(author_plan), bigjson.load_path(plan), log)
    copied = 0
    pairs = []  # (source, target): the copies run in parallel (30.11.2026)

    folder = os.path.join(source, UNIFORM.replace("/", os.sep))
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if not name.isdigit():
                continue
            tid = teams.get(int(name) + BITS)
            if tid is None:
                continue
            src = os.path.join(folder, name)
            dst = os.path.join(world, UNIFORM.replace("/", os.sep), str(tid))
            os.makedirs(dst, exist_ok=True)
            for file in os.listdir(src):
                target = os.path.join(dst, file.replace(name, str(tid), 1))
                if os.path.exists(target):
                    continue
                pairs.append((os.path.join(src, file), target))

    for group, pattern in ((FLAG, CREST), (EMBLEM, EMBLEM_RE)):
        folder = os.path.join(source, group.replace("/", os.sep))
        if not os.path.isdir(folder):
            continue
        for name in os.listdir(folder):
            if not os.path.isfile(os.path.join(folder, name)):
                continue
            match = pattern.match(name)
            if not match:
                continue
            # Crests already use the author's high team ids (e_071581), unlike
            # the uniform folders, which use the same ids without bit 16.
            if group == FLAG and int(match.group(1)) in teams:
                tid = teams[int(match.group(1))]
            elif group == EMBLEM:
                tid = None
            else:
                continue
            if tid is None:
                continue
            target = os.path.join(
                world,
                group.replace("/", os.sep),
                "e_%06d%s" % (tid, match.group(2)),
            )
            if os.path.exists(target):
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            pairs.append((os.path.join(folder, name), target))
    if pairs:
        with ThreadPoolExecutor(max_workers=min(16, (os.cpu_count() or 4) * 2)) as pool:
            list(pool.map(lambda p: shutil.copy2(*p), pairs))
        copied = len(pairs)
    log("Argentina assets: %d kits/crests carried to the combined world" % copied)
    return copied
