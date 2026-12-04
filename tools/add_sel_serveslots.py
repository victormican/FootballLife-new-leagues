"""Add serveslot for group 6-12 selection rows on slots 1842..2047 (small batch)."""

import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, "tools")
import selection_emblems as e

w = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica")
wf = w / "fl26world.txt"
mod = w.parent.parent / "modules" / "fl26world.txt"
text = wf.read_text(encoding="utf-8-sig")
ending = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()
conf = next(l for l in lines if l.startswith("confgroups "))
slots = dict(e.pairs(e.field(conf, "slots")))
have = {int(m[1]) for l in lines for m in [re.match(r"^serveslot\s+(\d+)", l)] if m}
todo = []
for l in lines:
    if not l.startswith("league "):
        continue
    slot = int(e.field(l, "slot") or 123)
    if not (1842 <= slot <= 2047) or slot in have:
        continue
    if slots.get(slot) not in (6, 7, 8, 9, 10, 11, 12):
        continue
    rid = int(l.split()[1])
    todo.append((slot, rid, l.rsplit("name=", 1)[-1]))
print("rows", len(todo))
if not todo:
    raise SystemExit(0)
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("serveslots-sel-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
shutil.copy2(wf, bak / "fl26world.txt")
for slot, rid, name in todo:
    lines.append("serveslot %d %d" % (slot, rid))
wf.write_text(ending.join(lines) + ending, encoding="utf-8")
if mod.exists():
    shutil.copy2(wf, mod)
print("written", len(todo), "backup", bak)
