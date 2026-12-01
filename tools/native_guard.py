"""Refuse a world that changes, drops or takes over one of the game's own competitions.

    python native_guard.py --world <livecpk root or its pesdb> [--baseline out/native-base.json]
                           [--report out/native-guard.json] [--quiet]

Exit code 1 when a native competition is not byte for byte what the game shipped, and the
report says which ones and what plays there now.  build_world_combined.py runs it before the
world is installed, so a build that empties a native slot (the Premier League turned into a
one-club "Navarre") cannot reach the game.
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
    db = pesdb_of(world)
    comps, regs, ents = NB.survey(db)
    by_cid = {c["id"]: c for c in comps}
    regs_of = {}
    for r in regs:
        regs_of.setdefault(r["comp"], []).append(r)
    ents_of = {}
    for e in ents:
        ents_of.setdefault(e["comp"], []).append(e)

    problems, changed = [], []
    for cid_s, want in sorted(baseline["native"].items(), key=lambda kv: int(kv[0])):
        cid = int(cid_s)
        now = by_cid.get(cid)
        name_now = (regs_of.get(cid) or [{}])[0].get("name", "")
        name_want = next(iter(want["regulation_names"].values()), "")
        if now is None:
            problems.append(
                {"cid": cid, "what": "missing", "was": name_want, "now": ""}
            )
            continue
        if NB.sha(now["raw"]) != want["comp"]:
            problems.append(
                {"cid": cid, "what": "row changed", "was": name_want, "now": name_now}
            )
        mine = {str(r["id"]): NB.sha(r["raw"]) for r in regs_of.get(cid, [])}
        if mine != want["regulations"]:
            problems.append(
                {
                    "cid": cid,
                    "what": "regulation changed",
                    "was": name_want,
                    "now": name_now,
                    "expected": sorted(want["regulations"]),
                    "found": sorted(mine),
                }
            )
        theirs = {str(e["team"]): NB.sha(e["raw"]) for e in ents_of.get(cid, [])}
        if theirs != want["entries"]:
            problems.append(
                {
                    "cid": cid,
                    "what": "entries changed",
                    "was": name_want,
                    "now": name_now,
                    "expected": len(want["entries"]),
                    "found": len(theirs),
                }
            )
        slots = sorted({e["slot"] for e in ents_of.get(cid, []) if e["slot"]})
        if slots != want["slots"]:
            problems.append(
                {
                    "cid": cid,
                    "what": "slot changed",
                    "was": name_want,
                    "now": name_now,
                    "expected": want["slots"],
                    "found": slots,
                }
            )
        if NB.sha(now["raw"]) != want["comp"]:
            changed.append(cid)

    native_slots = set(baseline["slots"])
    taken = []
    for cid, rows in ents_of.items():
        if str(cid) in baseline["native"]:
            continue
        for e in rows:
            if e["slot"] and e["slot"] in native_slots:
                taken.append({"cid": cid, "slot": e["slot"], "team": e["team"]})
    if taken:
        problems.append(
            {
                "cid": 0,
                "what": "a slot of the game's is used by another competition",
                "count": len(taken),
                "sample": taken[:10],
            }
        )

    return {"world": db, "competitions": baseline["competitions"], "problems": problems}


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
                "native guard: the game's %d competitions are untouched"
                % result["competitions"]
            )
        else:
            print(
                "native guard: %d problem(s) with the game's %d competitions"
                % (len(result["problems"]), result["competitions"])
            )
            for p in result["problems"][:40]:
                print(
                    "  cid %-4s %-24s %s -> %s"
                    % (p["cid"], p["what"], p.get("was", ""), p.get("now", ""))
                )
            if len(result["problems"]) > 40:
                print("  ... %d more" % (len(result["problems"]) - 40))
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
