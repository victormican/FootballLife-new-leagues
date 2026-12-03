"""The flag of every selection row: its emblem is the crest of its team.

    python tools/selection_row_flags.py --world <world> [--apply]

A selection row is a one-team competition, and Select Team draws it with the emblem of that
competition (emb_<cid>*.png).  Written from the team's own crest -- the flag -- in the six
variants the game uses, so no row shows a generated badge or the logo of its group.  The group
logos (emb_99xx) are left alone.  Rows without a crest take the flag of their country.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import lbassets
import pesdb
import selection_emblems as e

GROUPS = (6, 7, 8, 9, 10)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    symbols = world / "common/render/symbol"
    lines = (world / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
    conf = next(l for l in lines if l.startswith("confgroups "))
    slots = dict(e.pairs(e.field(conf, "slots")))
    first = {}
    for row in pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    ):
        if row["team"] != 0xFFFFFFFF:
            first.setdefault(row["comp"], row["team"])
    raw = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    country = {}
    for o in range(0, len(raw), 1532):
        tid = int.from_bytes(raw[o + 8 : o + 12], "little")
        country[tid] = (int.from_bytes(raw[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF

    plan = []
    for l in lines:
        if not l.startswith("league "):
            continue
        if slots.get(int(e.field(l, "slot") or 123)) not in GROUPS:
            continue
        cid = int(e.field(l, "cid"))
        tid = first.get(cid)
        if tid is None:
            continue
        picture = e.crest_of(symbols, tid) or e.country_flag(
            symbols, country.get(tid, 0)
        )
        plan.append((cid, e.field(l, "name"), tid, picture))
    print(
        "rows:",
        len(plan),
        "| from crest:",
        sum(1 for p in plan if p[3] and "flag" not in str(p[3])),
        "| from country flag:",
        sum(1 for p in plan if p[3] and "flag" in str(p[3])),
        "| none:",
        sum(1 for p in plan if not p[3]),
    )
    if not args.apply:
        print("dry run: no file written")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("selection-row-flags-" + stamp)
    backup.mkdir()
    saved = 0
    for cid, name, tid, picture in plan:
        for suf, _ in e.mkemblems.VARIANTS:
            path = symbols / "emblemLc" / ("emb_%04d%s.png" % (cid, suf))
            if path.exists():
                shutil.copy2(path, backup / path.name)
                saved += 1
        if picture:
            lbassets.league_logo(str(world), cid, name, str(picture))
    print(
        "emblems written:", len(plan), "| originals saved:", saved, "| backup", backup
    )


if __name__ == "__main__":
    main()
