r"""python add_wc_concacaf_qualifying.py --world <livecpk world> [--db <pesdb>] [--dry]

CONCACAF World Cup 2026 qualifying, the real format:

  * first round: British Virgin Islands v US Virgin Islands and Turks and
    Caicos v Anguilla, two legs; the winners join the second round;
  * second round: six groups of five -- A: Honduras, Antigua and Barbuda,
    Cuba, Bermuda, Cayman Islands; B: Costa Rica, Trinidad and Tobago,
    Saint Kitts and Nevis, Grenada, Bahamas; C: Haiti, Curacao, Saint Lucia,
    Barbados, Aruba; D: Panama, Nicaragua, Guyana, Montserrat, Belize;
    E: Jamaica, Guatemala, Dominican Republic, Dominica, first-round winner;
    F: El Salvador, Suriname, Puerto Rico, Saint Vincent, first-round winner
    -- the top two of each group to the third round;
  * third round: three groups of four -- A: Panama, Suriname, Guatemala,
    El Salvador; B: Curacao, Jamaica, Trinidad, Bermuda; C: Haiti, Honduras,
    Costa Rica, Nicaragua -- the winners go to the World Cup, the two best
    runners-up to the intercontinental play-off.

The World Cup final loses its three fixed CONCACAF clubs (Haiti, Curacao,
Panama) and takes feed 8 slots 0-2; the play-off semi-finals take feed 8
slots 3-4 instead of fixed Jamaica and Suriname.
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID1, CID2, CID3 = 3025, 3026, 3027
REG1 = 58187
REG3 = 2742
ROW3 = (3766, 4790, 5814)
FEED3 = 8
FEED7 = 7
FIXED = 0x50000000
FEED = 0xE0000000
# (letter, master, group row, feed, fixed clubs, first-round tie)
GROUPS = [
    ("A", 2730, 3754, 9, [43, 6098, 6105, 6103, 6104], None),
    ("B", 2731, 3755, 10, [42, 1118, 6112, 6108, 6100], None),
    ("C", 2732, 3756, 11, [1108, 1124, 6113, 6101, 6099], None),
    ("D", 2733, 3757, 12, [1113, 6110, 6119, 6109, 6102], None),
    ("E", 2734, 3758, 13, [41, 1107, 6107, 6106], 0),
    ("F", 2735, 3759, 14, [1104, 6118, 6111, 6114], 1),
]
# the twelve third-round places, in the order that makes the three groups
THIRD = [
    (12, 0),
    (14, 1),
    (13, 1),
    (14, 0),
    (11, 0),
    (13, 0),
    (10, 1),
    (9, 1),
    (11, 1),
    (9, 0),
    (10, 0),
    (12, 1),
]
WC_FIXED = [40, 39, 1099]
WC_FROM = ["57349:254:%d:l" % i for i in range(6)]
WC_FROM += ["57350:254:%d:l" % i for i in range(2)]
WC_FROM += ["57348:254:%d:l" % i for i in range(9)]
WC_FROM += ["57347:254:%d:l" % i for i in range(12)]
WC_FROM += ["%d:53:0:w" % r for r in (2004, 2005, 2006, 2007)]
WC_FROM += ["38:252:%d:l" % i for i in range(6)]
WC_FROM += ["57351:254:0:l"]
WC_FROM += ["57352:254:%d:l" % i for i in range(3)]
WC_FROM += ["58181:53:0:w", "58182:53:0:w"]


def tcup_line(reg, fill, d1, d2, ties, legs=1, until=2026):
    v = [reg, fill, 2049 | (until << 16), 1, legs | (until << 16), d1, d2, len(ties)]
    for r, a, b in ties:
        v += [r, a, b]
    v.append(0)
    return "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)


def first_line():
    return tcup_line(
        REG1,
        6,
        8,
        12,
        [(0, FIXED | 6116, FIXED | 6117), (0, FIXED | 6115, FIXED | 6097)],
        legs=2,
    )


def group_line(letter, master, feed, clubs, tie):
    entry = ",".join(["0:0"] * 5)
    frm = ""
    if tie is not None:
        frm = " from=%d:255:%d:w" % (REG1, tie)
    return (
        "ccup %d ko=0 groups=1 group_size=5 entry=%s clubs=%s%s national=1 feed=%d:21 "
        "order=1 fill=26 gdays=30,34,38,100,104 from=2026 until=2026 "
        "name=CONCACAF World Cup 2026 Second Round Group %s"
        % (master, entry, ",".join(map(str, clubs)), frm, feed, letter)
    )


def third_line():
    entry = ",".join(["0:0"] * 12)
    frm = ",".join("%d:254:%d:l" % (0xE000 + f, s) for f, s in THIRD)
    return (
        "ccup %d ko=0 groups=3 group_size=4 entry=%s from=%s national=3 feed=%d:22 "
        "order=1 fill=108 gdays=112,116,120,124,128,132 from=2026 until=2026 "
        "name=CONCACAF World Cup 2026 Third Round" % (REG3, entry, frm, FEED3)
    )


def playoff_line():
    return tcup_line(
        58180,
        144,
        146,
        146,
        [
            (0, FEED | ((0xE000 + FEED7) << 8) | 1, FEED | ((0xE000 + FEED3) << 8) | 3),
            (1, 0x10000000 | (38 << 8) | 7, FEED | ((0xE000 + FEED3) << 8) | 4),
        ],
    )


def edit_world(path):
    tmp = path.with_suffix(path.suffix + ".tmp")
    new_lines = [group_line(g[0], g[1], g[3], g[4], g[5]) for g in GROUPS]
    new_lines.append(third_line())
    seen_wc = 0
    with (
        path.open("r", encoding="utf-8-sig", newline="") as src,
        tmp.open("w", encoding="utf-8", newline="") as dst,
    ):
        for l in src:
            s = l.rstrip("\r\n")
            ending = "\r\n" if l.endswith("\r\n") else "\n"
            if s.startswith(
                tuple("ccup %d " % g[1] for g in GROUPS) + ("ccup %d " % REG3,)
            ):
                continue
            if s.startswith("sline fl26_swiss_tcup %d " % REG1):
                continue
            if s.startswith("ccup 34 "):
                s = re.sub(
                    r"clubs=[0-9,]+",
                    "clubs=" + ",".join(map(str, WC_FIXED)),
                    s,
                    count=1,
                )
                s = re.sub(
                    r" from=[0-9]+:[0-9:wl,]+", " from=" + ",".join(WC_FROM), s, count=1
                )
                dst.write(s + ending)
                for n in new_lines:
                    dst.write(n + ending)
                seen_wc += 1
                continue
            if s.startswith("sline fl26_swiss_tcup 58180 "):
                s = playoff_line()
            dst.write(s + ending)
            if s.startswith("sline fl26_swiss_tcup 58184 "):
                dst.write(first_line() + ending)
    if not seen_wc:
        tmp.unlink()
        raise SystemExit("ccup 34 not found")
    os.replace(tmp, path)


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
    for rid in (2004, 2726, 3750, 4774, 5798):
        if rid not in by:
            raise SystemExit("the template regulation %d is missing" % rid)
    if a.dry:
        print("dry: CONCACAF first, second and third round")
        print(first_line())
        for g in GROUPS:
            print(group_line(g[0], g[1], g[3], g[4], g[5]))
        print(third_line())
        print(playoff_line())
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("wc-concacaf-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))

    src_c = next(c for c in C if M.comp_cid(c) == 3020)
    for cid, code in ((CID1, "FL_WCCONC1"), (CID2, "FL_WCCONC2"), (CID3, "FL_WCCONC3")):
        if not any(M.comp_cid(c) == cid for c in C):
            c = bytearray(src_c)
            M.set_comp_cid(c, cid)
            M.put(c, M.CODE_OFF, code, M.COMP - M.CODE_OFF)
            c[M.FLAG_OFF] = (c[M.FLAG_OFF] & ~7) | 2
            C.append(c)

    def add(reg, cid, teams, name, src, group=None, master=None, type_=None):
        r = bytearray(src)
        r[M.R_ID : M.R_ID + 2] = reg.to_bytes(2, "little")
        M.set_reg_cid(r, cid)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | teams
        M.put_names(r, 0, name)
        if group is not None:
            r[0x0A] = group
            r[0x10] = (r[0x10] & ~0x1F) | 3
        if master is not None:
            r[0x06:0x08] = master.to_bytes(2, "little")
        if type_ is not None:
            r[0x10] = (r[0x10] & ~0x1F) | type_
        R.append(r)

    if REG1 not in by:
        add(REG1, CID1, 4, "CONCACAF World Cup 2026 First Round", by[2004], type_=0)
    for letter, master, row, feed, clubs, tie in GROUPS:
        if master not in by:
            add(
                master,
                CID2,
                5,
                "CONCACAF World Cup 2026 Second Round Group " + letter,
                by[2726],
                type_=3,
            )
            add(
                row,
                CID2,
                5,
                "CONCACAF World Cup 2026 Second Round Group " + letter,
                by[3750],
                group=0,
                master=master,
            )
    if REG3 not in by:
        add(REG3, CID3, 12, "CONCACAF World Cup 2026 Third Round", by[2726], type_=3)
        for g, row in enumerate(ROW3):
            add(
                row,
                CID3,
                4,
                "CONCACAF World Cup 2026 Third Round",
                by[(3750, 4774, 5798)[g]],
                group=g,
                master=REG3,
            )
    M.write_tables(str(db.parent.parent.parent), b"".join(C), b"".join(R), ents)
    import apply_wc_concacaf_world as W

    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "edited")
            W.apply(p)
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
