r"""python fix_ofc_champions_2026.py --world <livecpk world> [--db <pesdb>] [--dry]

OFC Men's Champions League 2026: eight clubs in two groups of four, the
top two to a four-club knockout (semi-finals and final).  The first eight
places of the 16-club line are the real 2026 field; the knockout becomes
58194, a copy of the OFC Nations' four-club knockout (2113).

No FIFA place: the OFC Pro League champion now takes the Intercontinental
and Club World Cup places.
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 518
MASTER = 2065
KO = 58194
SRC_KO = 2113
ENTRY = "983:1,988:1,989:1,229:2,967:2,465:2,498:2,499:2"
LINE = (
    "ccup %d ko=%d groups=2 group_size=4 qual=2 entry=%s order=1 "
    "fill=30 gdays=39,43,47 days=50,52 from=2026 until=9999 comp=14 "
    "name=OFC Champions League" % (MASTER, KO, ENTRY)
)


def edit_world(path, dry):
    if dry:
        return LINE
    tmp = path.with_suffix(path.suffix + ".new")
    seen = 0
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(b"ccup %d " % MASTER):
                s = LINE.encode()
                seen += 1
            dst.write(s + ending)
    if not seen:
        tmp.unlink()
        raise SystemExit("no ccup %d in %s" % (MASTER, path))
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
    R = [
        bytearray(regs[i * M.REG : (i + 1) * M.REG]) for i in range(len(regs) // M.REG)
    ]
    by = {E.rid(r): r for r in R}
    if MASTER not in by or SRC_KO not in by:
        raise SystemExit("the OFC Champions League or its template is missing")
    if a.dry:
        print("dry: OFC Champions League 2026, 8 clubs / 2x4 / 4-club KO")
        print(LINE)
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("ofc-champions-2026-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    if KO not in by:
        r = bytearray(by[SRC_KO])
        r[M.R_ID : M.R_ID + 2] = KO.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 4
        M.put_names(r, 0, "OFC Champions League")
        R.append(r)
    m = by[MASTER]
    m[M.R_TEAMS] = (m[M.R_TEAMS] & ~0x3F) | 8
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
