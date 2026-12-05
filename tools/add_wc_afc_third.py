r"""python add_wc_afc_third.py --world <livecpk world> [--db <pesdb>] [--dry]

AFC World Cup 2026 third round: 18 teams in three groups of six, ten
matchdays, feed 5 (rule 15) with the top two of each group (six direct).
The World Cup final keeps Qatar and Saudi Arabia (the fourth-round winners)
and takes the six third-round feed clubs.
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 3020
REG = 2726
TEAMS = [
    55,
    1026,
    1184,
    1032,
    1012,
    5751,  # A
    53,
    1010,
    1011,
    1022,
    5757,
    1013,  # B
    52,
    57,
    56,
    54,
    5750,
    1002,  # C
]
FIXED = [1026, 56, 1108, 1124, 1113, 1141, 40, 39, 1099]
FROM = ["57349:254:%d:l" % i for i in range(6)]
FROM += ["57348:254:%d:l" % i for i in range(9)]
FROM += ["57347:254:%d:l" % i for i in range(12)]
FROM += ["%d:53:0:w" % r for r in (2004, 2005, 2006, 2007)]
FROM += ["38:252:%d:l" % i for i in range(6)]
FROM += ["58181:53:0:w", "58182:53:0:w"]


def edit_world(path, dry):
    entry = ",".join(["0:0"] * 18)
    clubs = ",".join(str(t) for t in TEAMS)
    line = (
        "ccup %d ko=0 groups=3 group_size=6 entry=%s clubs=%s national=1 feed=5:15 order=1 "
        "fill=20 gdays=20,24,28,32,60,64,100,104,108,112 from=2026 until=2026 "
        "name=AFC World Cup 2026 Third Round" % (REG, entry, clubs)
    )
    tmp = path.with_suffix(path.suffix + ".tmp")
    n = 0
    with (
        path.open("r", encoding="utf-8-sig", newline="") as src,
        tmp.open("w", encoding="utf-8", newline="") as dst,
    ):
        for l in src:
            s = l.rstrip("\r\n")
            if s.startswith("ccup 34 "):
                s = re.sub(
                    r"clubs=[0-9,]+", "clubs=" + ",".join(map(str, FIXED)), s, count=1
                )
                s = re.sub(
                    r" from=[0-9]+:[0-9:wl,]+", " from=" + ",".join(FROM), s, count=1
                )
                n += 1
            dst.write(s + ("\r\n" if l.endswith("\r\n") else "\n"))
            if s.startswith("ccup 2064 "):
                dst.write(line + ("\r\n" if l.endswith("\r\n") else "\n"))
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
    C = [
        bytearray(comp[i * M.COMP : (i + 1) * M.COMP])
        for i in range(len(comp) // M.COMP)
    ]
    R = [
        bytearray(regs[i * M.REG : (i + 1) * M.REG]) for i in range(len(regs) // M.REG)
    ]
    by = {E.rid(r): r for r in R}
    if 41 not in by or 1065 not in by:
        raise SystemExit("the native Euro group rows are missing")
    if a.dry:
        print("dry: AFC third round, %d teams" % len(TEAMS))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("wc-afc-third-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    src_c = next(c for c in C if M.comp_cid(c) == 33)
    c = bytearray(src_c)
    M.set_comp_cid(c, CID)
    M.put(c, M.CODE_OFF, "FL_WCAFC3", M.COMP - M.CODE_OFF)
    C.append(c)
    master = bytearray(by[41])
    master[M.R_ID : M.R_ID + 2] = REG.to_bytes(2, "little")
    M.set_reg_cid(master, CID)
    master[M.R_TEAMS] = (master[M.R_TEAMS] & ~0x3F) | 18
    master[0x10] = (master[0x10] & ~0x1F) | 3
    M.put_names(master, 0, "AFC World Cup 2026 Third Round")
    R.append(master)
    for g in range(3):
        r = bytearray(by[1065])
        rid = REG + 1024 * (g + 1)
        r[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 6
        r[0x10] = (r[0x10] & ~0x1F) | 3
        r[0x0A] = g
        r[0x06:0x08] = REG.to_bytes(2, "little")
        M.put_names(r, 0, "AFC World Cup 2026 Third Round")
        R.append(r)
    M.write_tables(str(db.parent.parent.parent), b"".join(C), b"".join(R), ents)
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
