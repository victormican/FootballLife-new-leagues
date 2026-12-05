r"""python add_wc_ofc_qualifying.py --world <livecpk world> [--db <pesdb>] [--dry]

OFC World Cup 2026 qualifying, the real format:

  * first round: four teams in two semi-finals and a final (Samoa, Tonga,
    Cook Islands, American Samoa); Samoa won;
  * second round: two groups of four -- A: Solomon Islands, Fiji, New
    Caledonia, Papua New Guinea; B: New Zealand, Tahiti, Vanuatu and the
    first-round winner -- the top two of each to the semi-finals and final;
  * the final's winner goes to the World Cup, the runner-up to the
    intercontinental play-off (58180, tie 0).

The World Cup final loses its fixed New Zealand and takes feed 7 slot 0;
the play-off semi-final takes feed 7 slot 1 instead of fixed New Caledonia.
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID1, CID2 = 3023, 3024
REG1, REG2, REGKO = 2729, 2728, 58186
G1, G2 = 3752, 4776
FIXED = 0x50000000
FEED = 0xE0000000
FEED_REG = 0xE000 + 7
WC_FIXED = [1108, 1124, 1113, 40, 39, 1099]
WC_FROM = ["57349:254:%d:l" % i for i in range(6)]
WC_FROM += ["57350:254:%d:l" % i for i in range(2)]
WC_FROM += ["57348:254:%d:l" % i for i in range(9)]
WC_FROM += ["57347:254:%d:l" % i for i in range(12)]
WC_FROM += ["%d:53:0:w" % r for r in (2004, 2005, 2006, 2007)]
WC_FROM += ["38:252:%d:l" % i for i in range(6)]
WC_FROM += ["%d:254:0:l" % FEED_REG]
WC_FROM += ["58181:53:0:w", "58182:53:0:w"]


def tcup_line(reg, fill, d1, d2, ties, legs=1, until=2026):
    v = [reg, fill, 2049 | (until << 16), 1, legs | (until << 16), d1, d2, len(ties)]
    for r, a, b in ties:
        v += [r, a, b]
    v.append(0)
    return "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)


def ccup_first():
    entry = ",".join(["0:0"] * 4)
    return (
        "ccup %d ko=%d groups=0 entry=%s clubs=6125,6128,6121,6120 like=23 "
        "draw=seeded fill=10 days=14,18 from=2026 until=2026 name=OFC World Cup 2026 First Round"
        % (REG1, REG1, entry)
    )


def ccup_second():
    entry = ",".join(["0:0"] * 8)
    return (
        "ccup %d ko=%d groups=2 group_size=4 qual=2 entry=%s "
        "clubs=6126,6122,6123,6124,1141,6127,6129 from=%d:53:0:w national=1 feed=7:19 order=1 "
        "fill=36 gdays=40,44,48 days=56,60 from=2026 until=2026 name=OFC World Cup 2026 Second Round"
        % (REG2, REGKO, entry, REG1)
    )


def edit_world(path):
    tmp = path.with_suffix(path.suffix + ".tmp")
    new_playoff = tcup_line(
        58180,
        144,
        146,
        146,
        [
            (0, FEED | (FEED_REG << 8) | 1, FIXED | 41),
            (1, 0x10000000 | (38 << 8) | 7, FIXED | 6118),
        ],
    )
    seen_wc = 0
    with (
        path.open("r", encoding="utf-8-sig", newline="") as src,
        tmp.open("w", encoding="utf-8", newline="") as dst,
    ):
        for l in src:
            s = l.rstrip("\r\n")
            ending = "\r\n" if l.endswith("\r\n") else "\n"
            if s.startswith(("ccup %d " % REG1, "ccup %d " % REG2)):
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
                dst.write(ccup_first() + ending)
                dst.write(ccup_second() + ending)
                seen_wc += 1
                continue
            if s.startswith("sline fl26_swiss_tcup 58180 "):
                s = new_playoff
            dst.write(s + ending)
    if not seen_wc:
        tmp.unlink()
        raise SystemExit("ccup 34 not found")
    os.replace(tmp, path)
    return seen_wc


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
    for rid in (2004, 2726, 3750, 4774, 58181, 58182):
        if rid not in by:
            raise SystemExit("the template regulation %d is missing" % rid)
    if a.dry:
        print("dry: OFC first and second round")
        print(ccup_first())
        print(ccup_second())
        print(
            tcup_line(
                58180,
                144,
                146,
                146,
                [
                    (0, FEED | (FEED_REG << 8) | 1, FIXED | 41),
                    (1, 0x10000000 | (38 << 8) | 7, FIXED | 6118),
                ],
            )
        )
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("wc-ofc-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))

    if not any(M.comp_cid(c) == CID1 for c in C):
        src = next(c for c in C if M.comp_cid(c) == 3020)
        c = bytearray(src)
        M.set_comp_cid(c, CID1)
        M.put(c, M.CODE_OFF, "FL_WCOFC1", M.COMP - M.CODE_OFF)
        c[M.FLAG_OFF] = (c[M.FLAG_OFF] & ~7) | 2
        C.append(c)
    if not any(M.comp_cid(c) == CID2 for c in C):
        src = next(c for c in C if M.comp_cid(c) == 3020)
        c = bytearray(src)
        M.set_comp_cid(c, CID2)
        M.put(c, M.CODE_OFF, "FL_WCOFC2", M.COMP - M.CODE_OFF)
        c[M.FLAG_OFF] = (c[M.FLAG_OFF] & ~7) | 2
        C.append(c)

    def add(reg, cid, teams, name, src, group=None, master=None):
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
        R.append(r)

    if REG1 not in by:
        add(REG1, CID1, 4, "OFC World Cup 2026 First Round", by[2004])
    if REGKO not in by:
        add(REGKO, CID2, 4, "OFC World Cup 2026 Second Round", by[2004])
    if REG2 not in by:
        add(REG2, CID2, 8, "OFC World Cup 2026 Second Round", by[2726])
        add(
            G1,
            CID2,
            4,
            "OFC World Cup 2026 Second Round",
            by[3750],
            group=0,
            master=REG2,
        )
        add(
            G2,
            CID2,
            4,
            "OFC World Cup 2026 Second Round",
            by[4774],
            group=1,
            master=REG2,
        )
    M.write_tables(str(db.parent.parent.parent), b"".join(C), b"".join(R), ents)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "edited", edit_world(p))
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
