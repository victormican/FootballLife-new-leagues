"""Make the new grouping rows inert (tier 0) so the calendar does not schedule them.

    python make_group_rows_inert.py --world <world> [--apply]

The 1-team selection rows and the Classics grouping rows are menus, not leagues.
A tier of 1/2/3 makes fl26swiss build a calendar for them and the game can sit on
the loading screen.  This sets the world line and the regulation tier to 0 for the
rows added at slots 1823 and above (and for cids 2700+).
"""

import argparse
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M
import pesdb

M.CID_WIDE = True
R = M.REG


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = args.world
    db = os.path.join(world, "common", "etc", "pesdb")
    wf = os.path.join(world, "fl26world.txt")
    text = open(wf, encoding="utf-8-sig", newline="").read().replace("\r\n", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    data = open(os.path.join(db, "CompetitionRegulation.bin"), "rb").read()
    header = data[:3]
    regs = bytearray(pesdb.wesys_unpack(data))
    changed = []
    for i, line in enumerate(lines):
        if not line.startswith("league "):
            continue
        m = re.search(r"\bcid=(\d+)\b", line)
        s = re.search(r"\bslot=(\d+)\b", line)
        if not m or not s:
            continue
        cid, slot = int(m.group(1)), int(s.group(1))
        if slot < 1823 and cid < 2700:
            continue
        lines[i] = re.sub(r"\btier=\d+\b", "tier=0", line)
        for o in range(0, len(regs), R):
            if M.reg_cid(regs, o) == cid:
                v = int.from_bytes(regs[o + M.R_TIER : o + M.R_TIER + 4], "little")
                v = (v & ~(M.TIER_MASK << M.TIER_SHIFT)) | (0 << M.TIER_SHIFT)
                regs[o + M.R_TIER : o + M.R_TIER + 4] = v.to_bytes(4, "little")
                break
        changed.append((cid, slot, re.search(r"\bname=(.*)$", lines[i]).group(1)))
    print("rows set to tier 0:", len(changed))
    for row in changed[:10]:
        print("  ", row)
    if args.apply:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        backup = os.path.join(os.path.dirname(world), "inert-" + stamp)
        os.makedirs(backup, exist_ok=True)
        shutil.copy2(
            os.path.join(db, "CompetitionRegulation.bin"),
            os.path.join(backup, "CompetitionRegulation.bin"),
        )
        shutil.copy2(wf, os.path.join(backup, "fl26world.txt"))
        open(os.path.join(db, "CompetitionRegulation.bin"), "wb").write(
            pesdb.wesys_pack(bytes(regs), header)
        )
        open(wf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
        shutil.copy2(
            wf,
            os.path.join(
                os.path.dirname(os.path.dirname(world)), "modules", "fl26world.txt"
            ),
        )
        print("written; backup", backup)


if __name__ == "__main__":
    main()
