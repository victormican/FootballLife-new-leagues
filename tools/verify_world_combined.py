"""Offline verification and headroom report for the GigaPack combined world.

python tools/verify_world_combined.py [path/to/fl26world.txt]
"""

import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bigjson
import cidwide
import state_flags as SF

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(
    ROOT,
    "out",
    "world-combined",
    "SiderAddons",
    "livecpk",
    "_FL26SouthAmerica",
    "fl26world.txt",
)
CUR = os.path.join(
    ROOT,
    "out",
    "world-south-america-arg",
    "SiderAddons",
    "livecpk",
    "_FL26SouthAmerica",
    "fl26world.txt",
)
PLAN = os.path.join(ROOT, "out", "world-combined", "leaguebuilder-plan.json")
GIGA_PLAN = os.environ.get("FL26_GIGA_PLAN") or os.path.join(
    os.environ.get("TEMP", r"C:\Users\viarm\AppData\Local\Temp"),
    "opencode",
    "gigapack",
    "SiderAddons",
    "livecpk",
    "_FL26Megapack",
    "leaguebuilder-plan.json",
)
FIELDS = re.compile(r"(\w+)=([^\s]+)")


def leagues_of(path):
    rows = []
    for line in open(path, encoding="utf-8-sig", errors="replace").read().splitlines():
        if line.startswith("league ") and " name=" in line:
            row = dict(FIELDS.findall(line))
            row["name"] = line.split(" name=", 1)[1].strip()
            rows.append(row)
    return rows


def caps_of(path):
    caps = {}
    for line in open(path, encoding="utf-8-sig", errors="replace").read().splitlines():
        if line.startswith("game "):
            caps = dict(FIELDS.findall(line))
    return caps


def nations_of(path):
    """(national team ids, their Country.bin ids, player ids) of the staged world."""
    import pesdb
    import playeredit as E

    db = os.path.join(os.path.dirname(path), "common", "etc", "pesdb")
    team = pesdb.wesys_unpack(open(os.path.join(db, "Team.bin"), "rb").read())
    player = pesdb.wesys_unpack(open(os.path.join(db, "Player.bin"), "rb").read())
    nat = [
        (
            int.from_bytes(team[o + 8 : o + 12], "little"),
            (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF,
        )
        for o in range(0, len(team), 1532)
        if team[o + 0x53] & 0x80
    ]
    pids = [
        int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little")
        for o in range(0, len(player), E.P_REC)
    ]
    return nat, pids


def national_squads_of(path):
    """(tid, fid, players, keepers) for every national team in the staged world."""
    import pesdb
    import playeredit as E

    db = os.path.join(os.path.dirname(path), "common", "etc", "pesdb")
    player = pesdb.wesys_unpack(open(os.path.join(db, "Player.bin"), "rb").read())
    assign = pesdb.wesys_unpack(
        open(os.path.join(db, "PlayerAssignment.bin"), "rb").read()
    )
    offsets = {
        int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little"): o
        for o in range(0, len(player), E.P_REC)
    }
    by_team = {}
    for i in range(0, len(assign), 16):
        tid = int.from_bytes(assign[i + 8 : i + 12], "little")
        by_team.setdefault(tid, []).append(
            int.from_bytes(assign[i + 4 : i + 8], "little")
        )
    result = []
    for tid, fid in nations_of(path)[0]:
        rows = by_team.get(tid, [])
        keepers = sum(
            E.getf(player[offsets[pid] : offsets[pid] + E.P_REC], "Registered Position")
            == 0
            for pid in rows
            if pid in offsets
        )
        result.append((tid, fid, len(rows), keepers))
    return result


def conf_of(path):
    """(confgroups fields, confsub slots, confsubnames rows) of the world file."""
    fields, subs, folds = {}, {}, []
    for line in open(path, encoding="utf-8-sig", errors="replace").read().splitlines():
        if line.startswith("confgroups "):
            fields = dict(FIELDS.findall(line))
        elif line.startswith("confsub slots="):
            for a, b in re.findall(r"(\d+):(\d+)", line):
                subs[int(a)] = int(b)
        elif line.startswith("confsubnames "):
            for part in line.split(" ", 1)[1].split("|"):
                bits = part.split(":", 3)
                if len(bits) == 4:
                    folds.append(tuple([int(x) for x in bits[:3]] + [bits[3]]))
    return fields, subs, folds


def pairs_of(fields, key):
    return {int(a): int(b) for a, b in re.findall(r"(\d+):(\d+)", fields.get(key, ""))}


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    if not os.path.exists(path):
        raise SystemExit("missing world file: " + path)
    rows = leagues_of(path)
    cur = leagues_of(CUR)
    caps = caps_of(path)
    import build_world_combined as BC

    cur_names = {BC.norm(r["name"]) for r in cur}
    folded = {BC.norm(r["name"]) for r in rows}
    aliases = {
        BC.norm(target): BC.norm(giga_name)
        for giga_name, target in BC.VARIANTS.items()
        if target
    }
    aliases[BC.norm("Primera C")] = BC.norm("Primera C (Argentina)")
    for _old, _new in BC.SPAIN_SHORT.items():
        aliases[BC.norm(_old)] = BC.norm(_new)  # renamed, not lost
    names = [r["name"].strip().lower() for r in rows]
    cids = [int(r["cid"]) for r in rows]
    slots = [int(r["slot"]) for r in rows]
    rids = [
        int(r.split()[1])
        for r in open(path, encoding="utf-8-sig", errors="replace")
        if r.startswith("league ")
    ]

    regional = [
        r
        for r in rows
        if r.get("country") == "144" and r["name"].lower().startswith("regional ")
    ]
    europe = [
        r for r in rows if int(r.get("country", 0)) in (204, 208, 210, 215, 228, 236)
    ]
    dup_names = [n for n, k in collections.Counter(names).items() if k > 1]
    dup_cids = [c for c, k in collections.Counter(cids).items() if k > 1]
    dup_slots = [s for s, k in collections.Counter(slots).items() if k > 1]
    missing = sorted(
        n for n in cur_names if n not in folded and aliases.get(n, n) not in folded
    )
    print("world file:", path)
    print(
        "leagues:",
        len(rows),
        "of which from the current world:",
        len(cur) - len(missing),
    )
    print("unique names:", len(set(names)), "duplicates:", dup_names[:5])
    print(
        "cids:",
        min(cids),
        max(cids),
        "unique:",
        len(set(cids)),
        "duplicates:",
        dup_cids[:5],
    )
    print("rids:", min(rids), max(rids), "unique:", len(set(rids)))
    print(
        "slots:",
        min(slots),
        max(slots),
        "unique:",
        len(set(slots)),
        "duplicates:",
        dup_slots[:5],
    )
    print("current-world leagues missing:", len(missing), missing[:5])
    print("Argentina regional zones:", len(regional), "European leagues:", len(europe))
    for term in (
        "Major League Soccer",
        "Brasileirão Série A",
        "Brasileirão Série B",
        "Liga BetPlay",
        "Liga de Primera",
    ):
        hits = [r["name"] for r in rows if term.lower() in r["name"].lower()]
        print("  %-22s %d %s" % (term, len(hits), hits[:3]))
    print("caps:", caps)
    plan = bigjson.load_path(PLAN)
    giga = bigjson.load_path(GIGA_PLAN)
    names_of = lambda xs: {str(c.get("name")).strip().lower() for c in xs or []}
    for key in ("ccups", "home_cups", "game_supers"):
        have = names_of(plan.get(key))
        want = names_of(giga.get(key))
        cup_missing = sorted(want - have)
        print(
            "cups in plan %-11s %3d, GigaPack missing: %d %s"
            % (key, len(have), len(cup_missing), cup_missing[:5])
        )
        assert not cup_missing, "GigaPack cups were lost from " + key
    print(
        "leagues with a national cup / league cup:",
        sum(
            1
            for L in plan.get("leagues") or []
            if L.get("own_cup") or L.get("league_cup")
        ),
    )
    ccup_by_number = {c.get("number"): c for c in plan.get("ccups") or []}
    champions = ccup_by_number.get(13)
    assert champions is not None and "Champions Cup" in str(champions.get("name")), (
        "CONCACAF Champions Cup is missing"
    )
    ties = len(((champions.get("pre") or {}).get("ties")) or [])
    assert champions.get("groups") == 0 and len(champions.get("entry") or []) == 16
    assert ties == 11, "Champions Cup: expected 11 first-round ties, got %d" % ties
    assert (champions.get("pre") or {}).get("two_leg") == 1, (
        "Champions Cup first round must be two-legged"
    )
    print(
        "Champions Cup: %d clubs (%d direct + %d two-leg ties)"
        % (16 - ties + ties * 2, 16 - ties, ties)
    )

    cwc = plan.get("cwc_access") or []
    assert len(cwc) == 32 and len({tuple(p) for p in cwc}) == 32, (
        "Club World Cup needs 32 unique league places"
    )
    assert plan.get("cwc_cycle") in (0, 1, 2, 3), (
        "Club World Cup needs a four-year cycle"
    )
    # The home competition: its own ids, next to the native annual one. Keep these in sync
    # with tools/build_world_combined.py.
    home_cid, home_reg, home_ko = 900, 850, 851
    home_regs = {home_reg, home_ko} | {home_reg + 1024 * (g + 1) for g in range(8)}
    world_text = open(path, encoding="utf-8-sig", errors="replace").read()
    world_lines = world_text.splitlines()
    assert not [l for l in world_lines if l.startswith("cwcaccess ")], (
        "fl26world.txt still reshapes the native annual Club World Cup"
    )
    home_lines = [l for l in world_lines if l.startswith("ccup %d " % home_reg)]
    assert len(home_lines) == 1, "fl26world.txt has no home Club World Cup ccup line"
    assert "ko=%d" % home_ko in home_lines[0] and "groups=8" in home_lines[0], (
        "home Club World Cup must be eight groups of four with its own knockout"
    )
    assert len(re.findall(r"\d+:\d+", home_lines[0])) == 32, (
        "home Club World Cup ccup line must name 32 places"
    )
    for name in (
        "Concacaf Gold Cup",
        "UEFA Nations League",
        "Concacaf Nations League",
        "ASEAN Cup",
        "OFC Nations Cup",
        "Finalissima",
    ):
        assert [
            l
            for l in world_lines
            if l.startswith("ccup ") and l.endswith(" name=" + name)
        ], "fl26world.txt has no %s" % name
    cycle_lines = [
        l
        for l in world_lines
        if l.startswith("xline fl26_swiss_ccup_cycle %d " % home_ko)
    ]
    assert len(cycle_lines) == 1 and cycle_lines[0].split()[-1] == str(
        plan.get("cwc_cycle")
    ), "fl26world.txt has no four-year cycle for the home Club World Cup"
    for key, value in (plan.get("cup_ids") or {}).items():
        used = {v for f, v in value.items() if f != "cid" and isinstance(v, int)}
        assert not used & home_regs, (
            "%s took a home Club World Cup regulation id: %s"
            % (
                key,
                sorted(used & home_regs),
            )
        )
    print(
        "Home Club World Cup: %d places, cycle %s, reg %d / ko %d"
        % (len(cwc), plan.get("cwc_cycle"), home_reg, home_ko)
    )

    import mkleague as M

    db = os.path.join(os.path.dirname(path), "common", "etc", "pesdb")
    regs = M.load(db, "CompetitionRegulation.bin")
    reg_ids = {
        int.from_bytes(regs[i + M.R_ID : i + M.R_ID + 2], "little")
        for i in range(0, len(regs), M.REG)
    }
    assert home_regs <= reg_ids, (
        "home Club World Cup group replicas or knockout are missing from CompetitionRegulation.bin"
    )
    comp = M.load(db, "Competition.bin")
    native = [i for i in range(0, len(comp), M.COMP) if M.comp_cid(comp, i) == 1]
    assert len(native) == 1, (
        "the native annual Intercontinental Cup competition is missing"
    )
    home = [i for i in range(0, len(comp), M.COMP) if M.comp_cid(comp, i) == home_cid]
    assert len(home) == 1, "the home Club World Cup has no competition row"
    native_code = comp[native[0] + M.CODE_OFF : native[0] + M.COMP].split(b"\0")[0]
    home_code = comp[home[0] + M.CODE_OFF : home[0] + M.COMP].split(b"\0")[0]
    assert native_code == b"FIFA_INTERCONTINENTAL_CUP", (
        "the annual native competition must be called FIFA Intercontinental Cup, got %r"
        % native_code
    )
    assert home_code == b"FIFA_CLUB_WORLD_CUP", (
        "the 32-club competition must be called FIFA Club World Cup, got %r" % home_code
    )
    native_reg = [r for r in reg_ids if r & 0x3FF == 1 and r < 1024]
    assert 1 in native_reg, (
        "the native annual Intercontinental Cup regulation 1 is missing"
    )
    home_reg_rows = {
        M.reg_cid(regs, i)
        for i in range(0, len(regs), M.REG)
        if int.from_bytes(regs[i + M.R_ID : i + M.R_ID + 2], "little") in home_regs
    }
    assert home_reg_rows == {home_cid}, (
        "home Club World Cup regulations point at other competitions: %s"
        % sorted(home_reg_rows)
    )
    print(
        "Two Club World Cups: native competition 1 (reg 1, annual) + home competition %d "
        "(8 replicas + ko %d, every 4 years)" % (home_cid, home_ko)
    )

    icc_lines = [l for l in world_lines if l.startswith("sline fl26_swiss_icc ")]
    assert len(icc_lines) == 1, (
        "fl26world.txt has no native Intercontinental Cup driver line"
    )
    icc = [int(x) for x in icc_lines[0].split()[2:]]
    assert len(icc) == 13 and icc[0] == 1, (
        "the Intercontinental driver wants reg, rotation, six sources and five days"
    )
    assert icc[8:13] == [238, 262, 343, 346, 350], (
        "the Intercontinental Cup must be played on 26 Aug, 19 Sep, 9 Dec, 12 Dec, 16 Dec"
    )
    assert icc[1] == 2026 and icc[2] == 16 and icc[5] == 10 and icc[7] == 4, (
        "the Intercontinental Cup sources or AFC/CAF rotation are wrong"
    )
    for name in ("fl26swiss.dll", "fl26swiss.wide.dll"):
        dll = os.path.join(ROOT, "tools", "native", name)
        assert b"fl26_swiss_icc" in open(dll, "rb").read(), (
            "%s has no fl26_swiss_icc export" % name
        )
    print(
        "Native Intercontinental Cup: 6 champions, 5 matches, AFC/CAF rotation from 2026"
    )

    for number, name, groups, places in (
        (20, "CFU Club Shield", 0, 8),
        (21, "Leagues Cup", 8, 32),
        (22, "Caribbean Cup", 4, 16),
        (23, "Central American Cup", 4, 16),
    ):
        c = ccup_by_number.get(number)
        assert c is not None and name.lower() in str(c.get("name")).lower(), (
            "%s is missing" % name
        )
        assert c.get("groups") == groups and len(c.get("entry") or []) >= places, (
            "%s: expected %d groups and %d places, got %s and %d"
            % (name, groups, places, c.get("groups"), len(c.get("entry") or []))
        )
    assert not any(L.get("name") == "OFC League" for L in plan.get("leagues") or []), (
        "OFC League duplicates the OFC Pro League and must not exist"
    )
    pro = [L for L in plan.get("leagues") or [] if L.get("name") == "OFC Pro League"]
    assert len(pro) == 1 and pro[0].get("slot") != 123 and pro[0].get("clubs") == 12, (
        "OFC Pro League (12 clubs) is missing from Master League / Select Team"
    )
    print(
        "OFC Pro League: %d clubs, Select Team slot %s"
        % (pro[0]["clubs"], pro[0]["slot"])
    )

    by_name = {L.get("name"): L for L in plan.get("leagues") or []}
    argentina = [L for L in plan.get("leagues") or [] if L.get("country") == 144]
    assert len(argentina) == 89, (
        "Argentina must be 89 leagues (3 kept from GigaPack + 86 from PR171), got %d"
        % len(argentina)
    )
    for kept_name, kept_clubs in (
        ("Primera Nacional Zona A", 18),
        ("Primera Nacional Zona B", 18),
        ("Primera B Metropolitana", 22),
    ):
        kept = by_name.get(kept_name) or {}
        assert kept.get("country") == 144 and kept.get("clubs") == kept_clubs, (
            "GigaPack's Argentine league %s must be kept with its %d clubs and ids"
            % (kept_name, kept_clubs)
        )
    assert by_name.get("Primera C") is None, (
        "GigaPack's Colombian 'Primera C' must be folded into the 27 groups"
    )
    assert (by_name.get("Primera C (Argentina)") or {}).get("country") == 144, (
        "Argentina PR171's 'Primera C' must be renamed, not removed"
    )
    especial = by_name.get("Primera C Especial") or {}
    assert especial.get("country") == 148 and especial.get("clubs") == 30, (
        "GigaPack's 'Primera C Especial' must stay exactly as shipped"
    )
    grupos_c = [
        L
        for L in plan.get("leagues") or []
        if L.get("country") == 148 and re.fullmatch(r"Primera C \d\d", L["name"])
    ]
    assert len(grupos_c) == 27, (
        "Colombia must keep its 27 Primera C groups, got %d" % len(grupos_c)
    )
    clubes_c = [n for L in grupos_c for n in (L.get("club_names") or [])]
    assert len(clubes_c) == 221, (
        "The 27 Primera C groups must hold 219 clubs + GigaPack's 2 extra, got %d"
        % len(clubes_c)
    )
    giga_ids = {
        71924,
        71925,
        71926,
        75059,
        75062,
        75063,
        75064,
        75065,
        75066,
        75069,
        75070,
        75071,
        75073,
        75074,
        75076,
        75077,
        75078,
        75079,
        75080,
    }
    world_ids = set()
    for L in grupos_c:
        entries = L.get("game_clubs") or []
        if isinstance(entries, dict):
            entries = entries.values()
        for e in entries:
            if isinstance(e, dict) and e.get("id") is not None:
                world_ids.add(int(e["id"]))
    assert giga_ids <= world_ids, (
        "GigaPack's 19 Primera C ids must stay in the groups, missing %s"
        % sorted(giga_ids - world_ids)
    )
    for needed in ("uniaut", "universitario", "girardot"):
        assert any(needed in str(n).lower() for n in clubes_c), (
            "%s must be one of the 221 Primera C clubs" % needed
        )
    import build_world_combined as CWC

    spain_names = {
        L["name"] for L in plan.get("leagues") or [] if L.get("country") == 236
    }
    for old, new in CWC.SPAIN_SHORT.items():
        assert old not in spain_names, "old Spanish name still in the world: " + old
        assert new in spain_names, "short Spanish name missing: " + new
    print(
        "Spanish groups: %d leagues, all %d short names present"
        % (len(spain_names), len(set(CWC.SPAIN_SHORT.values())))
    )
    national = by_name.get("New Zealand National League")
    assert national is not None and national.get("slot") != 123, (
        "New Zealand National League is missing from Master League / Select Team"
    )
    assert national.get("clubs") == 12 and national.get("relegate") == 9, (
        "New Zealand National League must be 12 clubs with nine places for the regions"
    )
    for lower, places in (
        ("NRFL Northern League", 4),
        ("Central League", 3),
        ("Southern League", 2),
    ):
        L = by_name.get(lower)
        assert L is not None and L.get("slot") != 123, (
            "%s is missing from Master League / Select Team" % lower
        )
        assert L.get("above") == national["rid"] and L.get("exchange") == places, (
            "%s must send %d clubs to the National League (above=%s, exchange=%s)"
            % (lower, places, L.get("above"), L.get("exchange"))
        )
    print(
        "New Zealand pyramid: National %d (slot %s) <- Northern 4 + Central 3 + Southern 2"
        % (national["clubs"], national["slot"])
    )

    def lower_division(name, clubs, above_name, exchange, relegate=None):
        L = by_name.get(name)
        assert L is not None and L.get("slot") != 123, (
            "%s is missing from Master League / Select Team" % name
        )
        assert L.get("clubs") == clubs, "%s must have %d clubs, has %s" % (
            name,
            clubs,
            L.get("clubs"),
        )
        if above_name is not None:
            expected = (
                above_name
                if isinstance(above_name, int)
                else by_name[above_name]["rid"]
            )
            assert L.get("above") == expected, "%s must feed %s" % (
                name,
                above_name,
            )
        assert L.get("exchange") == exchange, "%s must send %d clubs up" % (
            name,
            exchange,
        )
        if relegate is not None:
            assert L.get("relegate") == relegate, (
                "%s must send %d clubs down, has %s"
                % (name, relegate, L.get("relegate"))
            )
        return L

    lower_division("Eerste Divisie", 20, None, 3)
    lower_division("Tweede Divisie", 18, "Eerste Divisie", 2, 2)
    lower_division("Derde Divisie A", 18, "Tweede Divisie", 1, 2)
    lower_division("Derde Divisie B", 18, "Tweede Divisie", 1, 2)
    for name in ("Vierde Divisie A", "Vierde Divisie B"):
        lower_division(name, 16, "Derde Divisie A", 1)
    for name in ("Vierde Divisie C", "Vierde Divisie D"):
        lower_division(name, 16, "Derde Divisie B", 1)

    lower_division("Challenger Pro League", 15, 155, 2, 2)
    lower_division("Nationale 1 VV", 14, "Challenger Pro League", 1, 2)
    lower_division("Nationale 1 ACFF", 9, "Challenger Pro League", 1, 1)
    for name, down in (
        ("Belgian Division 2 VV A", 1),
        ("Belgian Division 2 VV B", 1),
        ("Belgian Division 2 ACFF", 2),
    ):
        upper = "Nationale 1 VV" if "ACFF" not in name else "Nationale 1 ACFF"
        lower_division(name, 16, upper, 1, down)
    for name, upper in (
        ("Belgian Division 3 VV A", "Belgian Division 2 VV A"),
        ("Belgian Division 3 VV B", "Belgian Division 2 VV B"),
        ("Belgian Division 3 ACFF A", "Belgian Division 2 ACFF"),
        ("Belgian Division 3 ACFF B", "Belgian Division 2 ACFF"),
    ):
        lower_division(name, 16, upper, 1)

    # The top division is a game-native league, so it is not a plan row: check its
    # Select Team slot is filed as LEVEL 1 instead of asking the plan for tier 1.
    text = open(path, encoding="utf-8-sig").read()
    m = re.search(r"^confsub slots=(.*)$", text, re.M)
    native_slots = (
        {int(p.split(":")[0]) for p in m.group(1).split(",") if ":" in p}
        if m
        else set()
    )
    for fid, slot in ((197, 88), (224, 10)):
        tiers = {
            int(L["tier"])
            for L in plan.get("leagues") or []
            if L.get("country") == fid and str(L.get("tier", "")).isdigit()
        }
        assert {2, 3, 4, 5} <= tiers and slot in native_slots, (
            "country %d needs LEVEL 1 (slot %d) plus plan tiers 2..5, has %s"
            % (fid, slot, sorted(tiers))
        )
    lower_division("TFF 1. Lig", 20, None, 3)
    lower_division("TFF 2. Lig Beyaz Grup", 18, "TFF 1. Lig", 2)
    lower_division("TFF 2. Lig K\u0131rm\u0131z\u0131 Grup", 17, "TFF 1. Lig", 2)
    lower_division(
        "TFF 3. Lig 1. Grup", 18, "TFF 2. Lig K\u0131rm\u0131z\u0131 Grup", 2
    )
    lower_division("TFF 3. Lig 2. Grup", 18, "TFF 2. Lig Beyaz Grup", 2)
    lower_division("TFF 3. Lig 3. Grup", 18, "TFF 2. Lig Beyaz Grup", 2)
    print(
        "Five-level pyramids: Belgium Challenger -> Nationale 1 (2 groups) -> "
        "Division 2 (3) -> Division 3 (4); Netherlands Eerste -> Tweede -> "
        "Derde (2) -> Vierde (4); Turkey: 1. Lig 20 -> Beyaz 18 + Kirmizi 17 -> "
        "three 3. Lig groups of 18 (all in Master League)"
    )

    nat, pids = nations_of(path)
    assert pids == sorted(pids) and len(pids) == len(set(pids)), (
        "Player.bin must be in id order with unique ids (the game's binary search by id)"
    )
    squads = national_squads_of(path)
    bad = [s for s in squads if s[2] != 26 or s[3] != 3]
    assert not bad, (
        "every national team must have 26 players and 3 keepers: %s" % bad[:8]
    )
    print(
        "national teams:",
        len(nat),
        "countries:",
        len(set(f for _t, f in nat)),
        "players:",
        len(pids),
        "unique:",
        len(set(pids)),
        "squads:",
        "26 / 3 GK each",
    )
    assert len(set(f for _t, f in nat)) == 265, (
        "213 game nations plus Oceania, No-FIFA and CONIFA are required"
    )
    assert len(set(t for t, _f in nat)) == len(nat), "duplicate national team ids"
    assert len(set(pids)) == len(pids), "duplicate player ids"

    import add_national_groups as NG
    import pesdb

    cty = pesdb.wesys_unpack(open(os.path.join(db, "Country.bin"), "rb").read())
    assert len(cty) // 1420 == 255, (
        "Country.bin must stay at 255 rows (256 crashes the game): %d"
        % (len(cty) // 1420)
    )
    cids = [
        (int.from_bytes(cty[o : o + 4], "little") >> 10) & 0x1FF
        for o in range(0, len(cty), 1420)
    ]
    assert len(set(cids)) == 255, "duplicate country ids in Country.bin"
    by_fid = {f: t for t, f in nat}
    flags = os.path.join(os.path.dirname(path), "common", "render", "symbol", "flag")
    for name, fid, _group in NG.NATIONS:
        assert fid in by_fid, "%s has no national team" % name
        if fid in NG.ROWLESS_FIDS:
            assert fid not in cids, "%s must not add a Country.bin row" % name
        else:
            assert fid in cids, "%s has no Country.bin row" % name
        for suffix in ("", "_l", "_ll"):
            assert os.path.isfile(
                os.path.join(flags, "flag_%03d%s.png" % (fid, suffix))
            ), "%s has no flag texture for id %d" % (name, fid)
        assert os.path.isfile(os.path.join(flags, "e_%06d_r.png" % by_fid[fid])), (
            "%s has no national-team emblem" % name
        )
    import fix_national_teams as FNT

    import playeredit as E

    canonical = FNT.canonical_names()
    world_dir = os.path.dirname(path)
    _team_path, team_rows, nrows = FNT.national_rows(world_dir)
    localized_teams, localized_countries = FNT.localized_team_sources()
    localized_checked = 0
    seen_names = set()
    for o, fid, tid in nrows:
        nm = (
            team_rows[o + E.T_NAME : o + E.T_NAME + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
        seen_names.add(nm)
        original = localized_teams.get(fid)
        if original is not None:
            for start, end in ((0x9E, 0x170), (0x1B6, 0x372), (0x375, 0x5B6)):
                assert team_rows[o + start : o + end] == original[start:end], (
                    "national team %d has damaged localized names at %#x" % (tid, start)
                )
            localized_checked += 1
        elif fid in localized_countries:
            country = localized_countries[fid]
            for off, country_off in (
                (0x9E, 148),
                (0x1B6, 358),
                (0x1FC, 428),
                (0x242, 498),
                (0x32C, 638),
                (0x44E, 218),
            ):
                expected_text = (
                    country[country_off : country_off + 70]
                    .split(b"\0")[0]
                    .decode("utf-8")
                )
                if expected_text.isupper():
                    expected_text = FNT.title_case(expected_text)
                expected = pesdb.game_text(expected_text).encode("utf-8")
                actual = team_rows[o + off : o + off + 70].split(b"\0")[0]
                assert not expected or actual == expected, (
                    "national team %d has wrong localized name at %#x" % (tid, off)
                )
            localized_checked += 1
        else:
            for off in (0x9E, 0x1B6, 0x1FC, 0x242, 0x32C, 0x44E):
                actual = team_rows[o + off : o + off + 70].split(b"\0")[0]
                assert actual == nm.encode("utf-8"), (
                    "national team %d retains a cloned name at %#x" % (tid, off)
                )
        want = canonical.get(fid)
        assert want and nm == want, (
            "national team %d is called %r, Country.bin calls it %r" % (tid, nm, want)
        )
        abbr = team_rows[o + FNT.T_ABBR : o + FNT.T_ABBR + FNT.T_ABBR_LEN].decode(
            "ascii", "replace"
        )
        assert len(abbr) == 3 and abbr.isalpha() and abbr.isupper(), (
            "national team %d (%s) has no three-letter code: %r" % (tid, nm, abbr)
        )
        giga_abbr = FNT.giga_teams().get(fid, ("", ""))[1]
        assert not giga_abbr or abbr == giga_abbr, (
            "national team %d (%s) code is %s, GigaPack says %s"
            % (tid, nm, abbr, giga_abbr)
        )
        for suffix in ("", "_l", "_ll"):
            assert os.path.isfile(
                os.path.join(flags, "flag_%03d%s.png" % (fid, suffix))
            ), "country %d has no flag texture" % fid
        assert os.path.isfile(os.path.join(flags, "e_%06d_r.png" % tid)), (
            "national team %d has no emblem" % tid
        )
    legacy = sorted(seen_names & FNT.LEGACY_NAMES)
    print(
        "national team localized records checked against base: %d" % localized_checked
    )
    assert not legacy, "national teams still use old names: %s" % ", ".join(legacy)
    print(
        "country flags: 255 rows, 255 ids, %d/%d national flags, emblems and names aligned; no legacy names"
        % (len(nat), len(nat))
    )

    import mkflags
    import pesdb

    cpath = os.path.join(world_dir, "common", "etc", "pesdb", "Country.bin")
    cty = pesdb.wesys_unpack(open(cpath, "rb").read())
    base_cty = pesdb.wesys_unpack(
        open(os.path.join(FNT.BASE, "Country.bin"), "rb").read()
    )
    en_slot = mkflags.COUNTRY_EN
    code_slot = list(mkflags.COUNTRY_NAMES)[8]
    team_abbr = {
        fid: team_rows[o + FNT.T_ABBR : o + FNT.T_ABBR + 3].decode("ascii", "replace")
        for o, fid, _tid in nrows
    }
    base_rows = {}
    for o in range(0, len(base_cty), 1420):
        fid = (int.from_bytes(base_cty[o : o + 4], "little") >> 10) & 0x1FF
        base_rows[fid] = [
            base_cty[o + off : o + off + 70] for off in mkflags.COUNTRY_NAMES
        ]
    checked = preserved = 0
    for o in range(0, len(cty), 1420):
        fid = (int.from_bytes(cty[o : o + 4], "little") >> 10) & 0x1FF
        nm = canonical.get(fid)
        if not nm:
            continue
        en = pesdb.cstr(cty[o + en_slot : o + en_slot + 70])
        assert en == nm, "country %d's English name is %r, wanted %r" % (fid, en, nm)
        code = pesdb.cstr(cty[o + code_slot : o + code_slot + 70])
        assert (
            len(code) == 3 and code.isascii() and code.isalpha() and code.isupper()
        ), "country %d (%s) has no three-letter tag: %r" % (fid, nm, code)
        assert code == team_abbr.get(fid), (
            "country %d's tag is %s, but its national team uses %s"
            % (fid, code, team_abbr.get(fid))
        )
        if fid in base_rows:
            for i, old in enumerate(base_rows[fid]):
                off = list(mkflags.COUNTRY_NAMES)[i]
                if off in (en_slot, code_slot) or not old.strip(b"\0"):
                    continue
                assert cty[o + off : o + off + 70] == old, (
                    "country %d lost its localized name %r" % (fid, pesdb.cstr(old))
                )
                preserved += 1
        checked += 1
    print(
        "country names: %d English slots, three-letter tags, %d localized slots preserved"
        % (checked, preserved)
    )

    import mkleague as M

    ents = M.load(db, "CompetitionEntry.bin")
    entries = {}
    for o in range(0, len(ents), M.ENT):
        cid = M.ent_cid(ents, o)
        if cid in (1294, 1295, 1296):
            tid = int.from_bytes(ents[o + M.E_TEAM : o + M.E_TEAM + 4], "little")
            entries.setdefault(cid, set()).add(tid)
    assert len(entries.get(1294) or ()) == len(NG.OFC_FIDS), (
        "Oceania must hold exactly the 11 OFC FIFA teams, has %d"
        % len(entries.get(1294) or ())
    )
    for fid in NG.OFC_FIDS:
        assert fid in by_fid, "OFC country %d has no national team" % fid
        tid = by_fid[fid]
        assert tid in entries[1294], "OFC country %d is missing from Oceania" % fid
        for suffix in ("", "_l", "_ll"):
            assert os.path.isfile(
                os.path.join(flags, "flag_%03d%s.png" % (fid, suffix))
            ), "OFC country %d has no flag texture for id %d" % (fid, fid)
        assert os.path.isfile(os.path.join(flags, "e_%06d_r.png" % tid)), (
            "OFC country %d has no national-team emblem" % fid
        )
    for group, cid in ((7, 1295), (8, 1296)):
        want = {by_fid[fid] for _name, fid, g in NG.NATIONS if g == group}
        assert entries.get(cid) == want, (
            "national group %d does not hold exactly its %d teams" % (group, len(want))
        )
    assert len(entries.get(1295) or ()) == 11, (
        "No-FIFA must hold all 11 entities, has %d" % len(entries.get(1295) or ())
    )
    assert len(entries.get(1296) or ()) == 42, (
        "CONIFA must hold all 42 entities, has %d" % len(entries.get(1296) or ())
    )
    print(
        "national groups: Oceania 11 (OFC FIFA only), No-FIFA 11, CONIFA 42; "
        "flags and emblems present for all"
    )

    cg, confsub, confnames = conf_of(path)
    cgslots, cgregions = pairs_of(cg, "slots"), pairs_of(cg, "regions")
    cgctry = pairs_of(cg, "countries")
    for slot, group in ((850, 6), (851, 7), (852, 8)):
        assert cgslots.get(slot) == group, (
            "Select Team group of slot %d is %s, expected %d"
            % (slot, cgslots.get(slot), group)
        )
        assert slot not in cgctry, "national group slot %d has a country row" % slot
    for region, group in ((250, 6), (251, 7), (252, 8)):
        assert cgregions.get(region) == group, (
            "Competition Info group of region %d is %s, expected %d"
            % (region, cgregions.get(region), group)
        )
    groups = [
        r for r in rows if r["name"].strip().lower() in ("oceania", "no-fifa", "conifa")
    ]
    assert len(groups) == 3, "the three national-team leagues were not built"
    assert all(g.get("tier") == "0" for g in groups), (
        "Oceania/No-FIFA/CONIFA are national-team groups, not football leagues"
    )
    assert dict((n, f) for n, f, _g in NG.NATIONS)["AYMARA"] == 247, (
        "AYMARA must have its own Country.bin row, not the shared 'Otros' row 260"
    )
    assert len(confnames) > 14, "Level folders were not generated for every country"
    level_folders = {(p, c, n) for _f, p, c, n in confnames}
    for fid in NG.ROWLESS_FIDS:
        assert fid in {f for f, _p, _c, _n in confnames}, (
            "new CONIFA country %d has no Select Team name" % fid
        )
    for fid in (197, 224):
        for tier in range(1, 6):
            assert (0, fid, "LEVEL %d" % tier) in level_folders, (
                "country %d has no LEVEL %d folder in Select Team" % (fid, tier)
            )
    import level_folders as LF0

    for slot, (fid, tier) in LF0.NATIVE_SLOTS.items():
        assert (0, fid, "LEVEL %d" % tier) in level_folders, (
            "native slot %d: country %d has no LEVEL %d folder" % (slot, fid, tier)
        )
        name = next((n for f, _p, _c, n in confnames if f == confsub.get(slot)), "")
        assert name == "LEVEL %d" % tier, (
            "native slot %d (country %d) points to %r, not LEVEL %d"
            % (slot, fid, name, tier)
        )
    import json

    import level_folders as LF

    plan = json.load(open(FNT.PLAN, encoding="utf-8"))
    by_name = {n: f for f, n in canonical.items()}
    for L in plan.get("leagues") or []:
        try:
            tier = int(L.get("tier"))
        except (TypeError, ValueError):
            continue
        if not 1 <= tier <= LF.LEVEL_MAX:
            continue
        c = L.get("country")
        fid = c if isinstance(c, int) else by_name.get(c)
        if fid is None:
            continue
        assert (0, fid, "LEVEL %d" % tier) in level_folders, (
            "country %d has no LEVEL %d folder in Select Team" % (fid, tier)
        )
    folder_by_name = {}
    fold_parent = {}
    for f, p, _c, n in confnames:
        folder_by_name.setdefault(n, f)
        fold_parent[f] = p
    for name in ("Primera C Especial", "Brasileirao Serie C"):
        assert name not in folder_by_name, (
            "%s is a single league: it must not be wrapped in a folder" % name
        )
    for slot, f in confsub.items():
        if f not in fold_parent:
            continue
        name = next((n for ff, _p, _c, n in confnames if ff == f), "")
        if not name.startswith("LEVEL "):
            assert fold_parent[f] != 0, (
                "slot %d is still filed at the country root instead of a LEVEL folder"
                % slot
            )
    colombia = by_name.get("Colombia")
    c_level4 = next(
        (f for f, p, c, n in confnames if (p, c, n) == (0, colombia, "LEVEL 4")), 0
    )
    c_hosts = [f for f, _p, _c, n in confnames if n == "Primera C"]
    c_host = next(
        (
            f
            for f in c_hosts
            if fold_parent.get(f) == c_level4
            and sum(p == f for _f, p, _c, _n in confnames if p) == 27
        ),
        0,
    )
    assert c_host, "Colombia's Primera C groups are not under LEVEL 4"
    brazil = by_name.get("Brazil")
    assert (0, brazil, "LEVEL 4") in level_folders, (
        "Serie D has no LEVEL 4 folder in Select Team"
    )
    level5 = next(
        (f for f, p, c, n in confnames if (p, c, n) == (0, brazil, "LEVEL 5")), 0
    )
    assert level5, "the state leagues have no LEVEL 5 folder in Select Team"
    assert "Brasileirao Serie D" in folder_by_name, "Serie D folder is missing"
    assert "Estatales" in folder_by_name, "the Estatales folder is missing"
    assert "Campeonatos Estaduais" not in folder_by_name, (
        "the old 'Campeonatos Estaduais' folder is still in Select Team"
    )
    estatales = folder_by_name["Estatales"]
    root_of = {f: p for f, p, _c, _n in confnames}
    cid_of_f = {f: c for f, _p, c, _n in confnames}
    assert root_of[estatales] == level5, "Estatales is not under Brazil's LEVEL 5"
    assert cid_of_f[estatales] == SF.BRAZIL_CID, (
        "Estatales does not wear the Brazilian flag"
    )
    serie_d = [
        L
        for L in plan.get("leagues") or []
        if str(L.get("name", "")).startswith("Brasileirao Serie D")
    ]
    states = [L for L in plan.get("leagues") or [] if L.get("state_level") == 1]
    assert len(serie_d) == 16, "Serie D must keep its 16 real groups, got %d" % len(
        serie_d
    )
    assert all(int(L.get("tier", 0)) == 4 for L in serie_d), (
        "every Serie D group must be a fourth-division league"
    )
    assert len(states) == 27, "the 27 Brazilian state federations are not all present"
    by_state = {}
    for L in plan.get("leagues") or []:
        if not L.get("state_level"):
            continue
        assert int(L.get("tier", 0)) >= 5, "%s is not below Serie D" % L.get("name")
        assert 1 <= int(L["state_level"]) <= 4, (
            "%s has no valid state division number" % L.get("name")
        )
        label = str(L.get("name") or "")
        label = re.sub(r"\s+A[234]$", "", label)
        if label.startswith("Campeonato "):
            label = label[len("Campeonato ") :]
        by_state.setdefault(label, []).append(L)
    assert len(by_state) == 27, "the 27 state championships are not all present"
    for label, state_rows in sorted(by_state.items()):
        uf = SF.uf_of_label(label)
        assert uf in SF.STATE_CID, "no state flag for %s" % label
        cid = SF.STATE_CID[uf]
        if len(state_rows) == 1:
            for L in state_rows:
                assert confsub.get(int(L["slot"])) == estatales, (
                    "%s should be shown directly inside Estatales" % L.get("name")
                )
            continue
        champ = folder_by_name.get("Campeonato %s" % label, 0)
        assert champ and root_of[champ] == estatales and cid_of_f[champ] == cid, (
            "%s championship folder is missing or wears the wrong flag" % label
        )
        wanted = set()
        for L in state_rows:
            name = "%s División %d" % (label, int(L["state_level"]))
            folders = [
                f for f, p, c, n in confnames if n == name and p == champ and c == cid
            ]
            assert folders, "%s has no %s folder with its state flag" % (
                L.get("name"),
                name,
            )
            wanted.add(folders[0])
            assert confsub.get(int(L["slot"])) == folders[0], (
                "%s is not filed under its state championship" % L.get("name")
            )
    emblem_dir = os.path.join(
        os.path.dirname(path), "common", "render", "symbol", "emblemLc"
    )
    folder_emblem_cids = [SF.BRAZIL_CID] + [
        SF.STATE_CID[uf] for uf in sorted(SF.STATE_CID)
    ]
    for cid in folder_emblem_cids:
        for suffix in (
            "_l.png",
            "_ll.png",
            "_b_l.png",
            "_b_ll.png",
            "_w_l.png",
            "_w_ll.png",
        ):
            assert os.path.isfile(
                os.path.join(emblem_dir, "emb_%04d%s" % (cid, suffix))
            ), "folder emblem emb_%04d%s is missing" % (cid, suffix)
    assert len(plan.get("folder_emblems") or []) == len(folder_emblem_cids), (
        "the plan does not carry every folder emblem picture"
    )
    for _cid, _name, picture in plan["folder_emblems"]:
        assert os.path.isfile(picture), "folder emblem picture %s is missing" % picture
    serie_names = {
        re.sub(r"[^a-z0-9]", "", n.lower())
        for L in plan.get("leagues") or []
        if L.get("country") in (146, "Brazil")
        and re.match(r"Brasileir[aã]o Seri[eé] [A-D]", str(L.get("name") or ""))
        for n in L.get("club_names") or []
    }
    state_names = {
        re.sub(r"[^a-z0-9]", "", n.lower())
        for L in plan.get("leagues") or []
        if L.get("state_level")
        for n in L.get("club_names") or []
    }
    assert not (serie_names & state_names), (
        "a club is duplicated between Serie A-D and the state leagues: %s"
        % sorted(serie_names & state_names)[:8]
    )
    print(
        "Brazil: Serie D %d groups on level 4, %d federations and %d state divisions "
        "on level 5, no club duplicated with Serie A-D"
        % (
            len(serie_d),
            len(states),
            len([L for L in plan.get("leagues") or [] if L.get("state_level")]),
        )
    )
    fids = {f[0] for f in confnames}
    assert max(fids) < 1024, "folder id past the DLL's NFOLD"
    parents = {f[1] for f in confnames if f[1]}
    assert parents <= fids, "a Level folder has a missing parent"
    assert any(f in parents for f in confsub.values()), (
        "no slot sits in a nested Level folder"
    )
    print(
        "national groups: Oceania/No-FIFA/CONIFA on slots 850/851/852, regions 250/251/252; "
        "Level folders: %d (%d nested slots)"
        % (len(confnames), sum(f in parents for f in confsub.values()))
    )

    cid_limit = cidwide.CID_LIMIT - 1
    slot_limit = 949
    reg_base = 2000
    print(
        "HEADROOM competition ids: %d free of 130..%d"
        % (cid_limit - max(cids), cid_limit)
    )
    print(
        "HEADROOM Select Team slots: %d free of 0..%d"
        % (slot_limit - max(slots), slot_limit)
    )
    print(
        "HEADROOM regulation ids: base %d free of max %d in 1..%d; wide band 1024..65535"
        % (reg_base - max(rids) - 1, max(rids), reg_base - 1)
    )
    for key, limit in (
        ("teams", 16000),
        ("coaches", 18000),
        ("players", 320017),
        ("matches", 600000),
        ("fixtures", 32000),
    ):
        if key in caps:
            used = int(caps[key])
            print(
                "HEADROOM %-8s %d free of %d (used %d)"
                % (key, limit - used, limit, used)
            )

    assert not dup_names, "duplicate league names"
    assert not dup_cids, "duplicate competition ids"
    assert not dup_slots, "duplicate Select Team slots"
    assert not missing, "current-world leagues were lost: %s" % missing[:10]
    assert len(regional) >= 70, "the author's 70 regional zones were lost"
    assert len(europe) >= 120, "six European pyramids are incomplete"
    assert len(rows) >= 600, "too few leagues for the combined world"
    modworld = os.path.normpath(
        os.path.join(os.path.dirname(path), "..", "..", "modules", "fl26world.txt")
    )
    if os.path.isfile(modworld):
        import hashlib

        def digest(p):
            with open(p, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()

        assert digest(modworld) == digest(path), (
            "modules/fl26world.txt is stale; the DLLs would read the old world"
        )
        print("modules/fl26world.txt SHA matches the live world")

    mods = os.path.dirname(modworld)
    lua_path = os.path.join(mods, "fl26confgroups.lua")
    dll_path = os.path.join(mods, "fl26confgroups.dll")
    assert os.path.isfile(lua_path), "fl26confgroups.lua missing from modules"
    assert (
        "confsubnames" in open(lua_path, encoding="utf-8", errors="replace").read()
    ), "fl26confgroups.lua is too old to draw the LEVEL folders"
    assert (
        os.path.isfile(dll_path)
        and b"fl26_confgroups_fname" in open(dll_path, "rb").read()
    ), "fl26confgroups.dll cannot name the LEVEL folders"
    assert any(
        l.startswith("confsubnames ")
        for l in open(path, encoding="utf-8-sig", errors="replace")
    ), "fl26world.txt has no confsubnames rows; the LEVEL folders were not generated"
    print(
        "LEVEL folders: %d confsubnames rows, visual-folder modules are current"
        % len(confnames)
    )
    print("OK")


if __name__ == "__main__":
    main()
