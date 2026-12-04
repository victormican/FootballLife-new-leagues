"""Add serveslot for every custom league slot (>361) so fl26clubs serves it from its regulation.

The native slots 0..361 are filled correctly by the game; custom slots can fall back to a stale
per-slot list (the French clubs seen under Classic Clubs 3/4).  This only writes `serveslot`
lines; it does not touch Team.bin, emblems, logos or any competition.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, "tools")

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--world", required=True)
ap.add_argument("--apply", action="store_true")
args = ap.parse_args()
w = Path(args.world)
wf = w / "fl26world.txt"
mod = w.parent.parent / "modules" / "fl26world.txt"
text = wf.read_text(encoding="utf-8-sig")
ending = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()
have = set()
for l in lines:
    m = re.match(r"^serveslot\s+(\d+)\s+(\d+)$", l)
    if m:
        have.add(int(m.group(1)))
todo = []
for l in lines:
    if not l.startswith("league "):
        continue
    slot = int(re.search(r"\bslot=(\d+)", l)[1])
    if slot <= 361 or slot in have:
        continue
    rid = int(l.split()[1])
    cid = int(re.search(r"\bcid=(\d+)", l)[1])
    todo.append((slot, rid, cid, l.rsplit("name=", 1)[-1]))
print("custom slots to serve:", len(todo))
if not args.apply:
    print("dry run")
    raise SystemExit(0)
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("serveslots-custom-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
shutil.copy2(wf, bak / "fl26world.txt")
for slot, rid, cid, name in todo:
    lines.append("serveslot %d %d" % (slot, rid))
wf.write_text(ending.join(lines) + ending, encoding="utf-8")
if mod.exists():
    shutil.copy2(wf, mod)
print("written", len(todo), "serveslot; backup", bak)
