r"""python fix_concacaf_central.py --world <livecpk world> [--db <pesdb>] [--dry]

Central American Cup 2026: 20 clubs in four groups of five, top two to the
eight-club knockout. The old row is four groups of four. Rewrites the group
master and its four replicas in place and the world's ccup line; the knockout
(2075) already takes eight clubs.

Entries, by association (2026 allocation): Costa Rica 4, Guatemala 4,
El Salvador 3, Honduras 3, Panama 3, Nicaragua 2, Belize 1. Pots follow the
association strength, one entry per pot per country where possible.
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 1624
REG = 2074
KO = 2075
GSIZE = 5
GROUPS = 4
ENTRIES = [
    (217, 1),
    (218, 1),
    (219, 1),
    (222, 1),
    (217, 2),
    (218, 2),
    (219, 2),
    (327, 1),
    (217, 3),
    (218, 3),
    (222, 2),
    (327, 2),
    (217, 4),
    (218, 4),
    (219, 3),
    (222, 3),
    (327, 3),
    (330, 1),
    (330, 2),
    (489, 1),
]


def replace_world(path, dry):
    tmp = path.with_suffix(path.suffix + ".tmp")
    changed = 0
    with (
        path.open("r", encoding="utf-8-sig", newline="") as src,
        tmp.open("w", encoding="utf-8", newline="") as dst,
    ):
        for line in src:
            s = line.rstrip("\r\n")
            if s.startswith("ccup %d " % REG):
                import re

                ent = ",".join("%d:%d" % e for e in ENTRIES)
                s = re.sub(r"entry=[0-9:,]+", "entry=" + ent, s, count=1)
                s = re.sub(r"groups=\d+", "groups=%d" % GROUPS, s, count=1)
                if "group_size=" not in s:
                    s = s.replace(
                        "groups=%d" % GROUPS,
                        "groups=%d group_size=%d" % (GROUPS, GSIZE),
                        1,
                    )
                extra = []
                if "qual=" not in s:
                    extra.append("qual=2")
                if "rounds=" not in s:
                    extra.append("rounds=%d" % GSIZE)
                if extra and "name=" in s:
                    s = s.replace("name=", " ".join(extra) + " name=", 1)
                changed += 1
            dst.write(s + ("\r\n" if line.endswith("\r\n") else "\n"))
    if dry:
        tmp.unlink()
        return changed
    os.replace(tmp, path)
    return changed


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
    rows = [
        bytearray(regs[i * M.REG : (i + 1) * M.REG]) for i in range(len(regs) // M.REG)
    ]
    by = {E.rid(r): r for r in rows}
    for rid in (REG, REG + 1024, REG + 2048, REG + 3072, REG + 4096):
        if rid not in by:
            raise SystemExit("missing regulation %d" % rid)
    if a.dry:
        print(
            "dry: would set %d clubs in %d groups of %d"
            % (GSIZE * GROUPS, GROUPS, GSIZE)
        )
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("concacaf-central-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    master = by[REG]
    master[M.R_TEAMS] = (master[M.R_TEAMS] & ~0x3F) | (GSIZE * GROUPS)
    master[0x10] = (master[0x10] & ~0x1F) | GROUPS
    for g in range(1, GROUPS + 1):
        rep = by[REG + 1024 * g]
        rep[M.R_TEAMS] = (rep[M.R_TEAMS] & ~0x3F) | GSIZE
    M.write_tables(str(db.parent.parent.parent), comp, b"".join(rows), ents)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "lines changed", replace_world(p, False))
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
