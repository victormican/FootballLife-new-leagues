r"""python fix_concacaf_champions_direct.py --world <livecpk world> [--db <pesdb>] [--dry]

The five direct places of the CONCACAF Champions Cup 2026 (bye to the round
of 16): the champions of the Leagues Cup (2071), the Central American Cup
(2075), the Caribbean Cup (2073), the Liga MX champion (Campeón de Campeones,
432) and the MLS league champion (51:1, the closest the world has to an MLS
Cup winner until that bracket exists). The old five were Canadian Premier
League positions 2-5.

The 22 first-round places stay on the preliminary round for now.
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M

M.CID_WIDE = True
REG = 2064
DIRECT = [(2071, 0), (2075, 0), (2073, 0), (432, 0), (51, 1)]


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
                old = ["216:1", "216:2", "216:3", "216:4", "216:5"]
                new = ["%d:%d" % e for e in DIRECT]
                for o, n in zip(old, new):
                    s = (
                        s.replace("entry=" + o + ",", "entry=" + n + ",", 1)
                        if "entry=" + o + "," in s
                        else s.replace("," + o + ",", "," + n + ",", 1)
                    )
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
    if a.dry:
        print("dry: five direct places -> %s" % ", ".join("%d:%d" % e for e in DIRECT))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("concacaf-champions-direct-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
            print(p, "lines changed", replace_world(p, False))
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
