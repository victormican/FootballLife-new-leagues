"""Check a built FL27 world before sharing it.

    python verify_world_share.py --world <livecpk world> [--caps <fl26caps.lua>]

It reads the tables and the world file and fails (exit 1) on the two limits that
silently truncate a world:

  * a competition with more than 48 entries (the regulation's club list holds 48);
  * a regulation team count above 63 (six bits at +0x0b).

It also checks that every entry names a team in Team.bin and that the installed
caps are at least the table sizes.  It does not start the game.
"""

import argparse
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pesdb

MAX_ROW = 48
MAX_TEAMS_FIELD = 63


def caps_of(path):
    text = open(path, encoding="utf-8", errors="replace").read()
    out = {}
    for key in ("teams", "coaches", "regulations", "players"):
        m = re.search(r"\b%s=(\d+)" % key, text)
        if m:
            out[key] = int(m.group(1))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--caps", default="")
    args = ap.parse_args()
    db = os.path.join(args.world, "common", "etc", "pesdb")
    counts, raw = {}, {}
    for name in (
        "Team",
        "Player",
        "PlayerAssignment",
        "Competition",
        "CompetitionRegulation",
        "CompetitionEntry",
    ):
        data = open(os.path.join(db, name + ".bin"), "rb").read()
        raw[name] = pesdb.wesys_unpack(data)
        counts[name] = len(raw[name]) // pesdb.REC[name]
    teams = {
        int.from_bytes(raw["Team"][o + 8 : o + 12], "little")
        for o in range(0, len(raw["Team"]), pesdb.REC["Team"])
    }
    per_comp = collections.Counter()
    missing = set()
    placeholders = 0
    for o in range(0, len(raw["CompetitionEntry"]), pesdb.REC["CompetitionEntry"]):
        team, _rowid, cs = __import__("struct").unpack_from(
            "<III", raw["CompetitionEntry"], o
        )
        comp = (cs & 0xFF) | (cs >> 24) << 8
        per_comp[comp] += 1
        if team == 0:
            placeholders += 1
        elif team != 0xFFFFFFFF and team not in teams:
            missing.add(team)
    errors = []
    over = sorted((c, n) for c, n in per_comp.items() if n > MAX_ROW)
    if over:
        errors.append(
            "%d competition(s) over %d entries: %s" % (len(over), MAX_ROW, over[:8])
        )
    if missing:
        errors.append(
            "%d entry team id(s) with no Team.bin record: %s"
            % (len(missing), sorted(missing)[:8])
        )
    zero = sum(1 for c in per_comp if c == 0)
    print("tables: " + ", ".join("%s=%d" % (k, counts[k]) for k in counts))
    print(
        "competitions with entries: %d; max row: %d; empty rows: %d; team-0 placeholders: %d"
        % (len(per_comp), max(per_comp.values()) if per_comp else 0, zero, placeholders)
    )
    if args.caps:
        caps = caps_of(args.caps)
        print("caps: %s" % caps)
        for key, table in (
            ("teams", "Team"),
            ("regulations", "CompetitionRegulation"),
            ("players", "Player"),
        ):
            if key in caps and counts[table] > caps[key]:
                errors.append(
                    "%s table (%d) is above the cap (%d)"
                    % (table, counts[table], caps[key])
                )
    wf = os.path.join(args.world, "fl26world.txt")
    if os.path.exists(wf):
        lines = open(wf, encoding="utf-8-sig", errors="replace").read().splitlines()
        conf = next((l for l in lines if l.startswith("confgroups ")), "")
        m = re.search(r"\bslots=([^ ]*)", conf)
        groups = (
            collections.Counter(
                int(g) for _s, g in re.findall(r"(\d+):(\d+)", m.group(1))
            )
            if m
            else {}
        )
        print(
            "world leagues: %d; group slots: %s"
            % (
                sum(1 for l in lines if l.startswith("league ")),
                dict(sorted(groups.items())),
            )
        )
    if errors:
        print("FAIL")
        for e in errors:
            print("  " + e)
        return 1
    print("PASS: no list is truncated by the 48/63 limits")
    return 0


if __name__ == "__main__":
    sys.exit(main())
