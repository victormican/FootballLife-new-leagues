"""Move the one-team selection leagues off the game's own slots, in place.

The world file gives every league a Select Team slot.  The 893 one-team leagues for the youth
and regional selections were given slots 23..361, which are the game's own, so the native
lists (Premier League, Jupiler, ...) disappeared.  This keeps every one of those leagues and
moves it to a free slot from 362 up, in the world file and in CompetitionEntry.bin, with a
backup of each.

    python native_slots_fix.py --root <livecpk root> [--dry-run]
"""

import argparse
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb

JUNK = re.compile(r"^league \d+ cid=\d+ region=222 .*tier=0 .*clubs=1 legs=1 ")
SLOT = re.compile(r"\bslot=(\d+)")
FLOOR = 362


def fix_lines(lines):
    taken = set()
    for l in lines:
        if l.startswith("league ") and not JUNK.search(l):
            m = SLOT.search(l)
            if m:
                taken.add(int(m.group(1)))
    nxt = FLOOR
    moved = 0
    out = []
    for l in lines:
        if JUNK.search(l):
            m = SLOT.search(l)
            s = int(m.group(1)) if m else None
            if s is not None and s < FLOOR:
                while nxt in taken:
                    nxt += 1
                out.append(l[: m.start(1)] + str(nxt) + l[m.end(1) :])
                taken.add(nxt)
                nxt += 1
                moved += 1
                continue
        out.append(l)
    return out, moved


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    world_file = os.path.join(root, "fl26world.txt")
    modules_file = os.path.join(
        os.path.dirname(os.path.dirname(root)), "modules", "fl26world.txt"
    )
    lines = open(world_file, encoding="utf-8", errors="replace").read().splitlines()
    out, moved = fix_lines(lines)
    print(
        "world file: %d one-team leagues moved off the game's slots" % moved, flush=True
    )
    if args.dry_run:
        return
    shutil.copy2(world_file, world_file + ".before-slots")
    with open(world_file, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    if os.path.isfile(modules_file):
        mlines = (
            open(modules_file, encoding="utf-8", errors="replace").read().splitlines()
        )
        mout, mmoved = fix_lines(mlines)
        shutil.copy2(modules_file, modules_file + ".before-slots")
        with open(modules_file, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(mout) + "\n")
        print("modules/fl26world.txt: %d moved" % mmoved, flush=True)
    db = os.path.join(root, "common", "etc", "pesdb")
    path = os.path.join(db, "CompetitionEntry.bin")
    data = open(path, "rb").read()
    hdr = data[:3]
    raw = bytearray(pesdb.wesys_unpack(data))
    by_cid = {}
    for i in range(len(out)):
        pass
    # the slot each one-team competition now has, by cid, from the file we just wrote
    want = {}
    for l in out:
        if JUNK.search(l):
            cid = int(re.search(r"\bcid=(\d+)", l).group(1))
            want[cid] = int(SLOT.search(l).group(1))
    n = 0
    for o in range(0, len(raw), 12):
        cid = raw[o + 8] | (raw[o + 11] << 8)
        if cid in want:
            slot = want[cid]
            raw[o + 9] = slot & 0xFF
            raw[o + 10] = (slot >> 8) & 0xFF
            n += 1
    shutil.copy2(path, path + ".before-slots")
    open(path, "wb").write(pesdb.wesys_pack(bytes(raw), hdr))
    print("CompetitionEntry.bin: %d rows given the new slot" % n, flush=True)


if __name__ == "__main__":
    main()
