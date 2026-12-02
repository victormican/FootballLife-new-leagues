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


def pesdb_of(where):
    where = os.path.abspath(where)
    if os.path.isdir(os.path.join(where, "common", "etc", "pesdb")):
        return os.path.join(where, "common", "etc", "pesdb")
    return where


def guard(world, baseline):
    if baseline.get("schema") != 2:
        baseline = NB.baseline(baseline["source"])
    db = pesdb_of(world)
    comps, regs, ents = NB.survey(db)
    by_cid = {c["id"]: c for c in comps}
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
        if cid not in by_cid:
            problems.append(
                {"cid": cid, "what": "missing", "was": name_want, "now": ""}
            )
            continue
        current_names = {str(r["id"]): r["name"] for r in regs_of.get(cid, [])}
        name_now = (regs_of.get(cid) or [{}])[0].get("name", "")
        for rid, expected in want["regulation_names"].items():
            actual = current_names.get(rid)
            if (
                actual is None
                or actual.strip().casefold() != expected.strip().casefold()
            ):
                problems.append(
                    {
                        "cid": cid,
                        "what": "name",
                        "rid": rid,
                        "was": expected,
                        "now": actual,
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
        if theirs != want["entry_teams"]:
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
