"""Add serveslot for the Venezuelan pyramid slots that the game fills wrongly."""

import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, "tools")

w = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica")
wf = w / "fl26world.txt"
text = wf.read_text(encoding="utf-8-sig")
ending = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()
want = {208: 346, 613: 1608}
have = {int(m[1]) for l in lines for m in [re.match(r"^serveslot\s+(\d+)", l)] if m}
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("futve-serveslot-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
shutil.copy2(wf, bak / "fl26world.txt")
for slot, rid in want.items():
    if slot in have:
        print("exists", slot)
        continue
    lines.append("serveslot %d %d" % (slot, rid))
    print("+ serveslot", slot, rid)
wf.write_text(ending.join(lines) + ending, encoding="utf-8")
shutil.copy2(wf, w.parent.parent / "modules" / "fl26world.txt")
print("backup", bak)
