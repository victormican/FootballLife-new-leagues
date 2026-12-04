"""Add `serveslot` lines for the new group-12 Classics rows so fl26clubs serves them from their regulation."""

import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, "tools")
import selection_emblems as e

w = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica")
wf = w / "fl26world.txt"
mod = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt")
text = wf.read_text(encoding="utf-8-sig")
ending = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()
conf = next(l for l in lines if l.startswith("confgroups "))
slots = dict(e.pairs(e.field(conf, "slots")))
rows = []
for l in lines:
    if not l.startswith("league "):
        continue
    slot = int(e.field(l, "slot") or 123)
    if slots.get(slot) != 12:
        continue
    rid = int(l.split()[1])
    cid = int(e.field(l, "cid"))
    name = l.rsplit("name=", 1)[-1]
    rows.append((slot, rid, cid, name))
print("group12 rows", len(rows))
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("classic-serveslot-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
shutil.copy2(wf, bak / "fl26world.txt")

have = set()
for l in lines:
    m = re.match(r"^serveslot\s+(\d+)\s+(\d+)", l)
    if m:
        have.add(int(m.group(1)))
added = 0
for slot, rid, cid, name in rows:
    if slot in have:
        print("  exists", slot, name)
        continue
    lines.append("serveslot %d %d" % (slot, rid))
    have.add(slot)
    added += 1
    print("  + serveslot %d %d  %s" % (slot, rid, name))
wf.write_text(ending.join(lines) + ending, encoding="utf-8")
shutil.copy2(wf, mod)
print("added", added, "backup", bak)
