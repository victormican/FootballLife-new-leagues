"""The Spanish name of a selection team: the field the game shows on its card.

    python tools/selection_team_names.py --world <world> [--apply]

A Team.bin record has the name twice: `0x170` (the English one) and `0x09E` (the Spanish one, what
a Spanish game prints -- on the team card too).  The selections were cloned from an existing
national squad and only `0x170` was written: `0x09E` kept the name of the squad they came from, so
Kiribati, Székelyföld or Andalucía all showed «Afganistán».  Here `0x09E` takes the name of the
team's own competition, for every selection of the groups 6-10.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb
import selection_emblems as e

REC = 1532
NAME_ES, NAME_EN = 0x09E, 0x170
NAME_LEN = 70
GROUPS = (6, 7, 8, 9, 10)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    lines = (world / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
    conf = next(l for l in lines if l.startswith("confgroups "))
    slots = dict(e.pairs(e.field(conf, "slots")))
    first = {}
    for row in pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    ):
        if row["team"] != 0xFFFFFFFF:
            first.setdefault(row["comp"], row["team"])
    header = (db / "Team.bin").read_bytes()[:3]
    raw = bytearray(pesdb.wesys_unpack((db / "Team.bin").read_bytes()))
    pos = {}
    for o in range(0, len(raw), REC):
        pos[int.from_bytes(raw[o + 8 : o + 12], "little")] = o

    plan = []
    for l in lines:
        if not l.startswith("league "):
            continue
        if slots.get(int(e.field(l, "slot") or 123)) not in GROUPS:
            continue
        tid = first.get(int(e.field(l, "cid")))
        if tid is None or tid not in pos:
            continue
        name = l.rsplit("name=", 1)[1]
        o = pos[tid]
        now = (
            raw[o + NAME_ES : o + NAME_ES + NAME_LEN]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
        )
        if now != name:
            plan.append((tid, o, name, now))
    print("teams to rename:", len(plan))
    for tid, o, name, now in plan[:8]:
        print("   %d  %-28s <- %s" % (tid, name, now))
    if not args.apply:
        print("dry run: no file written")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("team-names-es-" + stamp)
    backup.mkdir()
    shutil.copy2(db / "Team.bin", backup / "Team.bin")
    for tid, o, name, now in plan:
        raw[o + NAME_ES : o + NAME_ES + NAME_LEN] = name.encode("utf-8")[
            : NAME_LEN - 1
        ].ljust(NAME_LEN, b"\0")
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(bytes(raw), header))
    print("written; backup", backup)


if __name__ == "__main__":
    main()
