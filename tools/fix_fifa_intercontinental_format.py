r"""python fix_fifa_intercontinental_format.py --world <livecpk world> [--db <pesdb>] [--dry]

FIFA Intercontinental Cup, real 2026 dates: the AFC-OFC play-off in August,
the African-Asian-Pacific Cup in September, and the Derby of the Americas,
Challenger Cup and final in December.  Five rounds, one tie each, so the
UEFA champion is seeded straight into the final.

The regulation 58188 becomes a copy of the World Cup knockout (35, five
rounds: 0x30, 0x2e, 0x33, 0x34, 0x35).  The engine has no neutral venue:
the first side is at home.
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 3028
REG = 58188
SRC = 35
KEEP = 0xD0000000
WIN = 0x20000000
AFC, CAF, CONCACAF, OFC = 2054, 2058, 2064, 2066
CONMEBOL, UEFA = 10, 4


def source(reg):
    return KEEP | (reg << 8)


def winner(tie):
    return WIN | tie


def line():
    v = [REG, 50, 1, 5]
    for d in (56, 80, 161, 164, 168):
        v += [1, d, d]
    v += [5]
    v += [0, source(AFC), source(OFC)]
    v += [1, source(CAF), winner(0)]
    v += [2, source(CONMEBOL), source(CONCACAF)]
    v += [3, winner(1), winner(2)]
    v += [4, source(UEFA), winner(3)]
    v += [0]
    return "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)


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
            if s.startswith(b"sline fl26_swiss_tcup %d " % REG):
                s = new
                seen += 1
            dst.write(s + ending)
    if not seen:
        tmp.unlink()
        raise SystemExit("tcup %d not found in %s" % (REG, path))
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
    if SRC not in by or REG not in by:
        raise SystemExit(
            "the World Cup knockout or the Intercontinental regulation is missing"
        )
    if a.dry:
        print("dry: FIFA Intercontinental Cup, five rounds")
        print(line())
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("fifa-intercontinental-format-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    r = bytearray(by[SRC])
    r[M.R_ID : M.R_ID + 2] = REG.to_bytes(2, "little")
    M.set_reg_cid(r, CID)
    r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 32
    M.put_names(r, 0, "FIFA Intercontinental Cup")
    R = [x for x in R if E.rid(x) != REG]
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
