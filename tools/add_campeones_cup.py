r"""python add_campeones_cup.py --world <livecpk world> [--db <pesdb>] [--dry]

Campeones Cup: the MLS Cup champion v the Liga MX Campeon de Campeones
champion, one match.  A tcup of one round on one regulation; the champions
come from the 0xD source (kept winner or live final).
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 3029
REG = 58189
KEEP = 0xD0000000
MLS_CUP = 1923
LIGA_MX = 1145


def source(reg):
    return KEEP | (reg << 8)


def line():
    v = [REG, 60, 1, 1, 1, 70, 70, 1, 0, source(MLS_CUP), source(LIGA_MX), 0]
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
                continue
            dst.write(s + ending)
            if s.startswith(b"sline fl26_swiss_tcup 58188 "):
                dst.write(new + ending)
                seen += 1
    if not seen:
        tmp.unlink()
        raise SystemExit("no 58188 anchor in %s" % path)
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
    if 1145 not in by or 1923 not in by:
        raise SystemExit("the Campeon de Campeones or MLS Cup regulation is missing")
    if a.dry:
        print("dry: Campeones Cup")
        print(line())
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("campeones-cup-" + stamp)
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
        src = next(c for c in C if M.comp_cid(c) == 432)
        c = bytearray(src)
        M.set_comp_cid(c, CID)
        M.put(c, M.CODE_OFF, "FL_CAMPEONES", M.COMP - M.CODE_OFF)
        C.append(c)
    if REG not in by:
        r = bytearray(by[1145])
        r[M.R_ID : M.R_ID + 2] = REG.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 2
        M.put_names(r, 0, "Campeones Cup")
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
