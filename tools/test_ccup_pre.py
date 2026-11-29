"""A continental cup's preliminary round ("europe_pre", 11.11.2026): ccup_plan with marked places, the
world file's lpre line. Offline; nothing of a game is read or written.

mato, 11.11.2026: every African and CONCACAF country needs a way into its continent's cups, and a cup
holds 32 (16 for the CONCACAF knockout) -- the clubs past the direct places play one-match ties first.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as B
import fl26world

N = 0


def ok(label, condition):
    global N
    assert condition, label
    N += 1
    print("ok %d - %s" % (N, label))


CL, CC, CONCACAF = 6, 7, 13
L = list(range(301, 353))  # 52 African top divisions, the strongest first

# --- the CAF Champions League: 12 champions and 4 runners-up direct, 24 champions and 8 runners-up
#     in the round; the 16 weakest champions go to the Confederation Cup's round
own, pre = [], {}
for i, r in enumerate(L):
    if i < 36:
        own.append((r, 1, CL, 0))
        if i >= 12:
            pre[(r, 1, CL)] = 100 + i
    else:
        own.append((r, 1, CC, 0))
        pre[(r, 1, CC)] = 200 + i
    if i < 12:
        own.append((r, 2, CL, 0))
        if i >= 4:
            pre[(r, 2, CL)] = (
                50 + i
            )  # the runners-up of the big leagues: the strongest of the round
        own.append((r, 3, CC, 0))
        if i >= 4:
            pre[(r, 3, CC)] = 150 + i
        own.append((r, 0, CC, 0))  # the cup winner: direct
    elif i < 20:
        own.append((r, 0, CC, 0))
        pre[(r, 0, CC)] = 160 + i  # a cup winner in the round
room = {r: 16 for r in L}
cups, notes = B.ccup_plan(own, room, pre=pre)
cl = next(c for c in cups if c["number"] == CL)
cc = next(c for c in cups if c["number"] == CC)
ok(
    "the Champions League is a cup of 32 in 8 groups",
    len(cl["entry"]) == 32 and cl["groups"] == 8,
)
ok(
    "16 direct places, the champions before the runners-up",
    cl["entry"][:16] == [(r, 1) for r in L[:12]] + [(r, 2) for r in L[:4]],
)
ok(
    "16 places for the winners of the ties, in the last two pots",
    cl["entry"][16:] == [("pre", k) for k in range(16)],
)
ties = cl["pre"]["ties"]
ok(
    "16 ties of two clubs, every marked place once",
    len(ties) == 16
    and sorted(tuple(e) for t in ties for e in t)
    == sorted([(r, 1) for r in L[12:36]] + [(r, 2) for r in L[4:12]]),
)
ok(
    "the strongest v the weakest, the weaker club at home (first)",
    ties[0] == [(L[35], 1), (L[4], 2)] and ties[15] == [(L[20], 1), (L[19], 1)],
)
ok(
    "no two clubs of a league in a tie",
    all(B.entry_league(a) != B.entry_league(b) for a, b in ties),
)
ok(
    "the round's days",
    (cl["pre"]["fill"], cl["pre"]["day"]) == (B.CCUP_PRE_FILL, B.CCUP_PRE_DAY),
)
ok(
    "the Confederation Cup: 4 third places and 12 cup winners direct",
    len(cc["entry"]) == 32
    and sorted(map(tuple, cc["entry"][:16]), key=str)
    == sorted([(r, 3) for r in L[:4]] + [("cup", r) for r in L[:12]], key=str),
)
t7 = [tuple(e) for t in cc["pre"]["ties"] for e in t]
ok(
    "its round: the 16 weakest champions, 8 third places and 8 cup winners",
    len(cc["pre"]["ties"]) == 16
    and sorted(t7, key=str)
    == sorted(
        [(r, 1) for r in L[36:]]
        + [(r, 3) for r in L[4:12]]
        + [("cup", r) for r in L[12:20]],
        key=str,
    ),
)
ok(
    "every one of the 52 countries is in one of the two cups or their rounds",
    {
        B.entry_league(e)
        for c in (cl, cc)
        for e in B.ccup_all_entries(c)
        if e[0] != "pre"
    }
    == set(L),
)
ok("nothing left out", not notes)

# --- the same places with no mark: the cup as before, the places past 32 get none
plain, pnotes = B.ccup_plan(own, room)
p6 = next(c for c in plain if c["number"] == CL)
ok(
    "without marks: 32 clubs, no round, and a note about the places that get none",
    len(p6["entry"]) == 32 and "pre" not in p6 and any("get none" in n for n in pnotes),
)
ok(
    "a mark on a place the cup has not got changes nothing",
    B.ccup_plan(own, room, pre={(999, 1, CL): 1})[0] == plain,
)

# --- the CONCACAF Champions Cup: a knockout of 16, all of it from the round; the shipped MLS places
#     make the round up to 32 and are its strongest
K = list(range(401, 427))  # 26 champions
own13 = [(r, 1, CONCACAF, 0) for r in K]
c13 = next(
    c
    for c in B.ccup_plan(
        own13,
        {r: 10 for r in K},
        pre={(r, 1, CONCACAF): i + 1 for i, r in enumerate(K)},
    )[0]
    if c["number"] == CONCACAF
)
mls = [
    tuple(e)
    for e in next(f for c, _n, _code, _conf, f in fl26world.CCUPS if c == CONCACAF)[:6]
]
ok(
    "a knockout of 16 with no groups, every place a tie's winner",
    c13["groups"] == 0
    and len(c13["entry"]) == 16
    and all(e[0] == "pre" for e in c13["entry"]),
)
ok(
    "the bracket: the first tie's winner v the last's",
    [e[1] for e in c13["entry"][:4]] == [0, 15, 1, 14],
)
ok(
    "16 ties: 26 champions and the first 6 shipped places",
    len(c13["pre"]["ties"]) == 16
    and sorted(tuple(e) for t in c13["pre"]["ties"] for e in t)
    == sorted(mls + [(r, 1) for r in K]),
)
ok(
    "the shipped places are the strongest: each meets one of the weakest champions",
    [tuple(t[1]) for t in c13["pre"]["ties"][:6]] == mls
    and [tuple(t[0]) for t in c13["pre"]["ties"][:6]] == [(r, 1) for r in K[:-7:-1]],
)
ok(
    "Champions Cup round one is two-legged, in February",
    c13["pre"]["fill"] == 1
    and tuple(c13["pre"]["days"]) == (33, 40)
    and c13["pre"]["two_leg"] == 1,
)
c13["ko"], c13["pre"]["reg"] = 618, 700
ok(
    "its lpre line has two legs, not single=1",
    B.cup_prelim_lines({"ccups": [c13]})[0].startswith(
        "lpre 700 cup=618 fill=1 days=33,40 entry="
    )
    and "single=1" not in B.cup_prelim_lines({"ccups": [c13]})[0],
)

# --- more marked places than the round takes: the weakest get none, and it says so
K2 = list(range(401, 441))  # 40 champions
c40, n40 = B.ccup_plan(
    [(r, 1, CONCACAF, 0) for r in K2],
    {r: 10 for r in K2},
    pre={(r, 1, CONCACAF): i + 1 for i, r in enumerate(K2)},
)
c40 = next(c for c in c40 if c["number"] == CONCACAF)
ok(
    "40 marked places: 32 play, the 8 with the weakest seeds get none (noted)",
    len(c40["pre"]["ties"]) == 16
    and (K2[32], 1) not in [tuple(e) for t in c40["pre"]["ties"] for e in t]
    and any("the last 8 get none" in n for n in n40),
)

# --- no size fits: built without the round, with a note
few, nfew = B.ccup_plan(
    [
        (301, 1, CL, 0),
        (302, 1, CL, 0),
        (303, 1, CL, 0),
        (304, 1, CL, 0),
        (305, 1, CL, 0),
    ],
    {r: 10 for r in range(301, 306)},
    pre={(305, 1, CL): 1},
)
ok(
    "4 direct places and 1 marked: no round, the cup of 4 as before",
    "pre" not in few[0]
    and len(few[0]["entry"]) == 4
    and any("without the round" in n for n in nfew),
)

# --- the world file's line
pl = {
    "leagues": [{"rid": r, "europe": [[1, CC], [0, CC]]} for r in (501, 502)]
    + [{"rid": r, "europe": [[1, CC]]} for r in (503, 504)],
    "ccups": [
        {
            "number": CC,
            "name": "CAF Confederation Cup",
            "ko": 618,
            "winners": [[501, 311], [502, 314]],
            "pre": {
                "ties": [[(504, 1), ("cup", 501)], [(503, 1), ("cup", 502)]],
                "fill": 226,
                "day": 232,
                "reg": 700,
                "cid": 61,
            },
        }
    ],
}
ok(
    "lpre line: one match, the cup winners by their cups' regulations, alt from the first free position",
    B.cup_prelim_lines(pl)
    == [
        "lpre 700 cup=618 fill=226 days=232,232 entry=504:1,311:0,503:1,314:0 single=1 alt=2:501:2,4:502:2"
    ],
)
ok(
    "a cup with no round writes no line",
    B.cup_prelim_lines({"leagues": [], "ccups": [{"number": CL, "ko": 616}]}) == [],
)
try:
    B.cup_prelim_lines(
        {
            "leagues": [],
            "ccups": [
                {
                    "number": CC,
                    "name": "X",
                    "ko": 1,
                    "winners": [],
                    "pre": {
                        "ties": [[(504, 1), ("cup", 501)]],
                        "fill": 1,
                        "day": 2,
                        "reg": 700,
                    },
                }
            ],
        }
    )
    ok("a cup winner of a country with no cup is a Build error", False)
except B.BuildError:
    ok("a cup winner of a country with no cup is a Build error", True)
ok(
    "the helper competition's code and name",
    (B.cup_pre_code({"number": 6}), B.cup_pre_name({"name": "CAF Champions League"}))
    == ("FL_PRE6", "CAF Champions League Preliminary Round"),
)
# --- the name in the competition table (24 bytes): the Build of 11.11. stopped on the long one
for nm in (
    "CAF Champions League",
    "CAF Confederation Cup",
    "CONCACAF Champions Cup",
    "AFC Champions League Two",
    "OFC Champions League",
    "Copa",
    "Ligue des Champions de la CAF ééé",
    "é" * 30,
):
    t = B.cup_pre_table_name({"name": nm})
    ok(
        "the table name of %r is %r, 24 bytes at most" % (nm, t),
        0 < len(t.encode("utf-8")) <= 24 and nm.startswith(t),
    )
ok(
    "a short cup name is kept whole",
    B.cup_pre_table_name({"name": "CONCACAF Champions Cup"})
    == "CONCACAF Champions Cup",
)
ok(
    "cwcaccess writes JSON list pairs",
    B.cwc_access_lines({"cwc_access": [[17, 8]] * 32, "cwc_cycle": 1})
    == ["cwcaccess 1 " + ",".join(["17:8"] * 32)],
)

# --- with the game's tables (a pesdb folder): the helper competition is really made, as the Build makes it
if len(sys.argv) > 1:
    import shutil
    import tempfile
    import mkeuropo
    import mkleague as M

    base = sys.argv[1]
    comp, regs = (
        M.load(base, "Competition.bin"),
        M.load(base, "CompetitionRegulation.bin"),
    )
    cids = {M.comp_cid(comp[i : i + M.COMP]) for i in range(0, len(comp), M.COMP)}
    rids = {
        int.from_bytes(regs[i + M.R_ID : i + M.R_ID + 2], "little")
        for i in range(0, len(regs), M.REG)
    }
    cid = next(c for c in range(130, 256) if c not in cids)
    master = next(
        r
        for r in range(300, 1000)
        if not any((r + g * 1024) in rids for g in range(17))
    )
    for nm in (
        "CAF Champions League",
        "CAF Confederation Cup",
        "CONCACAF Champions Cup",
    ):
        out = tempfile.mkdtemp()
        said = []
        try:
            mkeuropo.prerounds_single(
                base,
                out,
                cid,
                "FL_PRE6",
                B.cup_pre_table_name({"name": nm}),
                [(master, 16)],
                log=said.append,
                one_match=True,
                region=1,
                confederation=0,
            )
            made = [f for _d, _s, fs in os.walk(out) for f in fs]
        finally:
            shutil.rmtree(out, ignore_errors=True)
        ok(
            "%s: the round's competition is made on the game's tables (16 one-match ties)"
            % nm,
            "Competition.bin" in made
            and "CompetitionRegulation.bin" in made
            and any("16 ties" in x for x in said),
        )
else:
    print("skip - no pesdb folder: the helper competition is not made")

# --- the two Club World Cups (25/11/2026): the home 32-team cup is a `ccup` line of its own,
#     so the game's annual competition is not reshaped by a `cwcaccess` line.
import shutil
import tempfile
import build_world_combined as CB

tmp = tempfile.mkdtemp()
try:
    world = os.path.join(tmp, "fl26world.txt")
    with open(world, "w", encoding="utf-8", newline="") as f:
        f.write(
            "FORMAT 1\r\nworld _FL26SouthAmerica\r\n"
            "cwcaccess 1 " + ",".join("%d:1" % (301 + i) for i in range(32)) + "\r\n"
            "cupdraw 1\r\n"
        )
    CB.wire_home_cwc(
        tmp,
        {"cwc_access": [[301 + i, 1] for i in range(32)], "cwc_cycle": 1},
    )
    text = open(world, encoding="utf-8", newline="").read()
    lines = text.splitlines()
    cups = [l for l in lines if l.startswith("ccup %d " % CB.HOME_CWC_REG)]
    cycles = [l for l in lines if l.startswith("xline fl26_swiss_ccup_cycle ")]
    ok(
        "the home Club World Cup is a separate 32-place ccup with its own four-year cycle",
        len(cups) == 1
        and "ko=%d" % CB.HOME_CWC_KO in cups[0]
        and "groups=8" in cups[0]
        and "name=FIFA Club World Cup" in cups[0]
        and len(__import__("re").findall(r"\d+:\d+", cups[0])) == 32
        and len(cycles) == 1
        and cycles[0].split()[-1] == "1",
    )
    ok(
        "the world no longer reshapes the native annual competition",
        not [l for l in lines if l.startswith("cwcaccess ")],
    )
    CB.wire_icc(
        tmp,
        {
            "cup_ids": {
                "ccup:FL_CAFCL": {"reg": 279, "ko": 280},
                "ccup:FL_CONCACAF": {"reg": 281, "ko": 281},
            },
            "leagues": [{"name": "OFC Pro League", "rid": 1678}],
        },
    )
    icc = [
        l
        for l in open(world, encoding="utf-8", newline="").read().splitlines()
        if l.startswith("sline fl26_swiss_icc ")
    ]
    v = [int(x) for x in icc[0].split()[2:]] if icc else []
    ok(
        "the native Intercontinental Cup is a five-match driver on regulation 1",
        len(icc) == 1
        and v == [1, 2026, 16, 1678, 280, 10, 281, 4, 238, 262, 343, 346, 350],
    )
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# --- New Zealand's full pyramid and the real OFC Pro League (25/11/2026).
merged = {
    "leagues": [
        {
            "name": "NRFL Northern League",
            "country": "New Zealand",
            "clubs": 12,
            "season": "calendar",
        },
        {
            "name": "Central League",
            "country": "New Zealand",
            "clubs": 10,
            "season": "calendar",
        },
    ]
}
CB.add_new_zealand_pyramid(merged)
name = {L["name"]: L for L in merged["leagues"]}
ok(
    "Northern, Central and Southern feed a 12-club National League",
    name[CB.NZ_NATIONAL_NAME]["clubs"] == 12
    and name[CB.NZ_NATIONAL_NAME]["relegate"] == 9
    and all(
        name[league]["above"] == CB.NZ_NATIONAL_NAME
        and name[league]["exchange"] == places
        and "season" not in name[league]
        for league, places in (
            ("NRFL Northern League", 4),
            ("Central League", 3),
            (CB.NZ_SOUTHERN_NAME, 2),
        )
    ),
)
CB.add_ofc_pro_league(merged)
pro = next(L for L in merged["leagues"] if L["name"] == "OFC Pro League")
ok(
    "the OFC Pro League is the only pan-Oceanian club league, with twelve real clubs",
    pro["clubs"] == 12
    and "Bula FC" in pro["club_names"]
    and "South Island United" in pro["club_names"]
    and not any(L["name"] == "OFC League" for L in merged["leagues"]),
)
pyramids = {
    "leagues": [
        {"name": name, "country": "", "clubs": 0, "above": None, "exchange": 0}
        for name, _c, _n, _a, _e, _r in CB.GIGA_REAL_PYRAMIDS
    ]
}
CB.enforce_giga_real_pyramids(pyramids)
giga = {L["name"]: L for L in pyramids["leagues"]}
ok(
    "GigaPack keeps the real Netherlands and Turkey pyramids in Master League",
    len(giga) == 8
    and giga["Eerste Divisie"]["clubs"] == 20
    and giga["Eerste Divisie"]["above"] == 21
    and giga["Tweede Divisie"]["above"] == "Eerste Divisie"
    and giga["TFF 1. Lig"]["above"] == 118
    and giga["TFF 3. Lig 1. Grup"]["above"] == "TFF 2. Lig K\u0131rm\u0131z\u0131 Grup"
    and all(L["country"] in ("Netherlands", "Turkey") for L in giga.values()),
)
five = {
    "leagues": [
        {
            "name": name,
            "country": country,
            "clubs": clubs,
            "above": above,
            "exchange": exchange,
        }
        for name, country, clubs, above, exchange in (
            ("Challenger Pro League", "Belgium", 15, 155, 2),
            ("Nationale 1 VV", "Belgium", 14, "Challenger Pro League", 1),
            ("Nationale 1 ACFF", "Belgium", 9, "Challenger Pro League", 1),
            ("Eerste Divisie", "Netherlands", 20, 21, 3),
            ("Tweede Divisie", "Netherlands", 18, "Eerste Divisie", 2),
        )
    ]
}
CB.build_five_level_pyramids(five)
low = {L["name"]: L for L in five["leagues"]}
rows = CB.BELGIAN_LOWER + CB.DUTCH_LOWER
ok(
    "Belgium and the Netherlands have five real levels, 13 new lower leagues",
    len(five["leagues"]) == 18
    and all(
        low[name]["clubs"] == clubs
        and low[name]["above"] == above
        and low[name]["exchange"] == 1
        and low[name]["club_names"] == list(club_names)
        and len(low[name]["club_names"]) == clubs
        for name, clubs, above, _exchange, _relegate, club_names in rows
    ),
)
ok(
    "each group's promotion places match the division above it",
    low["Challenger Pro League"]["relegate"] == 2
    and low["Nationale 1 VV"]["relegate"] == 2
    and low["Nationale 1 ACFF"]["relegate"] == 1
    and low["Belgian Division 2 VV A"]["relegate"] == 1
    and low["Belgian Division 2 VV B"]["relegate"] == 1
    and low["Belgian Division 2 ACFF"]["relegate"] == 2
    and low["Tweede Divisie"]["relegate"] == 2
    and low["Derde Divisie A"]["relegate"] == 2
    and low["Derde Divisie B"]["relegate"] == 2
    and not any(
        "Select XI" in n
        for _name, _clubs, _above, _exchange, _relegate, club_names in rows
        for n in club_names
    ),
)
import add_national_groups as NG

ok(
    "Oceania is the eleven OFC FIFA nations only; the two island non-FIFA teams stay out",
    len(NG.OFC_FIDS) == 11
    and len(set(NG.OFC_FIDS)) == 11
    and all(161 <= f <= 172 for f in NG.OFC_FIDS)
    and 162 not in NG.OFC_FIDS  # Australia is AFC in FL27
    and sum(1 for _n, _f, g in NG.NATIONS if g == 6) == 0
    and {name for name, fid, g in NG.NATIONS if fid in (248, 249)}
    == {
        "WALLIS AND FUTUNA",
        "NIUE",
    }
    and all(g == 7 for _n, fid, g in NG.NATIONS if fid in (248, 249)),
)
ok(
    "No-FIFA (11: the two islands and Monaco) and CONIFA (42) keep their own groups",
    sum(1 for _n, _f, g in NG.NATIONS if g == 7) == 11
    and sum(1 for _n, _f, g in NG.NATIONS if g == 8) == 42
    and ("MONACO", 250) in {(n, f) for n, f, g in NG.NATIONS if g == 7}
    and {g: (s, c, r) for g, (_n, s, c, _reg, r) in NG.GROUPS.items()}[6]
    == (850, 1294, 250),
)
ok(
    "the ten new CONIFA nations use the free ids and need no extra Country.bin row",
    NG.ROWLESS_FIDS == {35, 252, 253, 254, 255, 256, 257, 258, 259, 260}
    and {fid for _n, fid, g in NG.NATIONS if fid in NG.ROWLESS_FIDS} == NG.ROWLESS_FIDS
    and all(g == 8 for _n, fid, g in NG.NATIONS if fid in NG.ROWLESS_FIDS)
    and len(NG.NATIONS) == 53
    and len({fid for _n, fid, _g in NG.NATIONS}) == 53,
)
print("test_ccup_pre: ok (%d)" % N)
