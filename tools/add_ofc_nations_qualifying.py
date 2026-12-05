r"""python add_ofc_nations_qualifying.py --world <livecpk world> [--db <pesdb>] [--dry]

OFC Men's Nations Cup 2028 qualifying: the four lowest-ranked teams
(American Samoa, Cook Islands, Samoa, Tonga) in one group; the winner joins
the seven direct clubs.  The final takes the group winner from 3769.

Also makes the AFCON 2027 qualifying a single 2026 edition that repeats every
two years (2026, 2028, ...), so the 2027 and 2029 finals get a fresh feed.
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 3034
MASTER = 2745
ROW = 3769
SRC_MASTER, SRC_ROW, SRC_COMP = 2111, 3135, 1661
FINAL = 2111
TEAMS = (6120, 6121, 6125, 6128)
DIRECT = (1141, 6122, 6124, 6123, 6127, 6126, 6129)
QUAL_LINE = (
    "ccup %d ko=0 groups=1 group_size=4 qual=0 clubs=%s national=1 order=1 "
    "fill=100 gdays=104,108,112 from=2027 until=9999 every=4 "
    "name=OFC Nations Cup 2028 Qualifying" % (MASTER, ",".join(map(str, TEAMS)))
)


def edit_world(path, dry):
    if dry:
        return "ccup 2111 clubs=7 from=3769 | " + QUAL_LINE + " | ccup 2723 every=2"
    tmp = path.with_suffix(path.suffix + ".new")
    seen = 0
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(b"ccup %d " % FINAL):
                clubs = b"clubs=" + b",".join(str(x).encode() for x in DIRECT)
                s = re.sub(
                    rb"clubs=[0-9,]+", clubs + b" from=%d:252:0:l" % ROW, s, count=1
                )
                dst.write(s + ending)
                dst.write(QUAL_LINE.encode() + ending)
                seen += 1
                continue
            if s.startswith(b"ccup 2723 "):
                s = s.replace(
                    b"gdays=250,254,320,324,60,64", b"gdays=60,64,100,104,140,144"
                )
                s = s.replace(b"fill=240", b"fill=50")
                s = s.replace(b"from=2026 until=2027", b"from=2026 until=9999 every=2")
                seen += 1
            dst.write(s + ending)
    if seen < 2:
        tmp.unlink()
        raise SystemExit("missing ccup 2111 or 2723 in %s" % path)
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
    for rid in (SRC_MASTER, SRC_ROW):
        if rid not in by:
            raise SystemExit("the template regulation %d is missing" % rid)
    if a.dry:
        print("dry: OFC Nations Cup 2028 qualifying and AFCON qualifying cadence")
        print(edit_world(world / "fl26world.txt", True))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("ofc-nations-qualifying-" + stamp)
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
        M.put(c, M.CODE_OFF, "FL_OFCNQ", M.COMP - M.CODE_OFF)
        C.append(c)
    if MASTER not in by:
        r = bytearray(by[SRC_MASTER])
        r[M.R_ID : M.R_ID + 2] = MASTER.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 4
        M.put_names(r, 0, "OFC Nations Cup 2028 Qualifying")
        R.append(r)
        r = bytearray(by[SRC_ROW])
        r[M.R_ID : M.R_ID + 2] = ROW.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 4
        r[0x0A] = 0
        r[0x06:0x08] = MASTER.to_bytes(2, "little")
        M.put_names(r, 0, "OFC Nations Cup 2028 Qualifying")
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
