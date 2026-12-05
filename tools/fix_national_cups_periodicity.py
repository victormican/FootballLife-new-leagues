r"""python fix_national_cups_periodicity.py --world <livecpk world> [--dry]

National-team cups: the real cadence, repeated to the end of time.  Each
line gets until=9999 and every=N (2 or 4 years from its from year).  The
Gold Cup had no year bounds and would have been played every season.

  World Cup 34      2026 / 4
  EURO 41           2028 / 4
  Copa America 104  2027 / 4
  Asian Cup 44      2027 / 4
  AFCON 2220        2027 / 2
  Gold Cup 2090     2027 / 2
  OFC Nations 2111  2028 / 4
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M

TARGETS = {
    34: (2026, 4),
    41: (2028, 4),
    104: (2027, 4),
    44: (2027, 4),
    2220: (2027, 2),
    2090: (2027, 2),
    2111: (2028, 4),
}


def fix_line(s, year, every):
    if not re.search(rb"\sfrom=\d{4}(\s|$)", s):
        s = s.replace(b" name=", b" from=%d name=" % year, 1)
    if re.search(rb"\suntil=\d+", s):
        s = re.sub(rb"\suntil=\d+", b" until=9999", s, count=1)
    else:
        s = s.replace(b" name=", b" until=9999 name=", 1)
    if not re.search(rb"\severy=\d+", s):
        s = s.replace(b" name=", b" every=%d name=" % every, 1)
    return s


def edit_world(path, dry):
    if dry:
        return {
            r: fix_line(("ccup %d ... name=X" % r).encode(), y, e).decode()
            for r, (y, e) in TARGETS.items()
        }
    tmp = path.with_suffix(path.suffix + ".new")
    seen = {r: 0 for r in TARGETS}
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            for reg, (year, every) in TARGETS.items():
                if s.startswith(b"ccup %d " % reg):
                    s2 = fix_line(s, year, every)
                    if s2 != s:
                        s = s2
                        seen[reg] += 1
                    break
            dst.write(s + ending)
    missing = [r for r, n in seen.items() if not n]
    if missing:
        tmp.unlink()
        raise SystemExit("no line for %s in %s" % (missing, path))
    os.replace(tmp, path)
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    world = Path(a.world)
    if a.dry:
        print("dry: national cup periodicity")
        for r, s in edit_world(world / "fl26world.txt", True).items():
            print(r, s)
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("national-cups-periodicity-" + stamp)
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
