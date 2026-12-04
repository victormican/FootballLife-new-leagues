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
WIN = 0x20000000
CLOSE = 0xC0000000
PRELIM_CID, PRELIM_REG = 3226, 58063
GOLD_CID, GOLD_REG = 446, 2090
Q = 0x33
A_GROUPS = [3125, 4149]
B_GROUPS = [59040, 60064, 61088, 62112]
PLAYIN_REG = 58045
FILL, D0, D1 = 80, 84, 87
YEAR = 2027


def tab(reg, pos):
    return TAB | (reg << 8) | pos


def rank(group, n):
    return RANK | (group << 8) | n


def close(reg, kind, slot):
    return CLOSE | (reg << 8) | (kind << 4) | slot


def win(reg, tie):
    return WIN | (reg << 8) | tie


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


def main():
    comp = bytearray(pesdb.wesys_unpack((DB / "Competition.bin").read_bytes()))
    regs = bytearray(
        pesdb.wesys_unpack((DB / "CompetitionRegulation.bin").read_bytes())
    )
    heads = {
        "Competition": (DB / "Competition.bin").read_bytes()[:3],
        "CompetitionRegulation": (DB / "CompetitionRegulation.bin").read_bytes()[:3],
    }
    tpl_comp = bytearray(
        comp[find_comp(comp, GOLD_CID) : find_comp(comp, GOLD_CID) + M.COMP]
    )
    tpl_ko = bytearray(regs[find_reg(regs, 2060) : find_reg(regs, 2060) + M.REG])
    existing = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    if PRELIM_CID not in existing:
        c = bytearray(tpl_comp)
        M.set_comp_cid(c, PRELIM_CID)
        M.put(c, M.CODE_OFF, "FL_GOLDCUP_PRELIM", M.COMP - M.CODE_OFF)
        comp.extend(c)
        k = bytearray(tpl_ko)
        k[M.R_ID : M.R_ID + 2] = PRELIM_REG.to_bytes(2, "little")
        M.set_reg_cid(k, PRELIM_CID)
        k[M.R_TEAMS] = (k[M.R_TEAMS] & 0xC0) | 16
        M.put_names(k, 0, "Concacaf Gold Cup Prelims")
        regs.extend(k)

    # 14 teams in 7 ties: A QF losers (4), A 3rd/4th (4), B best two runners-up (2),
    # and the four CNL Play-In winners
    q = [close(2104, Q, s) for s in range(4)]
    t = [
        tab(A_GROUPS[0], 3),
        tab(A_GROUPS[0], 4),
        tab(A_GROUPS[1], 3),
        tab(A_GROUPS[1], 4),
    ]
    p = [win(PLAYIN_REG, k) for k in range(4)]
    ties = [
        (q[0], t[0]),
        (q[1], t[1]),
        (q[2], t[2]),
        (q[3], t[3]),
        (rank(0, 1), p[0]),
        (rank(0, 2), p[1]),
        (p[2], p[3]),
    ]
    v = [PRELIM_REG, FILL, 2049 + (YEAR << 16), 1, 2 + (YEAR << 16), D0, D1, len(ties)]
    for a, b in ties:
        v += [0, a, b]
    v += [1, 4] + [tab(r, 2) for r in B_GROUPS]
    line = "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)

    # the Gold Cup group cup: nine fixed clubs plus the seven prelim winners
    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    w = text.splitlines()
    fixed = [39, 1099, 40, 42, 43, 1113, 1107, 41, 1104]
    froms = ",".join("%d:255:%d:w" % (PRELIM_REG, k) for k in range(7))
    for i, l in enumerate(w):
        if l.startswith("ccup 2090 "):
            head = l.split(" entry=")[0]
            tail = l.split(" name=", 1)[1]
            l = (
                head
                + " entry="
                + ",".join(["0:0"] * 16)
                + " clubs="
                + ",".join(str(x) for x in fixed)
                + " from="
                + froms
                + " fill=177 national=1 days=180,187,194,201,208,215 name="
                + tail
            )
            w[i] = l
    if line not in w:
        w.append(line)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("goldcup-prelim-" + stamp)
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
    WF.write_text(ending.join(w) + ending, encoding="utf-8")
    MOD_WF.write_text(ending.join(w) + ending, encoding="utf-8")
    print("Gold Cup prelim", line)
    print("Gold Cup 2090 updated")
    print("backup", bak)


if __name__ == "__main__":
    main()
