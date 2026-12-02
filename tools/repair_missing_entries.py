"""Repair CompetitionEntry rows that name a team id no longer in Team.bin.

    python repair_missing_entries.py --world <world> --base <base Team.bin> [--apply]

The native competitions were restored byte for byte while the clubs were rebuilt
under new ids, so a Bundesliga entry could still name Wolfsburg's old id.  This
maps each missing id to the club of the same name in the current Team.bin, with a
short alias table for the names the rebuild shortened.  Team 0 is left alone: it
is the game's placeholder in a cup, not a club.
"""

import argparse
import collections
import os
import shutil
import struct
import sys
import time
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pesdb

ALIASES = {
    268: 71727,  # Real Zaragoza -> Zaragoza
    2188: 71728,  # SD Huesca -> Huesca
    2614: 71720,  # CD Tondela -> Tondela
    2616: 71725,  # CD Mirandes -> Mirandes
    3099: 71686,  # FCV Dender -> FCV Dender EH
    4959: 77713,  # Paysandu (Brazil) -> Paysandu in Serie C
    5009: 71698,  # FC Heidenheim 1846 -> 1. FC Heidenheim 1846
    5229: 71689,  # FC Fredericia -> Fodbold Club Fredericia
    5319: 71724,  # Livingston FC -> Livingston
    5652: 71730,  # Fatih Karagumruk -> Fatih Karagumruk A.S.
}


def norm(s):
    s = (
        unicodedata.normalize("NFKD", s or "")
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return "".join(c for c in s if c.isalnum())


def team_names(raw):
    out = {}
    for o in range(0, len(raw), 1532):
        out[struct.unpack_from("<I", raw, o + 8)[0]] = (
            raw[o + 0x170 : o + 0x170 + 0x46].split(b"\0")[0].decode("utf-8", "replace")
        )
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    db = os.path.join(args.world, "common", "etc", "pesdb")
    cur_raw = pesdb.wesys_unpack(open(os.path.join(db, "Team.bin"), "rb").read())
    base_raw = pesdb.wesys_unpack(open(args.base, "rb").read())
    current = team_names(cur_raw)
    base = team_names(base_raw)
    by_name = collections.defaultdict(list)
    for tid, name in current.items():
        by_name[norm(name)].append(tid)
    data = open(os.path.join(db, "CompetitionEntry.bin"), "rb").read()
    header = data[:3]
    ents = bytearray(pesdb.wesys_unpack(data))
    entry_rec = pesdb.REC["CompetitionEntry"]
    missing = collections.Counter()
    for o in range(0, len(ents), entry_rec):
        tid = struct.unpack_from("<I", ents, o)[0]
        if tid not in (0, 0xFFFFFFFF) and tid not in current:
            missing[tid] += 1
    print("missing ids:", len(missing), "entries:", sum(missing.values()))
    pairs, unresolved = {}, {}
    for tid in missing:
        target = ALIASES.get(tid)
        if target is None:
            hits = by_name.get(norm(base.get(tid, "")), [])
            target = hits[0] if len(hits) == 1 else None
        if target is None or target not in current:
            unresolved[tid] = base.get(tid, "?")
        else:
            pairs[tid] = target
    for tid, target in sorted(pairs.items()):
        print(
            "  %-6d %-32s -> %-6d %s"
            % (tid, base.get(tid, "?"), target, current[target])
        )
    for tid, name in sorted(unresolved.items()):
        print("  UNRESOLVED %-6d %s" % (tid, name))
    if not args.apply:
        print(
            "dry run: %d id(s) would be replaced, %d unresolved"
            % (len(pairs), len(unresolved))
        )
        return 0 if not unresolved else 1
    if unresolved:
        raise SystemExit("refusing to write with unresolved ids")
    changed = 0
    for o in range(0, len(ents), entry_rec):
        tid = struct.unpack_from("<I", ents, o)[0]
        if tid in pairs:
            struct.pack_into("<I", ents, o, pairs[tid])
            changed += 1
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(args.world), "repair-entries-" + stamp)
    os.makedirs(backup, exist_ok=True)
    shutil.copy2(
        os.path.join(db, "CompetitionEntry.bin"),
        os.path.join(backup, "CompetitionEntry.bin"),
    )
    open(os.path.join(db, "CompetitionEntry.bin"), "wb").write(
        pesdb.wesys_pack(bytes(ents), header)
    )
    print("replaced %d entry row(s); backup %s" % (changed, backup))
    return 0


if __name__ == "__main__":
    sys.exit(main())
