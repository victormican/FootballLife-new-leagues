r"""python add_copa_america_2027.py --world <livecpk world> [--dry]

Copa America 2027: the native 16-club / four-group / eight-club knockout
regulation (104 and 43) with the ten CONMEBOL sides and the six 2024
invitees, played in 2027.  The 2027 guests are not confirmed; the 2024 six
stand in until CONMEBOL names them.
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M

TEAMS = [
    50,
    1128,
    45,
    47,
    44,
    51,
    48,
    46,
    49,
    1129,  # CONMEBOL
    42,
    43,
    41,
    40,
    1113,
    39,  # 2024 invitees
]
ANCHORS = (b"ccup 2743 ", b"ccup 2220 ")


def line():
    return (
        "ccup 104 ko=43 groups=4 group_size=4 qual=2 clubs=%s national=1 order=1 "
        "fill=150 gdays=154,158,162 days=166,170,174 from=2027 until=2027 "
        "name=Copa America 2027" % ",".join(map(str, TEAMS))
    )


def edit_world(path, dry):
    new = line().encode()
    if dry:
        return new.decode()
    tmp = path.with_suffix(path.suffix + ".new")
    seen = 0
    anchor = None
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(b"ccup 104 "):
                continue
            dst.write(s + ending)
            if anchor is None and s.startswith(ANCHORS[0]):
                anchor = ANCHORS[0]
                dst.write(new + ending)
                seen += 1
    if not seen:
        tmp.unlink()
        raise SystemExit("no anchor in %s" % path)
    os.replace(tmp, path)
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    world = Path(a.world)
    if a.dry:
        print("dry: Copa America 2027")
        print(line())
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("copa-america-2027-" + stamp)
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
