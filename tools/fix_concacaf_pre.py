r"""python fix_concacaf_pre.py --world <livecpk world> [--db <pesdb>] [--dry]

Fix the CONCACAF Champions Cup preliminary round: the world names it at
regulation 2052, above fl26swiss.dll's 1023 limit, so the module rejects it and
the 16-club bracket is left with five direct clubs and eleven empty places.
Copy the Champions League play-off template (reg 2) to a free low block with
eleven tie rows, point the cup's eleven entries and the lpre line at it.

The cup keeps its 27-club shape: five direct clubs and eleven two-leg ties.
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkeuropo as E
import mkleague as M
import pesdb

M.CID_WIDE = True

CID = 2064
OLD_REG = 2052
TIES = 11


def free_block(used):
    for new in range(300, 1024):
        ids = {new + g * E.STEP for g in range(TIES + 1)}
        if not ids & used:
            return new
    raise SystemExit("no free regulation block for the pre-round")


def replace_world(path, new_reg, dry):
    tmp = path.with_suffix(path.suffix + ".tmp")
    changed = 0
    with (
        path.open("r", encoding="utf-8-sig", newline="") as src,
        tmp.open("w", encoding="utf-8", newline="") as dst,
    ):
        for line in src:
            s = line.rstrip("\r\n")
            if s.startswith("ccup %d " % CID):
                for k in range(1, TIES + 1):
                    s = s.replace(
                        "%d:0" % (OLD_REG + k * E.STEP), "%d:0" % (new_reg + k * E.STEP)
                    )
                changed += 1
            elif s.startswith("lpre %d cup=%d " % (OLD_REG, CID)):
                s = s.replace("lpre %d " % OLD_REG, "lpre %d " % new_reg, 1)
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
    used = {E.rid(r) for r in rows}
    new = free_block(used)
    tpl = E._template(rows)
    added = E._copy_ties(tpl, new, CID, b"CONCACAF Champions Cup", TIES)
    print(
        "pre-round %d -> %d, ties %s"
        % (OLD_REG, new, ", ".join(str(new + g * E.STEP) for g in range(1, TIES + 1)))
    )
    if a.dry:
        print("dry: would append %d regulation rows" % (len(added) // M.REG))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("concacaf-pre-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    M.write_tables(str(db.parent.parent.parent), comp, regs + added, ents)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "lines changed", replace_world(p, new, False))
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
