r"""python fix_caf_champions_16.py --world <livecpk world> [--db <pesdb>] [--dry]

CAF Champions League 2025-26: 16 clubs in four groups of four, the top two
of each to an eight-club knockout (quarter-finals and semi-finals two legs,
final one match).  The group master 2053 loses four groups and half its
field; its knockout becomes 58190, a copy of the AFC Challenge League's
eight-club knockout (the same two-leg QF/SF, single final).
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 513
MASTER = 2053
KO = 58190
SRC_KO = 2068
ROWS = (3077, 4101, 5125, 6149)
ENTRY = [
    "143:1",
    "182:1",
    "197:1",
    "198:1",
    "199:1",
    "205:1",
    "207:1",
    "210:1",
    "211:1",
    "212:1",
    "442:1",
    "443:1",
    "143:2",
    "199:2",
    "205:2",
    "210:2",
]


def edit_world(path, dry):
    new_entry = ",".join(ENTRY)
    pat = re.compile(rb"ko=\d+ groups=\d+ entry=[0-9:,]+")
    repl = ("ko=%d groups=4 group_size=4 qual=2 entry=%s" % (KO, new_entry)).encode()
    if dry:
        return repl.decode()
    tmp = path.with_suffix(path.suffix + ".new")
    seen = 0
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(b"ccup %d " % MASTER):
                s2, n = pat.subn(repl, s, count=1)
                if n:
                    s = s2
                    seen += 1
            dst.write(s + ending)
    if not seen:
        tmp.unlink()
        raise SystemExit("ccup %d not found in %s" % (MASTER, path))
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
    for rid in (MASTER, SRC_KO) + ROWS:
        if rid not in by:
            raise SystemExit("the regulation %d is missing" % rid)
    if a.dry:
        print("dry: CAF Champions League 16/4")
        print(edit_world(world / "fl26world.txt", True))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("caf-champions-16-" + stamp)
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
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 8
        M.put_names(r, 0, "CAF Champions League")
        R.append(r)
    m = by[MASTER]
    m[M.R_TEAMS] = (m[M.R_TEAMS] & ~0x3F) | 16
    for rid in ROWS:
        r = by[rid]
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 4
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
