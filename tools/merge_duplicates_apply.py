"""Apply the duplicate merge to a staging copy, never to the installed world.

    python tools/merge_duplicates_apply.py --world <world> --map out/merge-map.json --staging <dir>

For every pair of the map (native cid < 256 -> world cid), the native clubs are replaced by
their world namesake in every `CompetitionEntry` row, their players are left without a club
(the assignment's team becomes 0xFFFFFFFF) and the world lines that name them (`nopool`, `fans`,
`fansx`) follow the world id.  The native clubs stay in Team.bin, orphaned.
"""

import argparse
import json
import os
import re
import shutil
import sys
import time
import collections
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb

FREE = 0xFFFFFFFF


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--map", default="out/merge-map.json")
    ap.add_argument("--staging", default="")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    data = json.loads(Path(args.map).read_text(encoding="utf8"))
    pairs = [p for p in data["pairs"] if p["map"]]
    mapping = {}
    for p in pairs:
        for n, w in p["map"].items():
            n, w = int(n), int(w)
            if n != w:
                mapping[n] = w
    print("pairs:", len(pairs), "| clubs to repoint:", len(mapping))
    stamp = time.strftime("%Y%m%d-%H%M%S")
    staging = (
        Path(args.staging)
        if args.staging
        else world.parent / ("merge-staging-" + stamp)
    )
    if staging.exists():
        shutil.rmtree(staging)
    (staging / "common/etc/pesdb").mkdir(parents=True)
    for f in (
        "Competition.bin",
        "CompetitionRegulation.bin",
        "CompetitionEntry.bin",
        "Team.bin",
        "PlayerAssignment.bin",
    ):
        shutil.copy2(db / f, staging / "common/etc/pesdb" / f)
    shutil.copy2(world / "fl26world.txt", staging / "fl26world.txt")
    sdb = staging / "common/etc/pesdb"
    ents = bytearray(pesdb.wesys_unpack((sdb / "CompetitionEntry.bin").read_bytes()))
    moved = 0
    for o in range(0, len(ents), 12):
        team = int.from_bytes(ents[o : o + 4], "little")
        if team in mapping:
            ents[o : o + 4] = mapping[team].to_bytes(4, "little")
            moved += 1
    (sdb / "CompetitionEntry.bin").write_bytes(
        pesdb.wesys_pack(bytes(ents), (sdb / "CompetitionEntry.bin").read_bytes()[:3])
    )
    assigns = bytearray(pesdb.wesys_unpack((sdb / "PlayerAssignment.bin").read_bytes()))
    freed = 0
    for o in range(0, len(assigns), 16):
        team = int.from_bytes(assigns[o + 8 : o + 12], "little")
        if team in mapping:
            assigns[o + 8 : o + 12] = FREE.to_bytes(4, "little")
            freed += 1
    (sdb / "PlayerAssignment.bin").write_bytes(
        pesdb.wesys_pack(
            bytes(assigns), (sdb / "PlayerAssignment.bin").read_bytes()[:3]
        )
    )
    text = (staging / "fl26world.txt").read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    touched = 0
    for i, l in enumerate(lines):
        if not (
            l.startswith("nopool ") or l.startswith("fans ") or l.startswith("fansx ")
        ):
            continue
        parts = l.split()
        new = [parts[0]]
        changed = False
        for tok in parts[1:]:
            if tok.isdigit() and int(tok) in mapping:
                new.append(str(mapping[int(tok)]))
                changed = True
            else:
                new.append(tok)
        if changed:
            lines[i] = " ".join(new)
            touched += 1
    ending = "\r\n" if "\r\n" in text else "\n"
    (staging / "fl26world.txt").write_text(
        ending.join(lines) + ending, encoding="utf-8"
    )
    print(
        "entry rows repointed:",
        moved,
        "| assignments freed:",
        freed,
        "| world lines touched:",
        touched,
    )
    print("staging:", staging)


if __name__ == "__main__":
    main()
