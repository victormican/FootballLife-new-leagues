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

R_BACK, R_GROUP, R_GROUPS = 0x06, 0x0A, 0x10
GDAYS = [267, 270, 274, 277, 316, 319]

A_TEAMS = [8, 12, 9, 29, 14, 10, 1550, 28, 7, 24, 5, 13, 6, 15, 16, 4, 3, 11]
B_TEAMS = [
    23,
    1180,
    22,
    30,
    1174,
    2,
    1164,
    21,
    1,
    5440,
    19,
    1170,
    26,
    17,
    1165,
    18,
    1169,
    1183,
]
C_TEAMS = [
    1551,
    1167,
    1171,
    59,
    1176,
    20,
    1173,
    1182,
    1175,
    27,
    1172,
    1179,
    5439,
    1181,
    1166,
    1178,
    1168,
    1177,
]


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


def tag(row, cid, rid, name, teams, groups=None, back=None, group=None):
    row = bytearray(row)
    row[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
    M.set_reg_cid(row, cid)
    row[M.R_TEAMS] = (row[M.R_TEAMS] & 0xC0) | teams
    if back is not None:
        row[R_BACK : R_BACK + 2] = back.to_bytes(2, "little")
    if group is not None:
        row[R_GROUP] = group
    if groups is not None:
        row[R_GROUPS] = (row[R_GROUPS] & ~0x1F) | groups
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
    tpl_comp = bytearray(comp[find_comp(comp, 768) : find_comp(comp, 768) + M.COMP])
    tpl_master = bytearray(regs[find_reg(regs, 2096) : find_reg(regs, 2096) + M.REG])
    tpl_group = bytearray(regs[find_reg(regs, 3125) : find_reg(regs, 3125) + M.REG])
    tpl_ko = bytearray(regs[find_reg(regs, 2099) : find_reg(regs, 2099) + M.REG])
    existing = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    lines = []
    for cid, master, groups, ko, teams, letter in (
        (3223, 58058, (59082, 60106, 61130), 58059, A_TEAMS, "A"),
        (3224, 58060, (59084, 60108, 61132), 0, B_TEAMS, "B"),
        (3225, 58062, (59086, 60110, 61134), 0, C_TEAMS, "C"),
    ):
        if cid in existing:
            continue
        c = bytearray(tpl_comp)
        M.set_comp_cid(c, cid)
        M.put(c, M.CODE_OFF, "FL_UNL28_" + letter, M.COMP - M.CODE_OFF)
        comp.extend(c)
        name = "UEFA Nations League 2028-29 " + letter
        regs.extend(tag(tpl_master, cid, master, name, len(teams), groups=3))
        for g, greg in enumerate(groups):
            regs.extend(tag(tpl_group, cid, greg, name, 6, back=master, group=g))
        if ko:
            regs.extend(tag(tpl_ko, cid, ko, name, 8))
        entry = ",".join(["0:0"] * len(teams))
        line = (
            "ccup %d ko=%d groups=3 group_size=6 qual=%d entry=%s clubs=%s national=1 order=1 rounds=6 gdays=%s fill=247 from=2028 name=%s"
            % (
                master,
                ko,
                9 if ko else 0,
                entry,
                ",".join(str(t) for t in teams),
                ",".join(str(d) for d in GDAYS),
                name,
            )
        )
        lines.append(line)
    # the 2026-27 UEFA cups end before the 2028-29 ones start
    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    w = text.splitlines()
    for i, l in enumerate(w):
        if (
            l.startswith(("ccup 2096 ", "ccup 58016 ", "ccup 58017 ", "ccup 58018 "))
            and "until=" not in l
        ):
            w[i] = l.replace(" name=", " from=2026 until=2026 name=", 1)
    for l in lines:
        if l not in w:
            w.append(l)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("uefa-nl-2028-" + stamp)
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
    print("UEFA NL 2028-29 skeleton", len(lines), "backup", bak)
    for l in lines:
        print(l)


if __name__ == "__main__":
    main()
