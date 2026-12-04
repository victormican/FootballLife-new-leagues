r"""python add_concacaf_placement.py --world <livecpk world> [--db <pesdb>] [--dry]

Add the five 2-club placement cups the CONCACAF Champions Cup allocation needs:
  - Leagues Cup third place   (semifinal losers of 2071)
  - Caribbean Cup third place (semifinal losers of 2073)
  - Central American semifinal losers (the two losing semifinalists of 2075)
  - Central American play-in A/B (quarterfinal losers of 2075)

Each is a 2-club single-match knockout cloned from the Sub-15 placement cups
(regulation 58047): the world line carries from=<source>:<round kind>:<slot>:l.
The winners are cup winners for the Champions Cup preliminary round.
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
SRC_CID = 3212
SRC_REG = 58047
CUPS = [
    # name, cid, reg, from, fill, day
    ("Leagues Cup Third Place", 3002, 1854, "2071:52:0:l,2071:52:1:l", 130, 138),
    ("Caribbean Cup Third Place", 3003, 1919, "2073:52:0:l,2073:52:1:l", 130, 138),
    ("Central American SF Losers", 3004, 1920, "2075:52:0:l,2075:52:1:l", 130, 138),
    ("Central American Play-in A", 3005, 1921, "2075:51:0:l,2075:51:1:l", 110, 117),
    ("Central American Play-in B", 3006, 1922, "2075:51:2:l,2075:51:3:l", 110, 117),
]


def add_world_lines(path, dry):
    tmp = path.with_suffix(path.suffix + ".tmp")
    added = 0
    with (
        path.open("r", encoding="utf-8-sig", newline="") as src,
        tmp.open("w", encoding="utf-8", newline="") as dst,
    ):
        for line in src:
            dst.write(line)
            if line.startswith("ccup 2064 "):
                for name, cid, reg, frm, fill, day in CUPS:
                    dst.write(
                        "ccup %d ko=%d groups=0 entry=0:0,0:0 from=%s fill=%d days=%d name=%s\n"
                        % (reg, reg, frm, fill, day, name)
                    )
                    added += 1
    if dry:
        tmp.unlink()
        return added
    os.replace(tmp, path)
    return added


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--db")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    world = Path(a.world)
    db = Path(a.db) if a.db else world / "common" / "etc" / "pesdb"
    comp = M.load(str(db), "Competition.bin")
    regs = M.load(str(db), "CompetitionRegulation.bin")
    ents = M.load(str(db), "CompetitionEntry.bin")
    C = [
        bytearray(comp[i * M.COMP : (i + 1) * M.COMP])
        for i in range(len(comp) // M.COMP)
    ]
    R = [
        bytearray(regs[i * M.REG : (i + 1) * M.REG]) for i in range(len(regs) // M.REG)
    ]
    src_c = next(c for c in C if M.comp_cid(c) == SRC_CID)
    src_r = next(r for r in R if E.rid(r) == SRC_REG)
    if a.dry:
        print("dry: add %d placement cups" % len(CUPS))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("concacaf-placement-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    for name, cid, reg, frm, fill, day in CUPS:
        c = bytearray(src_c)
        M.set_comp_cid(c, cid)
        M.put(c, M.CODE_OFF, ("FL_CACCTP%d" % cid)[:23], M.COMP - M.CODE_OFF)
        c[M.FLAG_OFF] = (c[M.FLAG_OFF] & ~7) | 6
        C.append(c)
        r = bytearray(src_r)
        r[M.R_ID : M.R_ID + 2] = reg.to_bytes(2, "little")
        M.set_reg_cid(r, cid)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 2
        M.put_names(r, 0, name)
        R.append(r)
    M.write_tables(str(db.parent.parent.parent), b"".join(C), b"".join(R), ents)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "placement lines added", add_world_lines(p, False))
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
