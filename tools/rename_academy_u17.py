"""Give the Academy's U17/U19 club leagues a name of their own.

    python tools/rename_academy_u17.py --world <world> [--apply]

Seventeen Academy leagues are called like the Sub-17 selection of the same country
(`Inglaterra Sub-17` is both a 20-club league and a one-team selection).  The league
gets ` (clubes)`; the selection keeps its name.  Only the names change: the world
line and the regulation's first two name slots.
"""

import argparse
import os
import re
import shutil
import sys
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb

SUFFIX = " (clubes)"
REC = 2352
NAME_OFF = 0x14
NAME_SLOT = 0x73
NAME_SLOTS = 20


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    wf = world / "fl26world.txt"
    lines = wf.read_text(encoding="utf-8-sig").splitlines()
    ents = pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    )
    per = {}
    for r in ents:
        if r["team"] not in (0, 0xFFFFFFFF):
            per[r["comp"]] = per.get(r["comp"], 0) + 1
    by_name = {}
    for line in lines:
        if line.startswith("league "):
            nm = re.search(r"name=(.*)$", line).group(1).strip()
            cid = int(re.search(r"\bcid=(\d+)", line).group(1))
            by_name.setdefault(nm, []).append(per.get(cid, 0))
    targets = []
    for i, line in enumerate(lines):
        if not line.startswith("league "):
            continue
        nm = re.search(r"name=(.*)$", line).group(1).strip()
        cid = int(re.search(r"\bcid=(\d+)", line).group(1))
        others = by_name.get(nm, [])
        if re.search(r"Sub-1[79]$", nm) and per.get(cid, 0) > 1 and 1 in others:
            targets.append((i, cid, nm))
    print("leagues to rename:", len(targets))
    for _i, cid, nm in targets:
        print("   %-24s -> %s" % (nm, nm + SUFFIX))
    if not args.apply:
        print("dry run: no file written")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("academy-names-" + stamp)
    backup.mkdir()
    shutil.copy2(wf, backup / "fl26world.txt")
    shutil.copy2(db / "CompetitionRegulation.bin", backup / "CompetitionRegulation.bin")
    for i, cid, nm in targets:
        lines[i] = lines[i][: lines[i].rindex("name=") + 5] + nm + SUFFIX
    ending = "\r\n" if "\r\n" in wf.read_bytes().decode("utf-8-sig") else "\n"
    wf.write_text(ending.join(lines) + ending, encoding="utf-8")
    raw = bytearray(pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes()))
    changed = 0
    for o in range(0, len(raw), REC):
        comp = raw[o + 8] | (raw[o + 0x910] << 8)
        hit = next((nm for _i, c, nm in targets if c == comp), None)
        if not hit:
            continue
        for slot in range(NAME_SLOTS):
            off = NAME_OFF + slot * NAME_SLOT
            cur = (
                bytes(raw[off : off + NAME_SLOT])
                .split(b"\0")[0]
                .decode("utf-8", "replace")
            )
            if cur.strip() != hit:
                continue
            new = (
                (hit + SUFFIX).encode("utf-8")[: NAME_SLOT - 1].ljust(NAME_SLOT, b"\0")
            )
            raw[off : off + NAME_SLOT] = new
            changed += 1
    header = (db / "CompetitionRegulation.bin").read_bytes()[:3]
    (db / "CompetitionRegulation.bin").write_bytes(pesdb.wesys_pack(bytes(raw), header))
    print("world lines and %d name slots changed; backup %s" % (changed, backup))


if __name__ == "__main__":
    main()
