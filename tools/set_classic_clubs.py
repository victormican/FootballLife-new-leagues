"""Put the requested list in the Classic Clubs rows.

    python tools/set_classic_clubs.py --world <world> --list <file> [--apply]

The file lists the clubs (`Real Madrid 1956 Classics`, ...).  The 100 teams the rows hold
today are reused in order: the first N take the new names, the rest leave the rows.  The
rows keep three competitions of at most 48; when the list needs more rows than one
competition has, rows are moved between them (their competition id changes).  Squads and
crests are left as they are for now.
"""

import argparse
import os
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb

REC, T_ID, T_NAME, T_ABBR = 1532, 0x08, 0x170, 0x372
NAME_LEN, ABBR_LEN = 70, 3
COMPS = (2900, 2901, 2902)
WORLD_RIDS = {2900: 63000, 2901: 63001, 2902: 63002}
PER_ROW = 48


def abbr_of(name):
    plain = "".join(
        c
        for c in unicodedata.normalize("NFKD", name.upper())
        if c.isascii() and c.isalpha()
    )
    return (plain + "XXX")[:ABBR_LEN].encode("ascii")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--list", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    names = [
        l.strip()
        for l in Path(args.list).read_text(encoding="utf-8-sig").splitlines()
        if re.search(r"\b(19|20)\d{2}\b", l)
    ]
    ents_raw = pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    rows = {c: [] for c in COMPS}
    for o in range(0, len(ents_raw), 12):
        cs = int.from_bytes(ents_raw[o + 8 : o + 12], "little")
        cid = (cs & 0xFF) | (cs >> 24) << 8
        if cid in rows:
            rows[cid].append(o)
    ids = [
        int.from_bytes(ents_raw[o : o + 4], "little") for c in COMPS for o in rows[c]
    ]
    print("clubs in the list:", len(names), "| teams in the rows:", len(ids))
    if len(names) > len(ids):
        raise SystemExit("more names than teams")
    split = [
        min(len(names), 19),
        min(max(len(names) - 19, 0), 19),
        max(len(names) - 38, 0),
    ]
    plan = {}
    for c, n in zip(COMPS, split):
        plan[c] = list(rows[c][:n])
    spare = [
        o
        for c in COMPS
        for o in rows[c]
        if o not in {x for v in plan.values() for x in v}
    ]
    for c, n in zip(COMPS, split):
        while len(plan[c]) < n:
            plan[c].append(spare.pop(0))
    print("rows:", dict(zip(COMPS, split)))
    if not args.apply:
        print("dry run: no file written")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("classics-list-" + stamp)
    backup.mkdir()
    for f in ("Team.bin", "CompetitionEntry.bin", "CompetitionRegulation.bin"):
        shutil.copy2(db / f, backup / f)
    shutil.copy2(world / "fl26world.txt", backup / "fl26world.txt")
    raw = bytearray(pesdb.wesys_unpack((db / "Team.bin").read_bytes()))
    pos = {}
    for o in range(0, len(raw), REC):
        pos[int.from_bytes(raw[o + T_ID : o + T_ID + 4], "little")] = o
    for i, nm in enumerate(names):
        o = pos[ids[i]]
        raw[o + T_NAME : o + T_NAME + NAME_LEN] = nm.encode("utf-8")[
            : NAME_LEN - 1
        ].ljust(NAME_LEN, b"\0")
        raw[o + T_ABBR : o + T_ABBR + ABBR_LEN] = abbr_of(nm)
    header = (db / "Team.bin").read_bytes()[:3]
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(bytes(raw), header))
    ents = bytearray(ents_raw)
    used = {x for v in plan.values() for x in v}
    for c in COMPS:
        for o in rows[c]:
            if o in used:
                continue
            rowid = int.from_bytes(ents[o + 4 : o + 8], "little")
            ents[o : o + 12] = pesdb.entry_pack(0xFFFFFFFF, rowid, c, 0)
    k = 0
    for c in COMPS:
        for j, o in enumerate(plan[c]):
            rowid = int.from_bytes(ents[o + 4 : o + 8], "little")
            ents[o : o + 12] = pesdb.entry_pack(ids[k], rowid, c, j + 1)
            k += 1
    header = (db / "CompetitionEntry.bin").read_bytes()[:3]
    (db / "CompetitionEntry.bin").write_bytes(pesdb.wesys_pack(bytes(ents), header))
    regs = bytearray(
        pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    )
    for c, n in zip(COMPS, split):
        for o in range(0, len(regs), 2352):
            if (regs[o + 8] | (regs[o + 0x910] << 8)) == c:
                regs[o + 0x0B] = (regs[o + 0x0B] & 0xC0) | (n & 0x3F)
                break
    header = (db / "CompetitionRegulation.bin").read_bytes()[:3]
    (db / "CompetitionRegulation.bin").write_bytes(
        pesdb.wesys_pack(bytes(regs), header)
    )
    text = (world / "fl26world.txt").read_text(encoding="utf-8-sig")
    for c, n in zip(COMPS, split):
        text = re.sub(
            r"(league %d cid=%d [^\n]*?clubs=)\d+" % (WORLD_RIDS[c], c),
            r"\g<1>%d" % n,
            text,
        )
    (world / "fl26world.txt").write_text(text, encoding="utf-8")
    print("written; backup", backup)


if __name__ == "__main__":
    main()
