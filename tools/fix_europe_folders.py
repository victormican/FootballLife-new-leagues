"""Nest any European league left at Select Team's root into its family folder.

The long build starts with its own copy of conmebol_groups.py; a folder-rule fix made
while it runs cannot change that output. This patches only the missing `confsub`
slot assignments, so no folder or league line is duplicated.
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORLD = os.path.join(
    "D:\\",
    "SP Football Life 2027 - pruebas",
    "SiderAddons",
    "livecpk",
    "_FL26SouthAmerica",
    "fl26world.txt",
)
EXTRA = {
    "Southern League Premier Central": "Non-League Premier",
    "Southern League Premier South": "Non-League Premier",
}


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else WORLD
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        lines = f.read().splitlines()
    leagues = {}
    for line in lines:
        if line.startswith("league ") and " name=" in line:
            fields = dict(re.findall(r"(\w+)=([^\s]+)", line))
            name = line.split(" name=", 1)[1]
            leagues[name] = int(fields["slot"])
    slot_line = next(i for i, x in enumerate(lines) if x.startswith("confsub slots="))
    name_line = next(i for i, x in enumerate(lines) if x.startswith("confsubnames "))
    slots = [
        tuple(int(n) for n in part.split(":"))
        for part in lines[slot_line][len("confsub slots=") :].split(",")
        if part.strip()
    ]
    folds = [
        tuple(part.split(":"))
        for part in lines[name_line][len("confsubnames ") :].split("|")
        if part.strip()
    ]
    folder_ids = {name: int(fid) for fid, _parent, _cid, name in folds}
    slot_map = dict(slots)
    added = 0
    for name, folder in EXTRA.items():
        if name not in leagues:
            raise SystemExit("league missing from world: " + name)
        if folder not in folder_ids:
            raise SystemExit("folder missing from world: " + folder)
        slot = leagues[name]
        if slot in slot_map:
            continue
        slots.append((slot, folder_ids[folder]))
        slot_map[slot] = folder_ids[folder]
        added += 1
        print("nested", name, "slot", slot, "in", folder)
    if added:
        lines[slot_line] = "confsub slots=" + ",".join("%d:%d" % s for s in slots)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write("\n".join(lines) + "\n")
    print("added", added, "slot(s);", len(slots), "total,", len(folds), "folders")


if __name__ == "__main__":
    main()
