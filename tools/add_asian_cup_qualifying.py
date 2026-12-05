r"""python add_asian_cup_qualifying.py --world <livecpk world> [--db <pesdb>] [--dry]

AFC Asian Cup 2027 qualifying third round: 24 teams in six groups of four,
home and away, the six group winners to the finals.  The finals keep the 18
direct qualifiers and take the six winners from feed 9.

Groups: A Tajikistan/Philippines/Maldives/Timor-Leste; B Yemen/Lebanon/
Bhutan/Brunei; C Singapore/Hong Kong/Bangladesh/India; D Thailand/
Turkmenistan/Sri Lanka/Chinese Taipei; E Syria/Myanmar/Afghanistan/
Pakistan; F Malaysia/Vietnam/Laos/Nepal.
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 3033
MASTER = 2744
ROWS = (3768, 4792, 5816, 6840, 7864, 8888)
SRC_MASTER, SRC_COMP = 2220, 35
SRC_ROWS = (3244, 4268, 5292, 6316, 7340, 8364)
FINAL = 44
FEED = 9
FEED_REG = 0xE000 + FEED
DIRECT = [
    55,
    1026,
    1184,
    1032,
    1012,
    5751,
    53,
    1010,
    1011,
    1022,
    5757,
    1013,
    52,
    57,
    56,
    54,
    5750,
    1002,
]
QUAL = [
    1036,
    1025,
    6064,
    6068,  # A
    1034,
    1015,
    6062,
    6051,  # B
    1027,
    1007,
    1003,
    1008,  # C
    1031,
    6067,
    6066,
    6133,  # D
    1029,
    1020,
    1001,
    1023,  # E
    1017,
    1033,
    5988,
    1021,  # F
]
QUAL_LINE = (
    "ccup %d ko=0 groups=6 group_size=4 qual=0 clubs=%s national=1 order=1 "
    "feed=%d:23 fill=50 gdays=60,64,100,104,140,144 from=2026 until=9999 every=4 "
    "name=AFC Asian Cup 2027 Qualifying" % (MASTER, ",".join(map(str, QUAL)), FEED)
)


def edit_world(path, dry):
    if dry:
        return "ccup 44 clubs=18 from=feed9 | " + QUAL_LINE
    tmp = path.with_suffix(path.suffix + ".new")
    seen = 0
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(b"ccup %d " % FINAL):
                clubs = b"clubs=" + b",".join(str(x).encode() for x in DIRECT)
                frm = b" from=" + b",".join(
                    ("%d:254:%d:l" % (FEED_REG, i)).encode() for i in range(6)
                )
                s = re.sub(rb"clubs=[0-9,]+", clubs + frm, s, count=1)
                dst.write(s + ending)
                dst.write(QUAL_LINE.encode() + ending)
                seen += 1
                continue
            dst.write(s + ending)
    if not seen:
        tmp.unlink()
        raise SystemExit("no ccup %d in %s" % (FINAL, path))
    os.replace(tmp, path)
    return seen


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
    for rid in (SRC_MASTER, SRC_COMP and 35) + SRC_ROWS:
        if rid not in by and rid != 35:
            raise SystemExit("the template regulation %d is missing" % rid)
    if a.dry:
        print("dry: AFC Asian Cup 2027 qualifying")
        print(edit_world(world / "fl26world.txt", True))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("asian-cup-qualifying-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    if not any(M.comp_cid(c) == CID for c in C):
        src = next(c for c in C if M.comp_cid(c) == SRC_COMP)
        c = bytearray(src)
        M.set_comp_cid(c, CID)
        M.put(c, M.CODE_OFF, "FL_ASIANQ", M.COMP - M.CODE_OFF)
        C.append(c)
    if MASTER not in by:
        r = bytearray(by[SRC_MASTER])
        r[M.R_ID : M.R_ID + 2] = MASTER.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 24
        M.put_names(r, 0, "AFC Asian Cup 2027 Qualifying")
        R.append(r)
        for g, (row, src) in enumerate(zip(ROWS, SRC_ROWS)):
            r = bytearray(by[src])
            r[M.R_ID : M.R_ID + 2] = row.to_bytes(2, "little")
            M.set_reg_cid(r, CID)
            r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 4
            r[0x0A] = g
            r[0x06:0x08] = MASTER.to_bytes(2, "little")
            M.put_names(r, 0, "AFC Asian Cup 2027 Qualifying")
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
