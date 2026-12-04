"""Extract source-of-truth inventories (leagues, clubs, cups) for each FL27 resource."""

import collections
import csv
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, "tools")
import pesdb
import mkleague as M

M.CID_WIDE = True

OUT = Path("docs/research/resource-inventory-20261203")
OUT.mkdir(parents=True, exist_ok=True)

PES = (
    "Competition.bin",
    "CompetitionRegulation.bin",
    "CompetitionEntry.bin",
    "Team.bin",
)


def read_db(names, db_get):
    raw = {}
    for n in PES:
        key = next(
            (
                k
                for k in names
                if k.replace("\\", "/").endswith("common/etc/pesdb/" + n)
            ),
            None,
        )
        if key is None:
            raw[n] = b""
        else:
            raw[n] = pesdb.wesys_unpack(db_get(key))
    return raw


def tables(raw):
    teams = raw["Team.bin"]
    tname = {}
    for o in range(0, len(teams), 1532):
        tid = int.from_bytes(teams[o + 8 : o + 12], "little")
        tname[tid] = (
            teams[o + 0x170 : o + 0x170 + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
    ents = (
        pesdb.entry_rows(raw["CompetitionEntry.bin"])
        if raw["CompetitionEntry.bin"]
        else []
    )
    regs = (
        pesdb.reg_rows(raw["CompetitionRegulation.bin"])
        if raw["CompetitionRegulation.bin"]
        else []
    )
    by_comp = collections.defaultdict(list)
    for r in ents:
        if r["team"] not in (0, 0xFFFFFFFF):
            by_comp[r["comp"]].append(r["team"])
    rn = {}
    for r in regs:
        nm = (r["names"][0] or "").strip()
        if nm and r["comp"] not in rn:
            rn[r["comp"]] = nm
    return tname, by_comp, rn


def emit(label, leagues, clubs, cups, note=""):
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", label)
    with open(OUT / (safe + "_leagues.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["cid", "name", "clubs", "country", "slot", "tier"])
        w.writerows(leagues)
    with open(OUT / (safe + "_clubs.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["cid", "league", "team_id", "club"])
        w.writerows(clubs)
    with open(OUT / (safe + "_cups.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kind", "name"])
        w.writerows(cups)
    print(
        label,
        "| leagues",
        len(leagues),
        "| clubs rows",
        len(clubs),
        "| cups",
        len(cups),
        note,
    )


def inventory_world(label, wf_text, raw):
    tname, by_comp, rn = tables(raw)
    leagues, clubs, cups = [], [], []
    for l in wf_text.splitlines():
        if l.startswith("league "):
            cid = int(re.search(r"\bcid=(\d+)", l)[1])
            name = l.rsplit("name=", 1)[-1]
            country = int(re.search(r"\bcountry=(\d+)", l)[1])
            slot = int(re.search(r"\bslot=(\d+)", l)[1])
            clubs_field = int(re.search(r"\bclubs=(\d+)", l)[1])
            tier = int(re.search(r"\btier=(\d+)", l)[1])
            actual = len(by_comp[cid])
            leagues.append((cid, name, actual, country, slot, tier))
            for t in sorted(by_comp[cid]):
                clubs.append((cid, name, t, tname.get(t, "")))
            if actual != clubs_field:
                print("  WARN clubs mismatch", cid, name, clubs_field, actual)
        for kind in ("ccup", "kcup", "poff", "qround"):
            if l.startswith(kind + " "):
                nm = l.split("name=", 1)[-1] if "name=" in l else l
                cups.append((kind, nm))
    emit(label, leagues, clubs, cups)


def inventory_academy(label, zpath):
    z = zipfile.ZipFile(zpath)
    manifest = json.loads(z.read("manifest.json"))
    recipe = json.loads(z.read("recipe.json"))
    leagues, clubs, cups = [], [], []
    byname = {l["name"]: l for l in manifest.get("leagues", [])}
    for i, l in enumerate(recipe.get("leagues", [])):
        name = l["name"]
        country = l.get("country", "")
        n = len(l.get("club_names", [])) or l.get("clubs", 0)
        leagues.append((10000 + i, name, n, country, "", l.get("exchange", "")))
        for club in l.get("club_names", []):
            clubs.append((10000 + i, name, "", club))
    print(
        label,
        "| leagues",
        len(leagues),
        "| clubs",
        len(clubs),
        "| cups",
        len(cups),
        manifest.get("description", "")[:60],
    )
    emit(label, leagues, clubs, cups, "(manifest+recipe; no separate cup list)")


def main():
    here = Path.cwd()
    # GigaPack Original
    for label, zfile, inner in [
        (
            "GigapackOriginal",
            "D:/GigaPack-1.0.zip",
            "SiderAddons/livecpk/_FL26Megapack",
        ),
        ("GigapackOFC", "D:/OFCGigapack.zip", "SiderAddons/livecpk/_FL26Megapack"),
        (
            "Argentina",
            "D:/Argentina-FL27-world.zip",
            "SiderAddons/livecpk/_FL26ArgentinaPack",
        ),
    ]:
        z = zipfile.ZipFile(zfile)
        wf = z.read(inner + "/fl26world.txt").decode("utf-8-sig", "replace")
        names = z.namelist()
        raw = read_db(names, z.read)
        inventory_world(label, wf, raw)
    # Academy
    inventory_academy(
        "Academy", "D:/Global-Youth-Academy-Expansion-1.1 league pack.fl26pack"
    )
    # current world
    w = Path(
        r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
    )
    db = w / "common/etc/pesdb"
    raw = {
        n: pesdb.wesys_unpack((db / n).read_bytes()) if (db / n).exists() else b""
        for n in PES
    }
    inventory_world(
        "CurrentWorld", (w / "fl26world.txt").read_text(encoding="utf-8-sig"), raw
    )
    print("out", OUT.resolve())


if __name__ == "__main__":
    main()
