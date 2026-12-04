r"""python fix_concacaf_leagues.py --world <livecpk world> --dll <new fl26swiss.dll> [--db <pesdb>] [--dry]

Leagues Cup 2026: 36 clubs, 18 MLS (league regulation 51) and 18 Liga MX
(regulation 221), one 36-club table with three cross-conference matches each,
top four of each half to an eight-club knockout. The native module builds the
fixtures from fl26leagues_table.h and selects the two halves with qual=10.

The world line becomes:
  ccup 2070 ko=2071 groups=1 sizes=36 qual=10 order=1 rounds=3 entry=...
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
REG = 2070
KO = 2071
ENTRIES = [(51, p) for p in range(1, 19)] + [(221, p) for p in range(1, 19)]


def replace_world(path, dry):
    tmp = path.with_suffix(path.suffix + ".tmp")
    changed = 0
    with (
        path.open("r", encoding="utf-8-sig", newline="") as src,
        tmp.open("w", encoding="utf-8", newline="") as dst,
    ):
        for line in src:
            s = line.rstrip("\r\n")
            if s.startswith("ccup %d " % REG):
                ent = ",".join("%d:%d" % e for e in ENTRIES)
                s = re.sub(r"entry=[0-9:,]+", "entry=" + ent, s, count=1)
                s = re.sub(r"groups=\d+", "groups=1", s, count=1)
                s = re.sub(r"group_size=\d+", "sizes=36", s, count=1)
                if "sizes=" not in s:
                    s = s.replace("groups=1 ", "groups=1 sizes=36 ", 1)
                for key, val in (("qual", "10"), ("order", "1"), ("rounds", "3")):
                    if (key + "=") not in s:
                        s = s.replace("name=", "%s=%s name=" % (key, val), 1)
                changed += 1
            dst.write(s + ("\r\n" if line.endswith("\r\n") else "\n"))
    if dry:
        tmp.unlink()
        return changed
    os.replace(tmp, path)
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--dll", required=True)
    ap.add_argument("--db")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    world = Path(a.world)
    db = Path(a.db) if a.db else world / "common" / "etc" / "pesdb"
    comp = M.load(str(db), "Competition.bin")
    regs = M.load(str(db), "CompetitionRegulation.bin")
    ents = M.load(str(db), "CompetitionEntry.bin")
    rows = [
        bytearray(regs[i * M.REG : (i + 1) * M.REG]) for i in range(len(regs) // M.REG)
    ]
    by = {E.rid(r): r for r in rows}
    for rid in (REG, REG + 1024, KO):
        if rid not in by:
            raise SystemExit("missing regulation %d" % rid)
    if a.dry:
        print("dry: 36 clubs, one table, knockout 8")
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("concacaf-leagues-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    master = by[REG]
    master[M.R_TEAMS] = (master[M.R_TEAMS] & ~0x3F) | 36
    master[0x10] = (master[0x10] & ~0x1F) | 1
    rep = by[REG + 1024]
    rep[M.R_TEAMS] = (rep[M.R_TEAMS] & ~0x3F) | 36
    ko = by[KO]
    ko[M.R_TEAMS] = (ko[M.R_TEAMS] & ~0x3F) | 8
    M.write_tables(str(db.parent.parent.parent), comp, b"".join(rows), ents)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "lines changed", replace_world(p, False))
    dll = Path(a.dll)
    for target in (
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26swiss.dll"),
        Path(
            r"C:\Users\viarm\test-carpeta\footballlife-next\sider\experimental\fl26swiss.dll"
        ),
    ):
        if target.exists():
            shutil.copy2(
                target, backup / ("old-" + target.parent.name + "-" + target.name)
            )
        shutil.copy2(dll, target)
        print("installed", target)
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
