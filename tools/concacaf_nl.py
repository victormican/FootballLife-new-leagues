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
NO_GROUP = 255

LEAGUE_A = dict(
    cid=1659,
    reg=2101,
    ko=2104,
    groups=2,
    gsize=6,
    name="Concacaf Nations League A",
    teams=[
        # Group A
        1124,
        1108,
        6107,
        42,
        1118,
        6110,
        # Group B
        1107,
        41,
        6118,
        43,
        80588,
        1104,
    ],
    seeds=[40, 39, 1099, 1113],  # Mexico, USA, Canada, Panama (ranking order 1..4)
)
LEAGUE_B = dict(
    cid=3191,
    reg=58012,
    ko=58013,
    groups=4,
    gsize=4,
    name="Concacaf Nations League B",
    teams=[
        # Group A
        6119,
        6111,
        6106,
        6104,
        # Group B
        6113,
        80589,
        6101,
        6103,
        # Group C
        6105,
        6112,
        6108,
        80593,
        # Group D
        6114,
        80590,
        6102,
        80592,
    ],
    seeds=[],
)
LEAGUE_C = dict(
    cid=3192,
    reg=58014,
    ko=58015,
    groups=3,
    gsize=3,
    name="Concacaf Nations League C",
    teams=[
        # Group A
        6109,
        6115,
        6116,
        # Group B
        6098,
        6099,
        6097,
        # Group C
        80591,
        6117,
        6100,
    ],
    seeds=[],
)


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

src_comp = find_comp(comp, 1659)
src_master = find_reg(regs, 2101)
src_group = find_reg(regs, 3125)
src_ko = find_reg(regs, 2104)
master_tpl = bytearray(regs[src_master : src_master + M.REG])
group_tpl = bytearray(regs[src_group : src_group + M.REG])
ko_tpl = bytearray(regs[src_ko : src_ko + M.REG])
comp_tpl = bytearray(comp[src_comp : src_comp + M.COMP])

# --- League A: reuse the native CNL rows
tag(regs, 0, 0, "", 0, 0)  # no-op placeholder to keep the helper's signature obvious
for league, master_off in ((LEAGUE_A, src_master),):
    regs[master_off : master_off + M.REG] = tag(
        master_tpl,
        league["cid"],
        league["reg"],
        league["name"],
        len(league["teams"]),
        groups=league["groups"],
    )
for g in range(LEAGUE_A["groups"]):
    off = find_reg(regs, 3125 + g * 1024)
    regs[off : off + M.REG] = tag(
        group_tpl,
        LEAGUE_A["cid"],
        LEAGUE_A["reg"] + (g + 1) * 1024,
        LEAGUE_A["name"],
        LEAGUE_A["gsize"],
        back=LEAGUE_A["reg"],
        group=g,
    )
regs[src_ko : src_ko + M.REG] = tag(
    ko_tpl,
    LEAGUE_A["cid"],
    LEAGUE_A["ko"],
    LEAGUE_A["name"],
    8,
)
comp[src_comp : src_comp + M.COMP] = comp_tpl  # keep the native competition row for A

# --- League B and C: new competition and regulation rows
for league in (LEAGUE_B, LEAGUE_C):
    c = bytearray(comp_tpl)
    M.set_comp_cid(c, league["cid"])
    M.put(c, M.CODE_OFF, "FL_CNL_%s" % league["name"][-1], M.COMP - M.CODE_OFF)
    comp.extend(c)

    regs.extend(
        tag(
            master_tpl,
            league["cid"],
            league["reg"],
            league["name"],
            len(league["teams"]),
            groups=league["groups"],
        )
    )
    for g in range(league["groups"]):
        regs.extend(
            tag(
                group_tpl,
                league["cid"],
                league["reg"] + (g + 1) * 1024,
                league["name"],
                league["gsize"],
                back=league["reg"],
                group=g,
            )
        )
    ko_n = 4
    regs.extend(tag(ko_tpl, league["cid"], league["ko"], league["name"], ko_n))

# --- world lines
text = WF.read_text(encoding="utf-8-sig")
ending = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()
lines = [l for l in lines if not l.startswith("ccup 2101 ")]
for league, qual in ((LEAGUE_A, 6), (LEAGUE_B, 7), (LEAGUE_C, 5)):
    n = league["groups"] * league["gsize"]
    line = (
        "ccup %d ko=%d groups=%d group_size=%d qual=%d entry=%s clubs=%s national=1 order=1"
        % (
            league["reg"],
            league["ko"],
            league["groups"],
            league["gsize"],
            qual,
            ",".join(["0:0"] * n),
            ",".join(str(t) for t in league["teams"]),
        )
    )
    if league["seeds"]:
        line += " seeds=" + ",".join(str(t) for t in league["seeds"])
    line += " name=" + league["name"]
    lines.append(line)

for line in (
    "nl 2101 up=0 down=58012 promote=0 demote=4 gpos=5 gnum=2",
    "nl 58012 up=2101 down=58014 promote=4 demote=4",
    "nl 58014 up=58012 down=0 promote=4 demote=0",
):
    if line not in lines:
        lines.append(line)

stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("concacaf-nl-" + stamp)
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
WF.write_text(ending.join(lines) + ending, encoding="utf-8")
MOD_WF.write_text(ending.join(lines) + ending, encoding="utf-8")
print("CNL A/B/C written")
for l in lines:
    if l.startswith("ccup ") and ("Nations League" in l):
        print(l)
print("backup", bak)
