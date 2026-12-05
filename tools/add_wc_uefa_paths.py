r"""python add_wc_uefa_paths.py --world <livecpk world> [--db <pesdb>] [--dry]

Create the four UEFA World Cup 2026 play-off paths (4 clubs each) from feed 3
positions 12-27 and wire the World Cup final: 12 UEFA group winners + 4 path
winners replace the 16 fixed UEFA clubs.  The final keeps 24 fixed clubs
(CAF/AFC/Concacaf/OFC/hosts) and takes 6 CONMEBOL + 2 intercontinental winners.
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
SRC_CID, SRC_REG = 3184, 63071
FINAL_REG = 34
import json
_POTS = json.loads((HERE.parent / "data" / "wc2026_uefa_playoff_pots.json").read_text(encoding="utf-8"))
PATHS = [
    ("UEFA World Cup 2026 Play-off A", 3015, 2004, _POTS["paths"]["A"]),
    ("UEFA World Cup 2026 Play-off B", 3016, 2005, _POTS["paths"]["B"]),
    ("UEFA World Cup 2026 Play-off C", 3017, 2006, _POTS["paths"]["C"]),
    ("UEFA World Cup 2026 Play-off D", 3018, 2007, _POTS["paths"]["D"]),
]
FIXED = [
    40,
    37,
    53,
    1099,
    1026,
    32,
    1108,
    39,
    57,
    1051,
    1124,
    52,
    33,
    34,
    55,
    1141,
    1046,
    56,
    38,
    1040,
    1011,
    1184,
    1058,
    1113,
]
FROM = [57347 * 0 + 0xE000 + 3] * 12  FROM = [("%d:254:%d:l" % (0xE000 + 3, i)) for i in range(12)]
FROM += ["%d:53:0:w" % reg for _n, _c, reg, _p in PATHS]
FROM += ["38:252:%d:l" % i for i in range(6)]
FROM += ["58181:53:0:w", "58182:53:0:w"]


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
                s = re.sub(
                    r"clubs=[0-9,]+", "clubs=" + ",".join(map(str, FIXED)), s, count=1
                )
                s = re.sub(
                    r" from=[0-9]+:[0-9:wl,]+", " from=" + ",".join(FROM), s, count=1
                )
                n += 1
            dst.write(s + ("\r\n" if l.endswith("\r\n") else "\n"))
            if s.startswith("ccup %d " % FINAL_REG):
                for name, cid, reg, clubs in PATHS:
                    club_list = ",".join(str(c) for c in clubs)
                    dst.write(
                        "ccup %d ko=%d groups=0 entry=0:0,0:0,0:0,0:0 clubs=%s like=23 draw=seeded "
                        "fill=120 days=130,134 from=2026 until=2026 name=%s\n"
                        % (reg, reg, club_list, name)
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
        print("dry: four UEFA paths and final wiring")
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("wc-uefa-paths-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    for name, cid, reg, _pos in PATHS:
        c = bytearray(src_c)
        M.set_comp_cid(c, cid)
        M.put(
            c, M.CODE_OFF, ("FL_WCP%s" % chr(65 + cid - 3015))[:23], M.COMP - M.CODE_OFF
        )
        c[M.FLAG_OFF] = (c[M.FLAG_OFF] & ~7) | 2
        C.append(c)
        r = bytearray(src_r)
        r[M.R_ID : M.R_ID + 2] = reg.to_bytes(2, "little")
        M.set_reg_cid(r, cid)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 4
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
