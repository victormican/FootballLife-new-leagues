"""Renumber a competition id across the three pesdb tables.

A competition id (cid) lives in Competition.bin (+5 low, +7 high), and in the
CompetitionEntry.bin and CompetitionRegulation.bin rows that belong to it (+8 low,
+0x0B / +0x910 high).  The catalog that fl26cup exposes (fl26cups.txt) carries it too.
This tool rewrites the three tables for one cid, with a full backup first.

    python tools/renumber_cup_cid.py --db <world>/common/etc/pesdb --from 3035 --to 250
    python tools/renumber_cup_cid.py ... --apply
"""

import argparse
import datetime
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mkleague as M
import pesdb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True, type=Path)
    ap.add_argument("--from", dest="src", required=True, type=int)
    ap.add_argument("--to", dest="dst", required=True, type=int)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    # The active world carries the cidwide caps (ids past 255): write the high byte too.
    M.CID_WIDE = True
    comp = M.load(str(args.db), "Competition.bin")
    regs = M.load(str(args.db), "CompetitionRegulation.bin")
    ents = M.load(str(args.db), "CompetitionEntry.bin")

    comp_hits = [
        o for o in range(0, len(comp), M.COMP) if M.comp_cid(comp, o) == args.src
    ]
    reg_hits = [o for o in range(0, len(regs), M.REG) if M.reg_cid(regs, o) == args.src]
    ent_hits = [o for o in range(0, len(ents), M.ENT) if M.ent_cid(ents, o) == args.src]

    print(
        "cid %d: %d competition row(s), %d regulation row(s), %d entry row(s)"
        % (args.src, len(comp_hits), len(reg_hits), len(ent_hits))
    )
    if not comp_hits or not reg_hits:
        print("REFUSE: the source cid has no competition or regulation rows")
        return 2
    if args.src == args.dst:
        print("REFUSE: source and destination are the same")
        return 2

    taken_comp = any(
        M.comp_cid(comp, o) == args.dst for o in range(0, len(comp), M.COMP)
    )
    taken_reg = any(M.reg_cid(regs, o) == args.dst for o in range(0, len(regs), M.REG))
    taken_ent = any(M.ent_cid(ents, o) == args.dst for o in range(0, len(ents), M.ENT))
    if taken_comp or taken_reg or taken_ent:
        print(
            "REFUSE: cid %d already present (comp=%s reg=%s ent=%s)"
            % (args.dst, taken_comp, taken_reg, taken_ent)
        )
        return 2

    if not args.apply:
        print("dry run: pass --apply to write (backup in D:\\FL27-backups)")
        return 0

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / (
        "cup-cid-%d-to-%d-%s" % (args.src, args.dst, stamp)
    )
    backup.mkdir(parents=True, exist_ok=True)
    for name in (
        "Competition.bin",
        "CompetitionRegulation.bin",
        "CompetitionEntry.bin",
    ):
        shutil.copy2(args.db / name, backup / name)

    for o in comp_hits:
        row = bytearray(comp[o : o + M.COMP])
        M.set_comp_cid(row, args.dst)
        comp[o : o + M.COMP] = row
    for o in reg_hits:
        row = bytearray(regs[o : o + M.REG])
        M.set_reg_cid(row, args.dst)
        regs[o : o + M.REG] = row
    for o in ent_hits:
        row = bytearray(ents[o : o + M.ENT])
        M.set_ent_cid(row, args.dst)
        ents[o : o + M.ENT] = row

    (args.db / "Competition.bin").write_bytes(pesdb.wesys_pack(bytes(comp)))
    (args.db / "CompetitionRegulation.bin").write_bytes(pesdb.wesys_pack(bytes(regs)))
    (args.db / "CompetitionEntry.bin").write_bytes(pesdb.wesys_pack(bytes(ents)))
    print("rewrote cid %d -> %d; backup %s" % (args.src, args.dst, backup))
    return 0


if __name__ == "__main__":
    sys.exit(main())
