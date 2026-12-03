"""Delete the teams that no competition, player or world line references.

    python tools/merge_cleanup_orphans.py --world <world> [--apply] [--staging <dir>]

Reads Team.bin, finds the teams no `CompetitionEntry` row, no `PlayerAssignment` row and no
`nopool`/`fans` line names, and rewrites Team.bin without them.  Entries are checked first:
every team they name must survive.
"""

import argparse
import os
import sys
import shutil
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb

REC, T_ID = 1532, 0x08


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--staging", default="")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    ents = pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    )
    teams = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    assign = pesdb.wesys_unpack((db / "PlayerAssignment.bin").read_bytes())
    lines = (world / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
    tids = {
        int.from_bytes(teams[o + T_ID : o + T_ID + 4], "little")
        for o in range(0, len(teams), REC)
    }
    used = {r["team"] for r in ents if r["team"] not in (0, 0xFFFFFFFF)}
    assigned = {
        int.from_bytes(assign[o + 8 : o + 12], "little")
        for o in range(0, len(assign), 16)
    } - {0xFFFFFFFF}
    refs = set()
    for l in lines:
        if l.startswith(("nopool ", "fans ", "fansx ")):
            for tok in l.split()[1:]:
                if tok.isdigit():
                    refs.add(int(tok))
    orphans = tids - used - assigned - refs
    print(
        "teams",
        len(tids),
        "| entries",
        len(used),
        "| assigned",
        len(assigned),
        "| world refs",
        len(refs & tids),
        "| deletable",
        len(orphans),
    )
    if not args.apply:
        print("dry run: no file written")
        return
    keep = [
        o
        for o in range(0, len(teams), REC)
        if int.from_bytes(teams[o + T_ID : o + T_ID + 4], "little") not in orphans
    ]
    print("rows kept", len(keep), "of", len(teams) // REC)
    raw = b"".join(teams[o : o + REC] for o in keep)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    staging = (
        Path(args.staging)
        if args.staging
        else world.parent / ("cleanup-staging-" + stamp)
    )
    (staging / "common/etc/pesdb").mkdir(parents=True, exist_ok=True)
    shutil.copy2(db / "Team.bin", staging / "common/etc/pesdb/Team.bin")
    (staging / "common/etc/pesdb/Team.bin").write_bytes(
        pesdb.wesys_pack(raw, (db / "Team.bin").read_bytes()[:3])
    )
    print("staged Team.bin with", len(keep), "teams in", staging)


if __name__ == "__main__":
    main()
