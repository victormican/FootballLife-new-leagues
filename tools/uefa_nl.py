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

# the real 2026-27 draw (UEFA, 12 February 2026); Russia is suspended
LEAGUE_A = dict(
    cid=768,
    reg=2096,
    ko=2099,
    groups=4,
    gsize=4,
    name="UEFA Nations League A",
    teams=[
        8,
        12,
        9,
        29,  # A1 France, Italy, Belgium, Türkiye
        14,
        10,
        1550,
        28,  # A2 Germany, Netherlands, Serbia, Greece
        7,
        24,
        5,
        13,  # A3 Spain, Croatia, England, Czechia
        6,
        15,
        16,
        4,  # A4 Portugal, Denmark, Norway, Wales
    ],
)
LEAGUE_B = dict(
    cid=3193,
    reg=58016,
    ko=0,
    groups=4,
    gsize=4,
    name="UEFA Nations League B",
    teams=[
        3,
        11,
        23,
        1180,  # B1 Scotland, Switzerland, Slovenia, North Macedonia
        22,
        30,
        1174,
        2,  # B2 Hungary, Ukraine, Georgia, Northern Ireland
        1164,
        21,
        1,
        5440,  # B3 Israel, Austria, Republic of Ireland, Kosovo
        19,
        1170,
        26,
        17,  # B4 Poland, Bosnia, Romania, Sweden
    ],
)
LEAGUE_C = dict(
    cid=3194,
    reg=58017,
    ko=0,
    groups=4,
    gsize=4,
    name="UEFA Nations League C",
    teams=[
        1165,
        18,
        1169,
        1183,  # C1 Albania, Finland, Belarus, San Marino
        1551,
        1167,
        1171,
        59,  # C2 Montenegro, Armenia, Cyprus, Latvia
        1176,
        20,
        1173,
        1182,  # C3 Kazakhstan, Slovakia, Faroe Islands, Moldova
        1175,
        27,
        1172,
        1179,  # C4 Iceland, Bulgaria, Estonia, Luxembourg
    ],
)
LEAGUE_D = dict(
    cid=3195,
    reg=58018,
    ko=0,
    groups=2,
    gsize=3,
    name="UEFA Nations League D",
    teams=[
        5439,
        1181,
        1166,  # D1 Gibraltar, Malta, Andorra
        1178,
        1168,
        1177,  # D2 Lithuania, Azerbaijan, Liechtenstein
    ],
)
# the six matchdays of the 2026-27 league phase: 24-26 Sep, 27-29 Sep, 1-3 Oct,
# 4-6 Oct, 12-14 Nov, 15-17 Nov (one day of each window)
GDAYS = [267, 270, 274, 277, 316, 319]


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

src_comp = find_comp(comp, 768)
src_master = find_reg(regs, 2096)
src_group = find_reg(regs, 3120)
src_ko = find_reg(regs, 2099)
master_tpl = bytearray(regs[src_master : src_master + M.REG])
group_tpl = bytearray(regs[src_group : src_group + M.REG])
ko_tpl = bytearray(regs[src_ko : src_ko + M.REG])
comp_tpl = bytearray(comp[src_comp : src_comp + M.COMP])

# League A: reuse the native UEFA NL rows (the 2026-27 groups)
regs[src_master : src_master + M.REG] = tag(
    master_tpl,
    LEAGUE_A["cid"],
    LEAGUE_A["reg"],
    LEAGUE_A["name"],
    len(LEAGUE_A["teams"]),
    groups=LEAGUE_A["groups"],
)
for g in range(LEAGUE_A["groups"]):
    off = find_reg(regs, 3120 + g * 1024)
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
    ko_tpl, LEAGUE_A["cid"], LEAGUE_A["ko"], LEAGUE_A["name"], 8
)

# Leagues B, C and D: new competitions, groups only
for league in (LEAGUE_B, LEAGUE_C, LEAGUE_D):
    c = bytearray(comp_tpl)
    M.set_comp_cid(c, league["cid"])
    M.put(c, M.CODE_OFF, "FL_UEFANL_%s" % league["name"][-1], M.COMP - M.CODE_OFF)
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

# world lines: replace the old 16-team line
text = WF.read_text(encoding="utf-8-sig")
ending = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()
lines = [l for l in lines if not l.startswith("ccup 2096 ")]
for league, qual in ((LEAGUE_A, 2), (LEAGUE_B, 0), (LEAGUE_C, 0), (LEAGUE_D, 0)):
    n = league["groups"] * league["gsize"]
    line = (
        "ccup %d ko=%d groups=%d group_size=%d qual=%d entry=%s clubs=%s national=1 order=1 gdays=%s"
        % (
            league["reg"],
            league["ko"],
            league["groups"],
            league["gsize"],
            qual,
            ",".join(["0:0"] * n),
            ",".join(str(t) for t in league["teams"]),
            ",".join(str(d) for d in GDAYS),
        )
    )
    if league["cid"] == 768:
        line += " fill=247"
    line += " from=2026 until=2026"
    line += " name=" + league["name"]
    lines.append(line)

for line in (
    "nl 2096 up=0 down=58016 promote=0 demote=4",
    "nl 58016 up=2096 down=58017 promote=4 demote=4",
    "nl 58017 up=58016 down=58018 promote=4 demote=2",
    "nl 58018 up=58017 down=0 promote=2 demote=0",
):
    if line not in lines:
        lines.append(line)

stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("uefa-nl-" + stamp)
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
print("UEFA NL A/B/C/D written")
for l in lines:
    if l.startswith("ccup ") and "UEFA Nations League" in l:
        print(l)
print("backup", bak)
