r"""python fix_concacaf_caribbean.py --world <livecpk world> [--db <pesdb>] [--dry]

CONCACAF Caribbean Cup 2026: 10 clubs in two groups of five, top two to a
four-club knockout. The old row is four groups of four and an eight-club
knockout. Rewrites the group master and its two replicas, the knockout's club
count and the world's ccup line.

Entries, by association: Dominican Republic 3, Jamaica 3, Trinidad 2,
Haiti 1, Suriname 1 (the ten clubs of the 2026 edition).
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
REG = 2072
KO = 2073
GSIZE = 5
GROUPS = 2
ENTRIES = [
    (326, 1),
    (220, 1),
    (331, 1),
    (463, 1),
    (488, 1),
    (326, 2),
    (220, 2),
    (331, 2),
    (326, 3),
    (220, 3),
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
    for rid in (REG, REG + 1024, REG + 2048, KO):
        if rid not in by:
            raise SystemExit("missing regulation %d" % rid)
    if a.dry:
        print(
            "dry: would set %d clubs in %d groups of %d and a %d-club knockout"
            % (GSIZE * GROUPS, GROUPS, GSIZE, 2 * GROUPS)
        )
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("concacaf-caribbean-" + stamp)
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
    ko = by[KO]
    ko[M.R_TEAMS] = (ko[M.R_TEAMS] & ~0x3F) | (2 * GROUPS)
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
