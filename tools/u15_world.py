import json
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
GROUPS = json.loads(Path("tools/u15_2026_groups.json").read_text(encoding="utf-8"))[
    "groups"
]

R_BACK, R_GROUP, R_GROUPS = 0x06, 0x0A, 0x10

# qualifying cups: (cid, master reg, groups, group letters)
QUAL = [
    (3202, 10111, ["A", "B", "C", "D", "E", "F", "G", "H"]),
    (3203, 10112, ["J", "K", "L", "M", "N", "O", "P", "Q"]),
    (3204, 10116, ["R", "S", "T", "U", "W", "X", "Y", "Z"]),
    (3205, 10117, ["AB", "AC", "AD", "AE", "AF"]),
    (3206, 10118, ["AA", "I", "V"]),
]
# category cups: (cid, ko reg, name)
CATS = [
    (3196, 58030, "Mundial Sub-15 - Categoría A"),
    (3197, 58031, "Mundial Sub-15 - Categoría B"),
    (3198, 58032, "Mundial Sub-15 - Categoría C"),
    (3199, 58033, "Mundial Sub-15 - Categoría D"),
    (3200, 58034, "Mundial Sub-15 - Categoría E"),
    (3201, 58035, "Mundial Sub-15 - Categoría F"),
]
GDAYS = [267, 270, 274, 277, 281]
KO_DAYS = [297, 300, 303, 306, 309]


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


comp = bytearray(pesdb.wesys_unpack((DB / "Competition.bin").read_bytes()))
regs = bytearray(pesdb.wesys_unpack((DB / "CompetitionRegulation.bin").read_bytes()))
heads = {
    "Competition": (DB / "Competition.bin").read_bytes()[:3],
    "CompetitionRegulation": (DB / "CompetitionRegulation.bin").read_bytes()[:3],
}
src_comp_custom = find_comp(comp, 37)
src_comp_wc = find_comp(comp, 27)
comp_custom = bytearray(comp[src_comp_custom : src_comp_custom + M.COMP])
comp_wc = bytearray(comp[src_comp_wc : src_comp_wc + M.COMP])
src_master = find_reg(regs, 2096)
src_group = find_reg(regs, 3120)
src_ko = find_reg(regs, 35)
master_tpl = bytearray(regs[src_master : src_master + M.REG])
group_tpl = bytearray(regs[src_group : src_group + M.REG])
ko_tpl = bytearray(regs[src_ko : src_ko + M.REG])

group_reg = {}
lines = []
for cid, reg, letters in QUAL:
    c = bytearray(comp_custom)
    M.set_comp_cid(c, cid)
    M.put(
        c,
        M.CODE_OFF,
        "FL_U15_%d" % (QUAL.index((cid, reg, letters)) + 1),
        M.COMP - M.CODE_OFF,
    )
    comp.extend(c)
    gsize = 6 if letters != ["AA", "I", "V"] else 5
    name = "Mundial Sub-15 - Clasificación %d" % (QUAL.index((cid, reg, letters)) + 1)
    regs.extend(
        tag(master_tpl, cid, reg, name, gsize * len(letters), groups=len(letters))
    )
    clubs = []
    for g, letter in enumerate(letters):
        greg = reg + (g + 1) * 1024
        group_reg[letter] = greg
        regs.extend(tag(group_tpl, cid, greg, name, gsize, back=reg, group=g))
        clubs.extend(GROUPS[letter])
    n = gsize * len(letters)
    line = (
        "ccup %d ko=0 groups=%d group_size=%d qual=0 entry=%s clubs=%s national=1 order=1 rounds=5 gdays=%s fill=260 name=%s"
        % (
            reg,
            len(letters),
            gsize,
            ",".join(["0:0"] * n),
            ",".join(str(t) for t in clubs),
            ",".join(str(d) for d in GDAYS),
            name,
        )
    )
    lines.append(line)

# the six categories: group winners -> A, runners-up -> B, ...
all_groups = [g for g in GROUPS]
for cid, ko, name in CATS:
    pos = CATS.index((cid, ko, name)) + 1
    sources = []
    for letter in all_groups:
        if pos == 6 and letter in ("AA", "I", "V"):
            continue
        sources.append("%d:%d" % (group_reg[letter], pos))
    c = bytearray(comp_wc)
    M.set_comp_cid(c, cid)
    M.put(c, M.CODE_OFF, "FL_U15_%s" % "ABCDEF"[pos - 1], M.COMP - M.CODE_OFF)
    comp.extend(c)
    regs.extend(tag(ko_tpl, cid, ko, name, len(sources)))
    line = "ccup %d ko=%d groups=0 entry=%s national=1 fill=290 days=%s name=%s" % (
        ko,
        ko,
        ",".join(sources),
        ",".join(str(d) for d in KO_DAYS),
        name,
    )
    lines.append(line)

text = WF.read_text(encoding="utf-8-sig")
ending = "\r\n" if "\r\n" in text else "\n"
world = text.splitlines()
for line in lines:
    if line not in world:
        world.append(line)

stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("u15-" + stamp)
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
WF.write_text(ending.join(world) + ending, encoding="utf-8")
MOD_WF.write_text(ending.join(world) + ending, encoding="utf-8")
print(
    "U-15 festival written: %d qualifying cups, %d categories" % (len(QUAL), len(CATS))
)
for l in lines:
    print(l[:220])
print("backup", bak)
