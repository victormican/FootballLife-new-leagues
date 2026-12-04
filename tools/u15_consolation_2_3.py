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

CATS = ["A", "B", "C", "D", "E", "F"]
MAIN_KO = [58030 + i for i in range(6)]
R32, R16, QF, SF = 0x2E, 0x30, 0x33, 0x34


def find_reg(regs, rid):
    for o in range(0, len(regs), M.REG):
        if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == rid:
            return o
    raise SystemExit("reg %d not found" % rid)


def find_comp(comp, cid):
    for o in range(0, len(comp), M.COMP):
        if M.comp_cid(comp, o) == cid:
            return o
    raise SystemExit("cid %d not found" % cid)


def tag(row, cid, rid, name, teams):
    row = bytearray(row)
    row[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
    M.set_reg_cid(row, cid)
    row[M.R_TEAMS] = (row[M.R_TEAMS] & 0xC0) | teams
    M.put_names(row, 0, name)
    return row


def main():
    comp = bytearray(pesdb.wesys_unpack((DB / "Competition.bin").read_bytes()))
    regs = bytearray(
        pesdb.wesys_unpack((DB / "CompetitionRegulation.bin").read_bytes())
    )
    heads = {
        n: (DB / (n + ".bin")).read_bytes()[:3]
        for n in ("Competition", "CompetitionRegulation")
    }
    tpl16 = bytearray(regs[find_reg(regs, 2060) : find_reg(regs, 2060) + M.REG])
    tpl8 = bytearray(regs[find_reg(regs, 2093) : find_reg(regs, 2093) + M.REG])
    tpl4 = bytearray(regs[find_reg(regs, 2104) : find_reg(regs, 2104) + M.REG])
    tpl2 = bytearray(regs[find_reg(regs, 907) : find_reg(regs, 907) + M.REG])
    tpls = {16: tpl16, 8: tpl8, 4: tpl4, 2: tpl2}
    existing = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    lines = []

    for i, cat in enumerate(CATS):
        cat_comp = bytearray(
            comp[find_comp(comp, 3196 + i) : find_comp(comp, 3196 + i) + M.COMP]
        )
        base = 58080 + i * 4
        cid0 = 3231 + i * 4
        specs = [
            (
                0,
                8,
                "9.º-16.º",
                300,
                (302, 305, 308),
                ["%d:%d:%d:l" % (MAIN_KO[i], R16, s) for s in range(8)],
            ),
            (
                1,
                2,
                "11.º-12.º",
                306,
                (307,),
                ["%d:%d:%d:l" % (base, SF, s) for s in range(2)],
            ),
            (
                2,
                4,
                "13.º-16.º",
                303,
                (305, 308),
                ["%d:%d:%d:l" % (base, QF, s) for s in range(4)],
            ),
            (
                3,
                2,
                "15.º-16.º",
                306,
                (307,),
                ["%d:%d:%d:l" % (base + 2, SF, s) for s in range(2)],
            ),
        ]
        for off, size, label, fill, days, froms in specs:
            cid = cid0 + off
            if cid in existing:
                continue
            reg = base + off
            c = bytearray(cat_comp)
            M.set_comp_cid(c, cid)
            M.put(c, M.CODE_OFF, "FL_U15_%s_%d" % (cat, off + 1), M.COMP - M.CODE_OFF)
            comp.extend(c)
            name = "Mundial Sub-15 - Categoría %s %s" % (cat, label)
            regs.extend(tag(tpls[size], cid, reg, name, size))
            lines.append(
                "ccup %d ko=%d groups=0 entry=%s from=%s national=1 fill=%d days=%s name=%s"
                % (
                    reg,
                    reg,
                    ",".join("0:0" for _ in range(size)),
                    ",".join(froms),
                    fill,
                    ",".join(map(str, days)),
                    name,
                )
            )

        base = 58104 + i * 9
        cid0 = 3255 + i * 9
        s1732 = base
        s1724 = base + 1
        s2124 = base + 3
        s2532 = base + 5
        s2932 = base + 7
        specs = [
            (
                0,
                16,
                "17.º-32.º",
                298,
                (299, 302, 305, 308),
                ["%d:%d:%d:l" % (MAIN_KO[i], R32, s) for s in range(16)],
            ),
            (
                1,
                8,
                "17.º-24.º",
                300,
                (302, 305, 308),
                ["%d:%d:%d:w" % (s1732, R16, s) for s in range(8)],
            ),
            (
                2,
                2,
                "19.º-20.º",
                306,
                (307,),
                ["%d:%d:%d:l" % (s1724, SF, s) for s in range(2)],
            ),
            (
                3,
                4,
                "21.º-24.º",
                303,
                (305, 308),
                ["%d:%d:%d:l" % (s1724, QF, s) for s in range(4)],
            ),
            (
                4,
                2,
                "23.º-24.º",
                306,
                (307,),
                ["%d:%d:%d:l" % (s2124, SF, s) for s in range(2)],
            ),
            (
                5,
                8,
                "25.º-32.º",
                300,
                (302, 305, 308),
                ["%d:%d:%d:l" % (s1732, R16, s) for s in range(8)],
            ),
            (
                6,
                2,
                "27.º-28.º",
                306,
                (307,),
                ["%d:%d:%d:l" % (s2532, SF, s) for s in range(2)],
            ),
            (
                7,
                4,
                "29.º-32.º",
                303,
                (305, 308),
                ["%d:%d:%d:l" % (s2532, QF, s) for s in range(4)],
            ),
            (
                8,
                2,
                "31.º-32.º",
                306,
                (307,),
                ["%d:%d:%d:l" % (s2932, SF, s) for s in range(2)],
            ),
        ]
        for off, size, label, fill, days, froms in specs:
            cid = cid0 + off
            if cid in existing:
                continue
            reg = base + off
            c = bytearray(cat_comp)
            M.set_comp_cid(c, cid)
            M.put(c, M.CODE_OFF, "FL_U15_%s_%d" % (cat, off + 5), M.COMP - M.CODE_OFF)
            comp.extend(c)
            name = "Mundial Sub-15 - Categoría %s %s" % (cat, label)
            regs.extend(tag(tpls[size], cid, reg, name, size))
            lines.append(
                "ccup %d ko=%d groups=0 entry=%s from=%s national=1 fill=%d days=%s name=%s"
                % (
                    reg,
                    reg,
                    ",".join("0:0" for _ in range(size)),
                    ",".join(froms),
                    fill,
                    ",".join(map(str, days)),
                    name,
                )
            )

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("u15-consol23-" + stamp)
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
    print("u15 consolation 9-16/17-32:", len(lines), "cups", "backup", bak)


if __name__ == "__main__":
    main()
