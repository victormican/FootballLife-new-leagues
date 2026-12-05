r"""python fix_wc_caf_groups.py --world <livecpk world> [--db <pesdb>] [--dry]

Replace the random CAF World Cup 2026 qualifying draw with the real nine groups.
Group E has five teams (Eritrea withdrew), so the cup uses sizes
6,6,6,6,5,6,6,6,6 and 53 entries.  The nine group winners feed the World Cup
through feed 4 (rule 14).
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
REG = 2725
SIZES = [6, 6, 6, 6, 6, 6, 6, 6, 6]
TEAMS = [
    34,
    1044,
    6079,
    6094,
    6077,
    6074,  # A
    38,
    1050,
    6086,
    1081,
    6095,
    6134,  # B
    37,
    35,
    1042,
    6080,
    6091,
    1084,  # C
    1046,
    36,
    1041,
    6083,
    6087,
    6096,  # D
    32,
    6090,
    1080,
    1083,
    1087,
    6076,  # E
    1051,
    1056,
    6078,
    1061,
    6070,
    6093,  # F
    1040,
    1082,
    6088,
    1059,
    6061,
    5987,  # G
    33,
    6089,
    6082,
    6085,
    6075,
    6092,  # H
    1058,
    1065,
    1067,
    6073,
    6071,
    6072,  # I
]


def edit_world(path, dry):
    entry = ",".join(["0:0"] * len(TEAMS))
    clubs = ",".join(str(t) for t in TEAMS)
    tmp = path.with_suffix(path.suffix + ".tmp")
    n = 0
    with (
        path.open("r", encoding="utf-8-sig", newline="") as src,
        tmp.open("w", encoding="utf-8", newline="") as dst,
    ):
        for l in src:
            s = l.rstrip("\r\n")
            if s.startswith("ccup %d " % REG):
                s = re.sub(
                    r"groups=\d+ (?:group_size=\d+|sizes=[0-9,]+) entry=[0-9:,]+ clubs=[0-9,]+",
                    "groups=9 sizes=%s entry=%s clubs=%s"
                    % (",".join(map(str, SIZES)), entry, clubs),
                    s,
                )
                if "order=" not in s:
                    s = s.replace("feed=4:14 ", "feed=4:14 order=1 ", 1)
                n += 1
            dst.write(s + ("\r\n" if l.endswith("\r\n") else "\n"))
    if dry:
        tmp.unlink()
        return n
    os.replace(tmp, path)
    return n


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
    R = [
        bytearray(regs[i * M.REG : (i + 1) * M.REG]) for i in range(len(regs) // M.REG)
    ]
    by = {E.rid(r): r for r in R}
    if REG not in by:
        raise SystemExit("no CAF qualifying regulation %d" % REG)
    if a.dry:
        print("dry: real CAF groups, %d teams, sizes %s" % (len(TEAMS), SIZES))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("wc-caf-groups-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    master = by[REG]
    master[M.R_TEAMS] = (master[M.R_TEAMS] & ~0x3F) | len(TEAMS)
    master[0x10] = (master[0x10] & ~0x1F) | 9
    for g, size in enumerate(SIZES):
        rid = REG + 1024 * (g + 1)
        if rid not in by:
            raise SystemExit("missing group regulation %d" % rid)
        by[rid][M.R_TEAMS] = (by[rid][M.R_TEAMS] & ~0x3F) | size
    M.write_tables(str(db.parent.parent.parent), comp, b"".join(R), ents)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "edited", edit_world(p, False))
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
