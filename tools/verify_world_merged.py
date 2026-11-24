"""Check the installed merged world file without launching the game.

python tools/verify_world_merged.py [path/to/fl26world.txt]
"""

import collections
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(
    "D:\\",
    "SP Football Life 2027 - pruebas",
    "SiderAddons",
    "livecpk",
    "_FL26SouthAmerica",
    "fl26world.txt",
)
EUROPE = {204, 208, 210, 215, 228, 236}
FIELDS = re.compile(r"(\w+)=([^\s]+)")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    if not os.path.exists(path):
        raise SystemExit("missing world file: " + path)
    lines = open(path, encoding="utf-8-sig", errors="replace").read().splitlines()
    leagues = []
    for line in lines:
        if line.startswith("league ") and " name=" in line:
            row = dict(FIELDS.findall(line))
            row["name"] = line.split(" name=", 1)[1]
            leagues.append(row)
    cids = [int(x["cid"]) for x in leagues]
    slots = [int(x["slot"]) for x in leagues]
    countries = collections.Counter(int(x["country"]) for x in leagues)
    regional = [
        x
        for x in leagues
        if x.get("country") == "144" and x["name"].startswith("Regional ")
    ]
    mls = [x["name"] for x in leagues if "Major League Soccer" in x["name"]]
    europe = [x for x in leagues if int(x.get("country", 0)) in EUROPE]
    caps = {}
    for line in lines:
        if line.startswith("game "):
            caps = dict(FIELDS.findall(line))
    print("world file:", path)
    print(
        "leagues:",
        len(leagues),
        "unique cids:",
        len(set(cids)),
        "cids:",
        min(cids),
        max(cids),
    )
    print("unique slots:", len(set(slots)), "slots:", min(slots), max(slots))
    print("countries:", dict(sorted(countries.items())))
    print("Argentina regional zones:", len(regional))
    print("MLS duplicated:", bool(mls), mls[:3])
    print(
        "Europe leagues:",
        len(europe),
        dict(collections.Counter(x["country"] for x in europe)),
    )
    print("caps:", caps)
    assert len(cids) == len(set(cids)), "duplicate competition ids"
    assert len(slots) == len(set(slots)), "duplicate Select Team slots"
    assert len(regional) == 70, "expected the author's 70 regional zones"
    assert not mls, "MLS is shipped; a second one was created"
    assert len(europe) >= 120, "six European pyramids are incomplete"
    assert int(caps.get("teams", 0)) <= 8000, "team table over the installed cap"
    assert int(caps.get("players", 0)) <= 180017, "player table over the installed cap"
    print("OK")


if __name__ == "__main__":
    main()
