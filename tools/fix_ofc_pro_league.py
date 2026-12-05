r"""python fix_ofc_pro_league.py --world <livecpk world> [--db <pesdb>] [--dry]

OFC Pro League 2027: the eight real franchises only (the four traditional
clubs' copies 69652-69655 leave the league), the calendar start on 22
January 2027 (day 205) and the Club World Cup's OFC place from the Pro
League (1797:1) instead of the Oberliga Hessia placeholder (1671:1).
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E
import pesdb

M.CID_WIDE = True
COPIES = (69652, 69653, 69654, 69655)
PRO_LEAGUE = 1797


def edit_world(path, dry):
    if dry:
        return "league 1797 ... clubs=8 ... kickoff=205 | ccup 2224 ... 1797:1"
    tmp = path.with_suffix(path.suffix + ".new")
    seen = 0
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(b"league %d " % PRO_LEAGUE):
                s = s.replace(b"clubs=12", b"clubs=8").replace(
                    b"kickoff=409", b"kickoff=205"
                )
                seen += 1
            if s.startswith(b"ccup 2224 "):
                s = s.replace(b"1671:1", b"1797:1")
                seen += 1
            dst.write(s + ending)
    if seen < 2:
        tmp.unlink()
        raise SystemExit("missing league 1797 or ccup 2224 in %s" % path)
    os.replace(tmp, path)
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--db")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    world = Path(a.world)
    db = Path(a.db) if a.db else world / "common" / "etc" / "pesdb"
    comp = M.load(str(db), "Competition.bin")
    regs = M.load(str(db), "CompetitionRegulation.bin")
    ents = M.load(str(db), "CompetitionEntry.bin")
    if a.dry:
        print("dry: OFC Pro League 8 clubs, 22 Jan 2027, CWC OFC place")
        print(edit_world(world / "fl26world.txt", True))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("ofc-pro-league-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    rows = pesdb.entry_rows(ents)
    keep = [r for r in rows if not (r["team"] in COPIES and r["comp"] == 1268)]
    removed = len(rows) - len(keep)
    out = b"".join(r["raw"] for r in keep)
    M.write_tables(str(db.parent.parent.parent), comp, regs, out)
    print("entries removed", removed)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "edited", edit_world(p, False))
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
