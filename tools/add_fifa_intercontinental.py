r"""python add_fifa_intercontinental.py --world <livecpk world> [--db <pesdb>] [--dry]

FIFA Intercontinental Cup (clubes, formato 2024): six continental champions,
five single matches:

  * AFC Champions League v OFC Champions League;
  * CONMEBOL Libertadores v CONCACAF Champions Cup;
  * CAF Champions League v the AFC/OFC winner;
  * that winner v the CONMEBOL/CONCACAF winner (Challenger Cup);
  * UEFA Champions League v the Challenger winner (final).

A tcup of four rounds on one regulation.  The champions are read with the
new 0xD source: the cup's kept winner (up to 330 days) or its live final.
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
KEEP = 0xD0000000
WIN = 0x20000000
AFC, CAF, CONCACAF, OFC = 2054, 2058, 2064, 2066
CONMEBOL, UEFA = 10, 4


def source(reg):
    return KEEP | (reg << 8)


def winner(tie):
    return WIN | tie


def line():
    v = [REG, 150, 1, 4]
    for d in (154, 158, 162, 166):
        v += [1, d, d]
    v += [5]
    v += [0, source(AFC), source(OFC)]
    v += [0, source(CONMEBOL), source(CONCACAF)]
    v += [1, source(CAF), winner(0)]
    v += [2, winner(2), winner(1)]
    v += [3, source(UEFA), winner(3)]
    v += [0]
    return "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)


def edit_world(path, dry):
    new = line().encode()
    tmp = path.with_suffix(path.suffix + ".new")
    seen = 0
    if dry:
        return new.decode()
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(b"sline fl26_swiss_tcup %d " % REG):
                continue
            dst.write(s + ending)
            if s.startswith(b"sline fl26_swiss_tcup 58187 "):
                dst.write(new + ending)
                seen += 1
    if not seen:
        tmp.unlink()
        raise SystemExit("no tcup anchor in %s" % path)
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
    if 4 not in by:
        raise SystemExit("the UEFA Champions League regulation is missing")
    if a.dry:
        print("dry: FIFA Intercontinental Cup")
        print(line())
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("fifa-intercontinental-" + stamp)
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
        src = next(c for c in C if M.comp_cid(c) == 2)
        c = bytearray(src)
        M.set_comp_cid(c, CID)
        M.put(c, M.CODE_OFF, "FL_FIFAINTER", M.COMP - M.CODE_OFF)
        C.append(c)
    if REG not in by:
        r = bytearray(by[4])
        r[M.R_ID : M.R_ID + 2] = REG.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 16
        M.put_names(r, 0, "FIFA Intercontinental Cup")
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
