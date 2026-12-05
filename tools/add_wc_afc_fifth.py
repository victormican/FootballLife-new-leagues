r"""python add_wc_afc_fifth.py --world <livecpk world> [--db <pesdb>] [--dry]

AFC World Cup 2026 fifth round: the two runners-up of the fourth round play a
two-legged tie; the winner goes to the intercontinental play-off (58182, in
place of the fixed Iraq).  The World Cup final keeps the two fourth-round
winners.
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 3022
REG = 58184
OLD = 58183
SEMI, FINAL_A, FINAL_B = 58180, 58181, 58182
FIXED = 0x50000000
WIN = 0x20000000
FEED = 0xE0000000
FEED_FOURTH = 0xE000 + 6


def tcup_line(reg, fill, d1, d2, ties, legs=1, until=2026):
    v = [reg, fill, 2049 | (until << 16), 1, legs | (until << 16), d1, d2, len(ties)]
    for r, a, b in ties:
        v += [r, a, b]
    v.append(0)
    return "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)


def edit_world(path, dry):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    ending = "\r\n" if path.read_bytes().find(b"\r\n") >= 0 else "\n"
    keep = [
        l
        for l in lines
        if not l.startswith(
            tuple(
                "sline fl26_swiss_tcup %d " % r
                for r in (SEMI, FINAL_A, FINAL_B, OLD, REG)
            )
        )
    ]
    idx = max(i for i, l in enumerate(keep) if l.startswith("sline fl26_swiss_tcup "))
    new = [
        tcup_line(
            SEMI,
            144,
            146,
            146,
            [
                (0, FIXED | 6123, FIXED | 41),
                (1, 0x10000000 | (38 << 8) | 7, FIXED | 6118),
            ],
        ),
        tcup_line(FINAL_A, 148, 150, 150, [(0, FIXED | 1050, WIN | (SEMI << 8) | 0)]),
        tcup_line(
            FINAL_B, 148, 150, 150, [(0, WIN | (REG << 8) | 0, WIN | (SEMI << 8) | 1)]
        ),
        tcup_line(
            REG,
            136,
            138,
            142,
            [(0, FEED | (FEED_FOURTH << 8) | 2, FEED | (FEED_FOURTH << 8) | 3)],
            legs=2,
        ),
    ]
    out = keep[: idx + 1] + new + keep[idx + 1 :]
    if dry:
        return new
    path.write_text(ending.join(out) + ending, encoding="utf-8")
    return new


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
    by = {E.rid(r): r for r in R}
    if 58181 not in by or 58182 not in by:
        raise SystemExit("the intercontinental play-off rows are missing")
    if a.dry:
        print("dry: AFC fifth round and play-off wiring")
        for l in edit_world(world / "fl26world.txt", True):
            print(l)
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("wc-afc-fifth-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    if not any(M.comp_cid(c) == CID for c in C):
        src_c = next(c for c in C if M.comp_cid(c) == 3321)
        c = bytearray(src_c)
        M.set_comp_cid(c, CID)
        M.put(c, M.CODE_OFF, "FL_WCAFC5", M.COMP - M.CODE_OFF)
        C.append(c)
    if REG not in by:
        src_r = by[58181]
        r = bytearray(src_r)
        r[M.R_ID : M.R_ID + 2] = REG.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 2
        M.put_names(r, 0, "AFC World Cup 2026 Fifth Round")
        R.append(r)
    M.write_tables(str(db.parent.parent.parent), b"".join(C), b"".join(R), ents)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "edited")
            for l in edit_world(p, False):
                print(" ", l)
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
