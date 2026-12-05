r"""python add_wc_uefa_qualifying.py --world <livecpk world> [--db <pesdb>] [--dry]

UEFA qualifying for the 2026 World Cup: 54 teams in twelve groups (six of four,
six of five), ten matchdays in the first half of 2026.  Feed 3 (rule 13) writes
28 clubs: the twelve winners (0..11), the twelve runners-up (12..23) and the
four best third-placed teams (24..27).  The four play-off paths take 12..27.
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 3014
REG = 2724
GROUPS = 12
SIZES = [4, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 5]
TEAMS = [
    1,
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9,
    10,
    11,
    12,
    13,
    14,
    15,
    16,
    17,
    18,
    19,
    20,
    21,
    22,
    23,
    24,
    26,
    27,
    28,
    29,
    30,
    59,
    1164,
    1165,
    1166,
    1167,
    1168,
    1169,
    1170,
    1171,
    1172,
    1173,
    1174,
    1175,
    1176,
    1177,
    1178,
    1179,
    1180,
    1181,
    1182,
    1183,
    1550,
    1551,
    5439,
    5440,
]


def add_world_line(path, dry):
    entry = ",".join(["0:0"] * 54)
    clubs = ",".join(str(t) for t in TEAMS)
    line = (
        "ccup %d ko=0 groups=%d sizes=%s entry=%s clubs=%s national=1 feed=3:13 "
        "fill=20 gdays=20,24,28,32,60,64,100,104,108,112 from=2026 until=2026 "
        "name=UEFA World Cup 2026 Qualifying"
        % (REG, GROUPS, ",".join(map(str, SIZES)), entry, clubs)
    )
    tmp = path.with_suffix(path.suffix + ".tmp")
    n = 0
    with (
        path.open("r", encoding="utf-8-sig", newline="") as src,
        tmp.open("w", encoding="utf-8", newline="") as dst,
    ):
        for l in src:
            dst.write(l)
            if l.startswith("ccup 2064 "):
                dst.write(line + ("\r\n" if l.endswith("\r\n") else "\n"))
                n += 1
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
            "dry: UEFA World Cup qualifying (%d groups, %d teams)"
            % (GROUPS, len(TEAMS))
        )
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("wc-uefa-qualifying-" + stamp)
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
    M.put(c, M.CODE_OFF, "FL_WCUEQ", M.COMP - M.CODE_OFF)
    C.append(c)
    master = bytearray(by[41])
    master[M.R_ID : M.R_ID + 2] = REG.to_bytes(2, "little")
    M.set_reg_cid(master, CID)
    master[M.R_TEAMS] = (master[M.R_TEAMS] & ~0x3F) | 54
    master[0x10] = (master[0x10] & ~0x1F) | GROUPS
    M.put_names(master, 0, "UEFA World Cup 2026 Qualifying")
    R.append(master)
    for g in range(GROUPS):
        r = bytearray(by[1065])
        rid = REG + 1024 * (g + 1)
        r[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | SIZES[g]
        r[0x10] = (r[0x10] & ~0x1F) | GROUPS
        r[0x0A] = g
        r[0x06:0x08] = REG.to_bytes(2, "little")
        M.put_names(r, 0, "UEFA World Cup 2026 Qualifying")
        R.append(r)
    M.write_tables(str(db.parent.parent.parent), b"".join(C), b"".join(R), ents)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "lines added", add_world_line(p, False))
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
