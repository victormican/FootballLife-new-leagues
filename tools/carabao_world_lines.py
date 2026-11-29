"""Wire the Carabao Cup onto the world file, idempotently.

The 0.4.1 engine runs the whole competition on one regulation (``kcup``); the
older staged variant (``stcup`` with its ``stcarea`` list) is kept as a helper
for worlds that still carry the separate north/south pre-rounds.  The world
file lives in the livecpk folder and is copied to SiderAddons\\modules by the
build; both copies are read by sider/experimental/fl26swiss.lua.

    python tools/carabao_world_lines.py [path/to/fl26world.txt]

The days follow the project's validated Carabao weeks (1 January = day 0):
round 1 on 27 August, round 2 on 23 September, round 3 on 28 October, the
quarter-finals on 23 December, the first semi-final on 14 January and the
final on 15 March.  The two early rounds and the second semi-final leg are
the additions of the 0.4.1 eight-round engine.
"""

import os
import sys

REG = 48  # Custom Cup: knockout regulation, free in the combined world
TOP = 17  # Premier League
LOWS = [79, 365, 366]  # Championship, League One, League Two
SIZE = 32
SF2 = 27  # second semi-final leg, 28 January
FILL = [213, 220, 231, 258, 293, 349, 6, 66]
DAYS = [216, 223, 238, 265, 300, 356, 13, 73]

KCUPS = ("kcup ",)
STCUPS = ("stcup ", "stcarea ")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT = os.path.join(
    ROOT,
    "out",
    "world-combined",
    "SiderAddons",
    "livecpk",
    "_FL26SouthAmerica",
    "fl26world.txt",
)


def line():
    return "kcup reg=%d top=%d low=%s size=%d sf2=%d fill=%s days=%s" % (
        REG,
        TOP,
        ",".join(map(str, LOWS)),
        SIZE,
        SF2,
        ",".join(map(str, FILL)),
        ",".join(map(str, DAYS)),
    )


def staged_lines(pre, r1, r2, ko, areas, lows=None, size=SIZE):
    """The older north/south staged variant, as lines (not wired by default).

    ``pre``, ``r1``, ``r2`` and ``ko`` are lpre/knockout regulation ids;
    ``areas`` maps team id to 1 (north) or 2 (south).
    """
    lows = LOWS if lows is None else lows
    cup = "stcup top=%d low=%s pre=%d r1=%d,%d r2=%d,%d ko=%d size=%d" % (
        TOP,
        ",".join(map(str, lows)),
        pre,
        r1[0],
        r1[1],
        r2[0],
        r2[1],
        ko,
        size,
    )
    area = "stcarea " + ",".join("%d:%d" % (t, a) for t, a in sorted(areas.items()))
    return [cup, area]


def wire(path, lines=None):
    """Replace any previous kcup/stcup block with ``lines`` and return the path.

    ``lines`` defaults to the one-regulation Carabao Cup.  The insertion point
    is after the cupdraw lines, next to the other cup wiring of the world.
    """
    lines = [line()] if lines is None else list(lines)
    with open(path, "r", encoding="utf-8", newline="") as f:
        ending = "\r\n" if "\r\n" in f.read(4096) else "\n"
        f.seek(0)
        rows = f.read().splitlines()
    rows = [r for r in rows if not r.startswith(KCUPS + STCUPS)]
    at = next(
        (j + 1 for j, r in enumerate(rows) if r.startswith("cupdraw ")), len(rows)
    )
    rows[at:at] = lines
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(ending.join(rows) + ending)
    print("wired %s: %s" % (path, " | ".join(lines)), flush=True)
    return path


if __name__ == "__main__":
    wire(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
