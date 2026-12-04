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

CAT_NAMES = ["A", "B", "C", "D", "E", "F"]
MAIN_KO = [58030 + i for i in range(6)]
Q = 0x33
SF = 0x34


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
        "Competition": (DB / "Competition.bin").read_bytes()[:3],
        "CompetitionRegulation": (DB / "CompetitionRegulation.bin").read_bytes()[:3],
    }
    tpl4 = bytearray(regs[find_reg(regs, 2104) : find_reg(regs, 2104) + M.REG])
    tpl2 = bytearray(regs[find_reg(regs, 907) : find_reg(regs, 907) + M.REG])
    lines = []
    existing = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    for i, cat in enumerate(CAT_NAMES):
        cat_cid = 3196 + i
        cat_comp = bytearray(
            comp[find_comp(comp, cat_cid) : find_comp(comp, cat_cid) + M.COMP]
        )
        for off, size, tpl, label, fill, days, froms in (
            (
                0,
                4,
                tpl4,
                "5.º-8.º",
                304,
                (305, 308),
                ",".join("%d:%d:%d:l" % (MAIN_KO[i], Q, s) for s in range(4)),
            ),
            (
                1,
                2,
                tpl2,
                "7.º-8.º",
                306,
                (307,),
                ",".join("%d:%d:%d:l" % (58046 + 2 * i, SF, s) for s in range(2)),
            ),
        ):
            cid = 3211 + 2 * i + off
            if cid in existing:
                continue
            reg = 58046 + 2 * i + off
            c = bytearray(cat_comp)
            M.set_comp_cid(c, cid)
            M.put(c, M.CODE_OFF, "FL_U15_%s_%d" % (cat, size), M.COMP - M.CODE_OFF)
            comp.extend(c)
            name = "Mundial Sub-15 - Categoría %s %s" % (cat, label)
            regs.extend(tag(tpl, cid, reg, name, size))
            entry = ",".join(["0:0"] * size)
            line = (
                "ccup %d ko=%d groups=0 entry=%s from=%s national=1 fill=%d days=%s name=%s"
                % (reg, reg, entry, froms, fill, ",".join(str(d) for d in days), name)
            )
            lines.append(line)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("u15-consol-" + stamp)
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
    print("u15 5-8 cups", len(lines), "backup", bak)
    for l in lines:
        print(l)


if __name__ == "__main__":
    main()
