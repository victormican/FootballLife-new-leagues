r"""python fix_ofc_nations_2028.py --world <livecpk world> [--dry]

OFC Nations Cup 2028: the existing eight-team / two-group / four-team
knockout (2111 and 2113) is played in 2028 only.  The line had no year
bounds, so it would have been played every season.
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M

OLD = b" name=OFC Nations Cup"
NEW = b" from=2028 until=2028 name=OFC Nations Cup"


def edit_world(path, dry):
    if dry:
        return NEW.decode()
    tmp = path.with_suffix(path.suffix + ".new")
    seen = 0
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(b"ccup 2111 ") and b"from=2028" not in s:
                s = s.replace(OLD, NEW, 1)
                seen += 1
            dst.write(s + ending)
    if not seen:
        tmp.unlink()
        raise SystemExit("ccup 2111 without a 2028 bound not found in %s" % path)
    os.replace(tmp, path)
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    world = Path(a.world)
    if a.dry:
        print("dry: OFC Nations Cup 2028")
        print(NEW.decode())
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("ofc-nations-2028-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
            print(p, "edited", edit_world(p, False))
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
