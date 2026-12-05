r"""python add_fifa_arab_cup.py --world <livecpk world> [--db <pesdb>] [--dry]

FIFA Arab Cup 2025: 16 selections in four groups of four (the real groups),
the top two to an eight-club knockout, one match a round.  The final has no
third-place match in this build (the Leagues Cup knockout 2071 has none).
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 3030
MASTER = 2743
KO = 58192
ROWS = (3767, 4791, 5815, 6839)
SRC_MASTER = 2220
SRC_ROWS = (3244, 4268, 5292, 6316)
SRC_KO = 2071
SRC_COMP = 36
TEAMS = [
    1026,
    33,
    1029,
    5757,  # A: Qatar, Tunisia, Syria, Palestine
    32,
    56,
    1022,
    6073,  # B: Morocco, Saudi Arabia, Oman, Comoros
    34,
    1011,
    1032,
    1013,  # C: Egypt, Jordan, UAE, Kuwait
    1040,
    1010,
    1002,
    6095,  # D: Algeria, Iraq, Bahrain, Sudan
]


def line():
    return (
        "ccup %d ko=%d groups=4 group_size=4 qual=2 clubs=%s national=1 order=1 "
        "fill=150 gdays=154,158,162 days=166,170,174 from=2026 until=2026 "
        "name=FIFA Arab Cup" % (MASTER, KO, ",".join(map(str, TEAMS)))
    )


def edit_world(path, dry):
    new = line().encode()
    if dry:
        return new.decode()
    tmp = path.with_suffix(path.suffix + ".new")
    seen = 0
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            dst.write(s + ending)
            if s.startswith(b"ccup %d " % SRC_MASTER):
                dst.write(new + ending)
                seen += 1
    if not seen:
        tmp.unlink()
        raise SystemExit("no ccup %d anchor in %s" % (SRC_MASTER, path))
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
    for rid in (SRC_MASTER, SRC_KO) + SRC_ROWS:
        if rid not in by:
            raise SystemExit("the template regulation %d is missing" % rid)
    if a.dry:
        print("dry: FIFA Arab Cup")
        print(line())
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("fifa-arab-cup-" + stamp)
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
        M.put(c, M.CODE_OFF, "FL_ARABCUP", M.COMP - M.CODE_OFF)
        C.append(c)
    if MASTER not in by:
        r = bytearray(by[SRC_MASTER])
        r[M.R_ID : M.R_ID + 2] = MASTER.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 16
        M.put_names(r, 0, "FIFA Arab Cup")
        R.append(r)
        for g, (row, src) in enumerate(zip(ROWS, SRC_ROWS)):
            r = bytearray(by[src])
            r[M.R_ID : M.R_ID + 2] = row.to_bytes(2, "little")
            M.set_reg_cid(r, CID)
            r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 4
            r[0x0A] = g
            r[0x06:0x08] = MASTER.to_bytes(2, "little")
            M.put_names(r, 0, "FIFA Arab Cup")
            R.append(r)
        k = bytearray(by[SRC_KO])
        k[M.R_ID : M.R_ID + 2] = KO.to_bytes(2, "little")
        M.set_reg_cid(k, CID)
        k[M.R_TEAMS] = (k[M.R_TEAMS] & ~0x3F) | 8
        M.put_names(k, 0, "FIFA Arab Cup")
        R.append(k)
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
