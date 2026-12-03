"""A Country.bin row for every selection, so the game can name it.

    python tools/selection_country_rows.py --world <world> [--apply]

A team's country field is the **flag id** of its country: bits 10-18 of the first dword of that
country's row in Country.bin (the same value the engine builds `flag_<id>.png` from).  The game
names a national team with that row, and a team whose id has no row gets whatever the engine
reads next -- a team's card then shows another country's name.  75 selections (No-FIFA, CONIFA
and Regional) had an id with no row.

Here each of them gets a row of its own: a copy of a shipped row with its flag id and the
selection's name in the name columns.  Nothing else changes; the table grows by the rows added
(the engine takes 400).
"""

import argparse
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb
import selection_emblems as e

REC = 1420
NAME_COLS = (148, 218, 288, 358, 428, 498, 568, 638)
ABBR_COL = 708
NAME_LEN = 70
TEMPLATE = 0


def flag_id(rec):
    return (int.from_bytes(rec[0:4], "little") >> 10) & 0x1FF


def set_flag_id(rec, value):
    d = int.from_bytes(rec[0:4], "little")
    d = (d & ~(0x1FF << 10)) | (value << 10)
    rec[0:4] = d.to_bytes(4, "little")


def put(rec, off, text):
    data = text.encode("utf-8")[: NAME_LEN - 1]
    rec[off : off + NAME_LEN] = data.ljust(NAME_LEN, b"\0")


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
    teams = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    cty = {}
    for o in range(0, len(teams), 1532):
        tid = int.from_bytes(teams[o + 8 : o + 12], "little")
        cty[tid] = (int.from_bytes(teams[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF

    header = (db / "Country.bin").read_bytes()[:3]
    raw = bytearray(pesdb.wesys_unpack((db / "Country.bin").read_bytes()))
    rows = [raw[i : i + REC] for i in range(0, len(raw), REC)]
    have = {flag_id(r) for r in rows if any(r)}

    plan = {}
    for l in lines:
        if not l.startswith("league "):
            continue
        if slots.get(int(e.field(l, "slot") or 123)) not in (6, 7, 8, 9, 10):
            continue
        tid = first.get(int(e.field(l, "cid")))
        if tid is None:
            continue
        fid = cty[tid]
        if fid in have or fid in plan:
            continue
        plan[fid] = re.sub(r" Sub-\d+$", "", l.rsplit("name=", 1)[1])
    print("rows to add:", len(plan), "| table:", len(rows), "->", len(rows) + len(plan))
    for fid, name in sorted(plan.items())[:8]:
        print("   flag id %3d  %s" % (fid, name))
    if not args.apply:
        print("dry run: no file written")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("country-rows-" + stamp)
    backup.mkdir()
    shutil.copy2(db / "Country.bin", backup / "Country.bin")
    template = bytearray(rows[TEMPLATE])
    for fid, name in sorted(plan.items()):
        rec = bytearray(template)
        set_flag_id(rec, fid)
        upper = name.upper()
        for off in NAME_COLS:
            put(rec, off, upper if off != 288 else name)
        plain = "".join(
            c
            for c in unicodedata.normalize("NFKD", upper)
            if c.isascii() and c.isalpha()
        )
        put(rec, ABBR_COL, (plain + "XXX")[:3])
        rows.append(rec)
    out = b"".join(bytes(r) for r in rows)
    (db / "Country.bin").write_bytes(pesdb.wesys_pack(out, header))
    print("written; backup", backup)


if __name__ == "__main__":
    main()
