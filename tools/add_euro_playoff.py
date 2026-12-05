r"""python add_euro_playoff.py --world <livecpk world> [--db <pesdb>] [--dry]

Add the four UEFA EURO 2028 play-off ties and wire the final tournament to the
qualifying feed.  The feed (0xE000 + 1) holds 28 clubs: positions 0-19 direct,
20-27 the eight play-off clubs.  Each tie is a two-club single-match cup:
  2000: 20 v 27, 2001: 21 v 26, 2002: 22 v 25, 2003: 23 v 24.
Their winners are the four play-off places; the final reads positions 0-19 of
the feed and the four tie winners.
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
SRC_CID = 3212
SRC_REG = 58047
TIES = [
    ("UEFA EURO 2028 Play-off A", 3009, 2000, 20, 27),
    ("UEFA EURO 2028 Play-off B", 3010, 2001, 21, 26),
    ("UEFA EURO 2028 Play-off C", 3011, 2002, 22, 25),
    ("UEFA EURO 2028 Play-off D", 3012, 2003, 23, 24),
]
FINAL_REG = 41


def edit_world(path, dry):
    tmp = path.with_suffix(path.suffix + ".tmp")
    n = 0
    with (
        path.open("r", encoding="utf-8-sig", newline="") as src,
        tmp.open("w", encoding="utf-8", newline="") as dst,
    ):
        for l in src:
            s = l.rstrip("\r\n")
            if s.startswith("ccup %d " % FINAL_REG):
                # the final is built by euro_final_field in fl26swiss: 20 direct + host
                # places + the play-off winners.  It keeps 24 empty entries.
                s = re.sub(r" clubs=[0-9,]+", "", s, count=1)
                s = re.sub(r" from=[0-9]+:[0-9:wl,]+", "", s, count=1)
                n += 1
            dst.write(s + ("\r\n" if l.endswith("\r\n") else "\n"))
            if s.startswith("ccup %d " % FINAL_REG):
                for name, cid, reg, a, b in TIES:
                    dst.write(
                        "ccup %d ko=%d groups=0 entry=0:0,0:0 from=57345:254:%d:l,57345:254:%d:l "
                        "fill=60 days=70 from=2027 until=2027 name=%s\n"
                        % (reg, reg, a, b, name)
                    )
    if dry:
        tmp.unlink()
        return n
    os.replace(tmp, path)
    return n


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
    C = [
        bytearray(comp[i * M.COMP : (i + 1) * M.COMP])
        for i in range(len(comp) // M.COMP)
    ]
    R = [
        bytearray(regs[i * M.REG : (i + 1) * M.REG]) for i in range(len(regs) // M.REG)
    ]
    src_c = next(c for c in C if M.comp_cid(c) == SRC_CID)
    src_r = next(r for r in R if E.rid(r) == SRC_REG)
    if a.dry:
        print("dry: four play-off ties and final from feed")
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("euro-playoff-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    for name, cid, reg, a, b in TIES:
        c = bytearray(src_c)
        M.set_comp_cid(c, cid)
        M.put(c, M.CODE_OFF, ("FL_EUROPO%d" % cid)[:23], M.COMP - M.CODE_OFF)
        c[M.FLAG_OFF] = (c[M.FLAG_OFF] & ~7) | 2
        C.append(c)
        r = bytearray(src_r)
        r[M.R_ID : M.R_ID + 2] = reg.to_bytes(2, "little")
        M.set_reg_cid(r, cid)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 2
        M.put_names(r, 0, name)
        R.append(r)
    M.write_tables(str(db.parent.parent.parent), b"".join(C), b"".join(R), ents)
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
