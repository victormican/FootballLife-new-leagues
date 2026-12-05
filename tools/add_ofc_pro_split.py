r"""python add_ofc_pro_split.py --world <livecpk world> [--db <pesdb>] [--dry]

OFC Pro League 2027 split and finals: the eight-club league's first 14
matches feed a regular season (2746); the top four and bottom four play
three more matches in the Leaders (2747) and Challengers (2748) groups.
The finals are a tcup (58195): 4th Leaders v 1st Challengers, then
1st Leaders v the play-off winner and 2nd v 3rd, then the final on 6 June
2027 (day 340).
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 1268
REGULAR, LEADERS, CHALLENGERS = 2746, 2747, 2748
KO = 58195
SRC_REGULAR, SRC_LEADERS, SRC_CHALLENGERS, SRC_KO = 191, 192, 193, 2068
SPLIT = "split 1797 regular=2746 groups=2747,2748"


def src(reg, pos):
    return 0x10000000 | (reg << 8) | pos


def win(tie):
    return 0x20000000 | tie


def tcup_line():
    v = [KO, 325, 1, 3]
    for d in (330, 336, 340):
        v += [1, d, d]
    v += [4]
    v += [0, src(LEADERS, 4), src(CHALLENGERS, 1)]
    v += [1, src(LEADERS, 1), win(0)]
    v += [1, src(LEADERS, 2), src(LEADERS, 3)]
    v += [2, win(1), win(2)]
    v += [0]
    return "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)


def edit_world(path, dry):
    if dry:
        return SPLIT + " | " + tcup_line()
    tmp = path.with_suffix(path.suffix + ".new")
    split_seen = tcup_seen = 0
    with path.open("rb") as inpf, tmp.open("wb") as dst:
        for l in inpf:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(b"split 1797 "):
                continue
            if s.startswith(b"sline fl26_swiss_tcup %d " % KO):
                continue
            dst.write(s + ending)
            if s.startswith(b"league 1797 "):
                dst.write(SPLIT.encode() + ending)
                split_seen += 1
            if s.startswith(b"sline fl26_swiss_tcup 58189 "):
                dst.write(tcup_line().encode() + ending)
                tcup_seen += 1
    if not split_seen or not tcup_seen:
        tmp.unlink()
        raise SystemExit("missing league 1797 or tcup 58189 in %s" % path)
    os.replace(tmp, path)
    return split_seen + tcup_seen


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
    for rid in (SRC_REGULAR, SRC_LEADERS, SRC_CHALLENGERS, SRC_KO):
        if rid not in by:
            raise SystemExit("the template regulation %d is missing" % rid)
    if a.dry:
        print("dry: OFC Pro League split + finals")
        print(edit_world(world / "fl26world.txt", True))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("ofc-pro-split-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    if REGULAR not in by:
        for reg, src, teams, name in (
            (REGULAR, SRC_REGULAR, 8, "OFC Pro League Regular Season"),
            (LEADERS, SRC_LEADERS, 4, "OFC Pro League Leaders"),
            (CHALLENGERS, SRC_CHALLENGERS, 4, "OFC Pro League Challengers"),
            (KO, SRC_KO, 8, "OFC Pro League Finals"),
        ):
            r = bytearray(by[src])
            r[M.R_ID : M.R_ID + 2] = reg.to_bytes(2, "little")
            M.set_reg_cid(r, CID)
            r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | teams
            M.put_names(r, 0, name)
            R.append(r)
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
