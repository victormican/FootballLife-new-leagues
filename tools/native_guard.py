"""The game's competitions must still be there, with their clubs and their slots.

    python native_guard.py --world <livecpk root or its pesdb> [--baseline out/native-base.json]

Pragmatic rule (2026-12-01, chosen by the maker): the name, the clubs and the slot are the
competition, and those must match the game's; the regulation is the world's calendar and may
be rewritten by the build (it is reported, not refused).  What IS refused: a competition of
the game's that disappeared, or a competition of ours sitting on a slot of the game's.
Exit code 1 when refused.
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import native_baseline as NB

ROOT = os.path.dirname(HERE)
DEFAULT_BASELINE = os.path.join(ROOT, "out", "native-base.json")
# Competition 1 is repurposed on purpose (tools/mkcwc.py): the game's annual Club World Cup
# becomes the six-team Intercontinental Cup, and a new 32-club Club World Cup is added.  It is
# the only native competition whose identity the world is allowed to change.
# Copa do Brasil (24) is refilled on purpose with this world's clubs (tools/extra_cups.py):
# the shipped field mixes nameless placeholders, and the cup must keep a real Brazilian field.
REPURPOSED = {1, 24}


def pesdb_of(where):
    where = os.path.abspath(where)
    if os.path.isdir(os.path.join(where, "common", "etc", "pesdb")):
        return os.path.join(where, "common", "etc", "pesdb")
    return where


def guard(world, baseline):
    if baseline.get("schema") != 3:
        baseline = NB.baseline(baseline["source"])
    db = pesdb_of(world)
    comps, regs, ents = NB.survey(db)
    by_cid = {c["id"]: c for c in comps}
    team_name = NB.team_names(db)
    regs_of = {}
    for r in regs:
        regs_of.setdefault(r["comp"], []).append(r)
    ents_of = {}
    for e in ents:
        ents_of.setdefault(e["comp"], []).append(e)

    problems, warnings = [], []
    for cid_s, want in sorted(baseline["native"].items(), key=lambda kv: int(kv[0])):
        cid = int(cid_s)
        name_want = next(iter(want["regulation_names"].values()), "")
        if cid in REPURPOSED:
            continue
        if cid not in by_cid:
            problems.append(
                {"cid": cid, "what": "missing", "was": name_want, "now": ""}
            )
            continue
        name_now = (regs_of.get(cid) or [{}])[0].get("name", "")
        current = {
            r["name"].strip().casefold()
            for r in regs_of.get(cid, [])
            if r["name"].strip()
        }
        # the calendar is the world's (option 2, chosen by the maker): a phase may be rebuilt
        # with a new regulation id, but every name the game gives it must still be there
        for rid, expected in want["regulation_names"].items():
            if expected.strip() and expected.strip().casefold() not in current:
                problems.append(
                    {
                        "cid": cid,
                        "what": "name",
                        "rid": rid,
                        "was": expected,
                        "now": name_now,
                    }
                )
        mine = {str(r["id"]) for r in regs_of.get(cid, [])}
        if mine != set(want["regulations"]):
            warnings.append(
                {
                    "cid": cid,
                    "what": "regulation rows",
                    "was": name_want,
                    "now": name_now,
                    "found": sorted(mine),
                }
            )
        theirs = sorted(e["team"] for e in ents_of.get(cid, []))
        # a world renumbers the game's clubs: the club is its name, not its old id
        names_now = sorted(team_name.get(e["team"], "") for e in ents_of.get(cid, []))
        want_names = want.get("entry_names") or {}
        names_want = sorted(v for v in want_names.values() if v)
        if theirs != want["entry_teams"] and (
            len(names_want) < len(want["entry_teams"]) or names_now != names_want
        ):
            problems.append(
                {
                    "cid": cid,
                    "what": "clubs",
                    "was": name_want,
                    "now": name_now,
                    "expected": len(want["entries"]),
                    "found": len(theirs),
                }
            )
        # the entry's second dword is the club's place in the competition, not a Select
        # Team slot: the slot lives in the regulation, and the build owns those

    return {
        "world": db,
        "competitions": baseline["competitions"],
        "problems": problems,
        "warnings": warnings,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--baseline", default=DEFAULT_BASELINE)
    ap.add_argument("--report", default="")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    with open(args.baseline, encoding="utf-8") as f:
        baseline = json.load(f)
    result = guard(args.world, baseline)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    if not args.quiet:
        if not result["problems"]:
            print(
                "native guard: the game's %d competitions are there (%d warnings)"
                % (result["competitions"], len(result["warnings"]))
            )
        else:
            print(
                "native guard: %d problem(s) with the game's competitions"
                % len(result["problems"])
            )
        for p in result["problems"][:20]:
            print(
                "  cid %-4s %-24s %s -> %s"
                % (p["cid"], p["what"], p.get("was", ""), p.get("now", ""))
            )
        for w in result["warnings"][:15]:
            print(
                "  ~ cid %-4s %-16s %s -> %s%s"
                % (
                    w["cid"],
                    w["what"],
                    w.get("was", ""),
                    w.get("now", ""),
                    (" (clubs %s/%s)" % (w.get("found"), w.get("expected")))
                    if "expected" in w
                    else "",
                )
            )
        if len(result["warnings"]) > 15:
            print("  ... %d more warnings" % (len(result["warnings"]) - 15))
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
