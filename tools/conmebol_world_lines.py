"""Wire the built Five-Country world to the Colombian engines.

    python tools/conmebol_world_lines.py [path/to/fl26world.txt]

Reads the world file made by build_world_conmebol.py, finds the Primera C group set and:

  * writes the `xline fl26_col_pcko` that runs the seven two-legged rounds on one regulation;
  * changes that set's `low=` counts to `255` on its first group and `0` on the rest, which tells
    fl26chain that fl26swiss names the fifteen clubs that go up (all eight octavistas but the
    worst loser) instead of taking each group's top club.

The rest of the world (leagues, cups, ghome, fans) is untouched. Idempotent: run it again and the
lines are replaced, not piled up.
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT = os.path.join(
    ROOT,
    "out",
    "world-conmebol-game",
    "SiderAddons",
    "livecpk",
    "_FL27ConmebolTest",
    "fl26world.txt",
)

KO_REG = 314  # free regulation: the built leagues and cups stop at 265
FILL = [210, 230, 250, 270, 290, 310, 330]
DAYS = [215, 220, 235, 240, 255, 260, 275, 280, 295, 300, 315, 320, 335, 340]


def find_set(lines):
    names = {}
    for line in lines:
        if not line.startswith("league "):
            continue
        m = re.match(r"league (\d+) ", line)
        n = re.search(r"\bname=(.*)$", line)
        if m and n:
            names[int(m.group(1))] = n.group(1).strip()
    numbered = re.compile(r"^Primera C (?:0[1-9]|1\d|2[0-7])$")
    for i, line in enumerate(lines):
        if not line.startswith("gset "):
            continue
        up = re.search(r"\bup=(\d+):(\d+)", line)
        low = re.search(r"\blow=(\S+)", line)
        if not (up and low):
            continue
        groups = [p.split(":") for p in low.group(1).split(",")]
        ours = [
            int(p[0])
            for p in groups
            if len(p) == 3
            and p[2] == up.group(1)
            and numbered.match(names.get(int(p[0]), ""))
        ]
        if len(ours) == 27:
            return i, int(up.group(1)), ours
    raise SystemExit("no 27-group Primera C gset in the world file")


def wire(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        line_ending = "\r\n" if "\r\n" in f.read(4096) else "\n"
        f.seek(0)
        lines = f.read().splitlines()
    i, upper, groups = find_set(lines)
    line = lines[i]
    low = re.search(r"\blow=(\S+)", line).group(1)
    first = groups[0]
    parts = []
    for entry in low.split(","):
        reg, _n, pref = entry.split(":")
        if int(reg) in groups:
            parts.append("%s:%d:%s" % (reg, 255 if int(reg) == first else 0, pref))
        else:
            parts.append(entry)
    lines[i] = re.sub(r"\blow=\S+", "low=" + ",".join(parts), line)

    values = [KO_REG, len(groups)] + groups + FILL + DAYS
    xline = "xline fl26_col_pcko " + " ".join(str(v) for v in values)
    lines = [ln for ln in lines if not ln.startswith("xline fl26_col_pcko ")]
    at = next(
        (j + 1 for j, ln in enumerate(lines) if ln.startswith("cupdraw ")), len(lines)
    )
    lines.insert(at, xline)

    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(line_ending.join(lines) + line_ending)
    print(
        "wired %s: Primera C Especial %d, %d groups, xline reg %d"
        % (path, upper, len(groups), KO_REG)
    )


if __name__ == "__main__":
    wire(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
