r"""python add_wc_caf_qualifying.py --world <livecpk world> [--db <pesdb>] [--dry]

CAF qualifying for the 2026 World Cup: 54 teams in nine groups of six, ten
matchdays, feed 4 (rule 14) with the nine group winners.  The World Cup final
drops its nine fixed CAF clubs and takes the nine feed winners instead.
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 3019
REG = 2725
GROUPS = 9
TEAMS = [
    32,
    33,
    34,
    35,
    36,
    37,
    38,
    1040,
    1041,
    1042,
    1044,
    1046,
    1050,
    1051,
    1056,
    1058,
    1059,
    1061,
    1065,
    1067,
    1080,
    1081,
    1082,
    1083,
    1084,
    1087,
    6070,
    6071,
    6072,
    6073,
    6074,
    6075,
    6076,
    6077,
    6078,
    6079,
    6080,
    6082,
    6083,
    6085,
    6086,
    6087,
    6088,
    6089,
    6090,
    6091,
    6092,
    6093,
    6094,
    6095,
    6096,
    6134,
    5987,
    6061,
]
FIXED = [40, 39, 1099, 53, 1026, 57, 52, 55, 56, 1011, 1184, 1108, 1124, 1113, 1141]
FROM = ["%d:254:%d:l" % (0xE000 + 4, i) for i in range(9)]
FROM += ["%d:254:%d:l" % (0xE000 + 3, i) for i in range(12)]
FROM += ["%d:53:0:w" % r for r in (2004, 2005, 2006, 2007)]
FROM += ["38:252:%d:l" % i for i in range(6)]
FROM += ["58181:53:0:w", "58182:53:0:w"]


def edit_world(path, dry):
    entry = ",".join(["0:0"] * 54)
    clubs = ",".join(str(t) for t in TEAMS)
    line = (
        "ccup %d ko=0 groups=%d group_size=6 entry=%s clubs=%s national=1 feed=4:14 "
        "fill=20 gdays=20,24,28,32,60,64,100,104,108,112 from=2026 until=2026 "
        "name=CAF World Cup 2026 Qualifying" % (REG, GROUPS, entry, clubs)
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
        print(
            "dry: CAF World Cup qualifying (%d groups, %d teams)" % (GROUPS, len(TEAMS))
        )
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("wc-caf-qualifying-" + stamp)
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
    M.put(c, M.CODE_OFF, "FL_WCCAFQ", M.COMP - M.CODE_OFF)
    C.append(c)
    master = bytearray(by[41])
    master[M.R_ID : M.R_ID + 2] = REG.to_bytes(2, "little")
    M.set_reg_cid(master, CID)
    master[M.R_TEAMS] = (master[M.R_TEAMS] & ~0x3F) | 54
    master[0x10] = (master[0x10] & ~0x1F) | GROUPS
    M.put_names(master, 0, "CAF World Cup 2026 Qualifying")
    R.append(master)
    for g in range(GROUPS):
        r = bytearray(by[1065])
        rid = REG + 1024 * (g + 1)
        r[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 6
        r[0x10] = (r[0x10] & ~0x1F) | GROUPS
        r[0x0A] = g
        r[0x06:0x08] = REG.to_bytes(2, "little")
        M.put_names(r, 0, "CAF World Cup 2026 Qualifying")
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
