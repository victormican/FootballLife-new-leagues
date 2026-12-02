"""Give the Academy's U17 clubs their names back, from the pack.

    python tools/fix_academy_club_names.py --world <world> [--apply]

Seventeen Academy leagues (`Inglaterra Sub-17 (clubes)` ...) had every club renamed to
the league's own name.  The pack's recipe carries the real list (`club_names`), and the
clubs' abbreviations still match it, so the names are written back in the same order.
"""

import argparse
import json
import os
import shutil
import sys
import time
import zipfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb

PACK = (
    os.environ.get("FL26_ACADEMY_PACK")
    or r"D:\Global-Youth-Academy-Expansion-1.1 league pack.fl26pack"
)
REC, T_ID, T_NAME, T_ABBR = 1532, 0x08, 0x170, 0x372
NAME_LEN = 70
COUNTRY = {
    204: "England",
    210: "Germany",
    236: "Spain",
    215: "Italy",
    208: "France",
    228: "Portugal",
    224: "Netherlands",
    197: "Belgium",
    190: "Turkey",
    211: "Greece",
    146: "Brazil",
    144: "Argentina",
    148: "Colombia",
    124: "Mexico",
    200: "Croatia",
    194: "Austria",
    76: "Morocco",
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    lines = (world / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
    with zipfile.ZipFile(PACK) as z:
        recipe = json.loads(z.read("recipe.json").decode("utf-8-sig"))
    pack = {}
    for L in recipe["leagues"]:
        age = (
            "U17"
            if L["name"].endswith("U17")
            else ("U19" if L["name"].endswith("U19") else "")
        )
        pack[(L["country"], len(L.get("club_names") or []), age)] = L
    targets = []
    for line in lines:
        if not line.startswith("league ") or not line.rstrip().endswith("(clubes)"):
            continue
        cid = int(line.split("cid=")[1].split()[0])
        country = int(line.split("country=")[1].split()[0])
        name = line.split("name=")[-1].strip()
        targets.append((cid, country, name))
    ents = pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    )
    by_comp = {}
    for r in ents:
        if r["team"] not in (0, 0xFFFFFFFF):
            by_comp.setdefault(r["comp"], []).append(r["team"])
    raw = bytearray(pesdb.wesys_unpack((db / "Team.bin").read_bytes()))
    pos = {}
    for o in range(0, len(raw), REC):
        pos[int.from_bytes(raw[o + T_ID : o + T_ID + 4], "little")] = o
    plan = []
    for cid, country, name in targets:
        ids = by_comp.get(cid, [])
        age = "U17" if "Sub-17" in name else ("U19" if "Sub-19" in name else "")
        L = pack.get((COUNTRY.get(country), len(ids), age))
        if not L:
            plan.append((cid, name, 0, "NO PACK LEAGUE"))
            continue
        plan.append((cid, name, len(ids), L["name"]))
        for i, tid in enumerate(ids):
            o = pos.get(tid)
            if o is None:
                continue
            raw[o + T_NAME : o + T_NAME + NAME_LEN] = (
                L["club_names"][i]
                .encode("utf-8")[: NAME_LEN - 1]
                .ljust(NAME_LEN, b"\0")
            )
    for cid, name, n, src in plan:
        print("%-32s cid %-5d %2d clubs <- %s" % (name, cid, n, src))
    if not args.apply:
        print("dry run: no file written")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("academy-clubs-" + stamp)
    backup.mkdir()
    shutil.copy2(db / "Team.bin", backup / "Team.bin")
    header = (db / "Team.bin").read_bytes()[:3]
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(bytes(raw), header))
    print("Team.bin written; backup", backup)


if __name__ == "__main__":
    main()
