"""The game's own competitions, frozen as a baseline: every one of them, byte for byte.

    python native_baseline.py [--base <pesdb>] [--out out/native-base.json]

The base is the game's own tables (out/conmebol-base).  For each competition it keeps the
sha256 of its Competition.bin row, of each of its CompetitionRegulation.bin rows and of each
of its CompetitionEntry.bin rows, plus the slots those entries sit on.  native_guard.py then
refuses a world that changes, drops or takes over any of them.
"""

import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb

ROOT = os.path.dirname(HERE)
DEFAULT_BASE = os.path.join(ROOT, "out", "conmebol-base")
DEFAULT_OUT = os.path.join(ROOT, "out", "native-base.json")
NATIVE_CID_MAX = 255


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()[:32]


def tables(db):
    out = {}
    for name in ("Competition", "CompetitionRegulation", "CompetitionEntry"):
        with open(os.path.join(db, name + ".bin"), "rb") as f:
            out[name] = pesdb.wesys_unpack(f.read())
    return out


def team_names(db):
    """{team id: its name} of a Team.bin: the game's own identity for a club, which survives
    the renumbering a world does (a refilled cup keeps its clubs, not their old ids)."""
    path = os.path.join(db, "Team.bin")
    if not os.path.isfile(path):
        return {}
    t = pesdb.wesys_unpack(open(path, "rb").read())
    out = {}
    for o in range(0, len(t) - 1532 + 1, 1532):
        tid = int.from_bytes(t[o + 8 : o + 12], "little")
        nm = t[o + 368 : o + 368 + 70].split(b"\0")[0].decode("utf-8", "replace")
        out[tid] = nm.strip()
    return out


def survey(db):
    t = tables(db)
    comps = pesdb.comp_rows(t["Competition"])
    regs = pesdb.reg_rows(t["CompetitionRegulation"])
    for r in regs:
        r["id"] = int.from_bytes(r["raw"][2:4], "little")
    ents = pesdb.entry_rows(t["CompetitionEntry"])
    return comps, regs, ents


def baseline(db):
    comps, regs, ents = survey(db)
    names = team_names(db)
    native = {}
    for c in comps:
        cid = c["id"]
        if cid > NATIVE_CID_MAX:
            continue
        mine = [r for r in regs if r["comp"] == cid]
        rows = [e for e in ents if e["comp"] == cid]
        native[str(cid)] = {
            "area": c["area"],
            "conf": c["conf"],
            "flags": c["flags"],
            "code": c["code"],
            "comp": sha(c["raw"]),
            "regulations": {str(r["id"]): sha(r["raw"]) for r in mine},
            "regulation_names": {str(r["id"]): r["name"] for r in mine},
            "entries": {str(e["team"]): sha(e["raw"]) for e in rows},
            "entry_teams": sorted(e["team"] for e in rows),
            "entry_names": {str(e["team"]): names.get(e["team"], "") for e in rows},
        }
    return {
        "source": os.path.abspath(db),
        "competitions": len(native),
        "regulations": sum(len(v["regulations"]) for v in native.values()),
        "entries": sum(len(v["entries"]) for v in native.values()),
        "schema": 3,
        "native": native,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()
    data = baseline(args.base)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(
        "native baseline: %d competitions, %d regulations, %d entries -> %s"
        % (
            data["competitions"],
            data["regulations"],
            data["entries"],
            args.out,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
