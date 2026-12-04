import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, "tools")
import mkleague as M
import pesdb

M.CID_WIDE = True

WORLD = Path(
    r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
)
DB = WORLD / "common/etc/pesdb"
WF = WORLD / "fl26world.txt"
MOD_WF = WORLD.parent.parent / "modules" / "fl26world.txt"

TAB = 0x10000000
RANK = 0x40000000


def tab(reg, pos):
    return TAB | (reg << 8) | pos


def rank(group, n):
    return RANK | (group << 8) | n


A = [3120, 4144, 5168, 6192]
B = [59040, 60064, 61088, 62112]
C = [59041, 60065, 61089, 62113]
D = [59042, 60066]
CA = [3125, 4149]
CC = [59038, 60062, 61086]

UEFA_COMP, CNL_COMP, KO8, KO4 = 768, 1659, 2099, 2104
PLAYOFFS = [
    dict(
        reg=58042,
        cid=3207,
        comp=UEFA_COMP,
        ko_tpl=KO8,
        teams=8,
        name="Play-offs UEFA A/B",
        fill=80,
        days=(84, 87),
        groups=[[tab(r, 3) for r in A], [tab(r, 4) for r in A], [tab(r, 2) for r in B]],
        ties=[
            (rank(0, 4), rank(2, 1)),
            (rank(0, 3), rank(2, 2)),
            (rank(1, 1), rank(2, 3)),
            (rank(1, 2), rank(2, 4)),
        ],
    ),
    dict(
        reg=58043,
        cid=3208,
        comp=UEFA_COMP,
        ko_tpl=KO8,
        teams=8,
        name="Play-offs UEFA B/C",
        fill=80,
        days=(84, 87),
        groups=[[tab(r, 3) for r in B], [tab(r, 2) for r in C]],
        ties=[
            (rank(0, 4), rank(1, 1)),
            (rank(0, 3), rank(1, 2)),
            (rank(0, 2), rank(1, 3)),
            (rank(0, 1), rank(1, 4)),
        ],
    ),
    dict(
        reg=58044,
        cid=3209,
        comp=UEFA_COMP,
        ko_tpl=KO4,
        teams=4,
        name="Play-offs UEFA C/D",
        fill=80,
        days=(84, 87),
        groups=[[tab(r, 4) for r in C], [tab(r, 2) for r in D]],
        ties=[(rank(0, 1), rank(1, 2)), (rank(0, 2), rank(1, 1))],
    ),
    dict(
        reg=58045,
        cid=3210,
        comp=CNL_COMP,
        ko_tpl=KO8,
        teams=8,
        name="CONCACAF Nations League Play-In",
        fill=321,
        days=(324, 327),
        groups=[
            [tab(r, 5) for r in CA],
            [tab(r, 6) for r in CA],
            [tab(r, 1) for r in CC],
            [tab(r, 2) for r in CC],
        ],
        ties=[
            (rank(0, 1), rank(3, 1)),
            (rank(0, 2), rank(2, 3)),
            (rank(1, 1), rank(2, 2)),
            (rank(1, 2), rank(2, 1)),
        ],
    ),
]


def find_reg(regs, rid):
    for o in range(0, len(regs), M.REG):
        if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == rid:
            return o
    raise SystemExit("regulation %d not found" % rid)


def find_comp(comp, cid):
    for o in range(0, len(comp), M.COMP):
        if M.comp_cid(comp, o) == cid:
            return o
    raise SystemExit("competition %d not found" % cid)


def main():
    comp = bytearray(pesdb.wesys_unpack((DB / "Competition.bin").read_bytes()))
    regs = bytearray(
        pesdb.wesys_unpack((DB / "CompetitionRegulation.bin").read_bytes())
    )
    heads = {
        "Competition": (DB / "Competition.bin").read_bytes()[:3],
        "CompetitionRegulation": (DB / "CompetitionRegulation.bin").read_bytes()[:3],
    }
    src_uefa = find_comp(comp, UEFA_COMP)
    src_cnl = find_comp(comp, CNL_COMP)
    tpl_uefa = bytearray(comp[src_uefa : src_uefa + M.COMP])
    tpl_cnl = bytearray(comp[src_cnl : src_cnl + M.COMP])
    tpl_ko8 = bytearray(regs[find_reg(regs, KO8) : find_reg(regs, KO8) + M.REG])
    tpl_ko4 = bytearray(regs[find_reg(regs, KO4) : find_reg(regs, KO4) + M.REG])
    lines = []
    for p in PLAYOFFS:
        if (
            find_comp(comp, p["cid"])
            if p["cid"] in [M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)]
            else False
        ):
            continue
        c = bytearray(tpl_uefa if p["comp"] == UEFA_COMP else tpl_cnl)
        M.set_comp_cid(c, p["cid"])
        M.put(
            c, M.CODE_OFF, "FL_" + p["name"].replace(" ", "_")[:20], M.COMP - M.CODE_OFF
        )
        comp.extend(c)
        k = bytearray(tpl_ko8 if p["ko_tpl"] == KO8 else tpl_ko4)
        k[M.R_ID : M.R_ID + 2] = p["reg"].to_bytes(2, "little")
        M.set_reg_cid(k, p["cid"])
        k[M.R_TEAMS] = (k[M.R_TEAMS] & 0xC0) | p["teams"]
        M.put_names(k, 0, p["name"])
        regs.extend(k)
        year = 2026 if p["comp"] == CNL_COMP else 2027
        v = [
            p["reg"],
            p["fill"],
            2049 + (year << 16),
            1,
            2 + (year << 16),
            p["days"][0],
            p["days"][1],
            len(p["ties"]),
        ]
        for a, b in p["ties"]:
            v += [0, a, b]
        v.append(len(p["groups"]))
        for srcs in p["groups"]:
            v += [len(srcs)] + srcs
        lines.append("sline fl26_swiss_tcup " + " ".join(str(x) for x in v))
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("playoffs-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    for n in ("Competition", "CompetitionRegulation"):
        shutil.copy2(DB / (n + ".bin"), bak / (n + ".bin"))
    shutil.copy2(WF, bak / "fl26world.txt")
    (DB / "Competition.bin").write_bytes(
        pesdb.wesys_pack(bytes(comp), heads["Competition"])
    )
    (DB / "CompetitionRegulation.bin").write_bytes(
        pesdb.wesys_pack(bytes(regs), heads["CompetitionRegulation"])
    )
    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    w = text.splitlines()
    for l in lines:
        if l not in w:
            w.append(l)
    WF.write_text(ending.join(w) + ending, encoding="utf-8")
    MOD_WF.write_text(ending.join(w) + ending, encoding="utf-8")
    print("playoff cups", len(lines), "backup", bak)


if __name__ == "__main__":
    main()
