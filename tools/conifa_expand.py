"""Recover every national selection the stable world had into a built world, plus CONIFA/WUFA new ones.

    python tools/conifa_expand.py --world <staging root> --stable-world <stable world root> [--include-extra] [--apply]

The leaguebuilder worlds are built from the plan only: the combined pipeline's post-build
selections (national_extra/flatten) are not in the plan, so a rebuilt world loses them
(214 youth teams in pesdb instead of the stable world's 1269 national teams). This tool
clones the missing selections from the stable world's tables (same fid, name and roster),
creates the new CONIFA/WUFA ones from FIFA parents by continent+level (national_extra
CONTINENT_LEVEL/TEMPLATE_PARENT), gives each a one-team league (region 222 for seniors,
the country's own region for youth), a Select Team slot, confgroups entries, continent
folders (confsub) for CONIFA/WUFA/No-FIFA/Regionales, and flags. Dry run by default.
"""

import argparse
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import national_extra as N
import pesdb
import playeredit as E
import mkleague as M
import leaguebuilder as _LB

WORLD = "_FL26SouthAmerica"
REGION = 222
NATION_SIZE, KEEPERS = 26, 3
B_ABBR, B_ABBR_LEN = _LB.W.T_ABBR, _LB.W.T_ABBR_LEN
CONTINENTS = ["Europa", "Asia", "Africa", "Norteamerica", "Sudamerica", "Oceania"]
CONF_CONT = {
    2: "Europa",
    3: "Asia",
    4: "Sudamerica",
    5: "Africa",
    6: "Norteamerica",
    7: "Oceania",
}

PRESENT_CL = {
    "abjasia": ("Europa", 1),
    "cameria": ("Europa", 2),
    "chameria": ("Europa", 2),
    "canton del tesino": ("Europa", 2),
    "chipre del norte": ("Europa", 1),
    "cornualles": ("Europa", 2),
    "dos sicilias": ("Europa", 2),
    "ellan vannin": ("Europa", 2),
    "gozo": ("Europa", 3),
    "groenlandia": ("Europa", 2),
    "laponia": ("Europa", 1),
    "sapmi": ("Europa", 1),
    "occitania": ("Europa", 1),
    "padania": ("Europa", 2),
    "pais siculo": ("Europa", 2),
    "sicilia": ("Europa", 2),
    "recia": ("Europa", 3),
    "raetia": ("Europa", 3),
    "rutenia subcarpatica": ("Europa", 2),
    "karpatalja": ("Europa", 2),
    "kurdistan": ("Asia", 2),
    "tamil eelam": ("Asia", 1),
    "tibet": ("Asia", 3),
    "cascadia": ("Norteamerica", 2),
    "hawái": ("Oceania", 2),
    "hawai": ("Oceania", 2),
    "papua occidental": ("Oceania", 2),
    "alta hungria": ("Europa", 2),
    "felvidek": ("Europa", 2),
    "armenia occidental": ("Asia", 3),
    "artsaj": ("Asia", 1),
    "artsakh": ("Asia", 1),
    "cerdena": ("Europa", 2),
    "crimea": ("Europa", 2),
    "delvidek": ("Europa", 2),
    "donetsk": ("Europa", 2),
    "franconia": ("Europa", 3),
    "heligoland": ("Europa", 3),
    "islas chagos": ("Asia", 2),
    "islas ryukyu": ("Asia", 3),
    "kiribati": ("Oceania", 3),
    "lugansk": ("Europa", 2),
    "mapuche": ("Sudamerica", 3),
    "matabelelandia": ("Africa", 2),
    "monaco": ("Europa", 2),
    "niza": ("Europa", 3),
    "condado de niza": ("Europa", 3),
    "osetia del sur": ("Asia", 2),
    "parroquias de jersey": ("Europa", 3),
    "jersey": ("Europa", 3),
    "pueblo gitano": ("Europa", 3),
    "romani": ("Europa", 3),
    "quebec": ("Norteamerica", 2),
    "isla de elba": ("Europa", 3),
    "rapa nui": ("Oceania", 3),
    "sahara occidental": ("Africa", 2),
    "skaneland": ("Europa", 3),
    "transnistria": ("Europa", 1),
    "tuvalu": ("Oceania", 3),
    "yorkshire": ("Europa", 3),
    "zanzibar": ("Africa", 2),
    "szekelyfold": ("Europa", 2),
    "south sudan": ("Africa", 2),
    "reunion": ("Africa", 2),
    "islas malvinas": ("Sudamerica", 3),
}
NOFIFA_CONT = {
    290: "Oceania",
    291: "Oceania",
    292: "Oceania",
    293: "Oceania",
    294: "Oceania",
    295: "Oceania",
    296: "Oceania",
    297: "Oceania",
    298: "Oceania",
    299: "Oceania",
    300: "Europa",
    301: "Europa",
}
WUFA_DUAL = {
    "parroquias de jersey",
    "jersey",
    "yorkshire",
    "cachemira",
    "kashmir",
    "karen",
    "papua occidental",
    "tamil eelam",
    "barawe",
    "barāwe",
    "darfur",
    "islas chagos",
    "matabelelandia",
    "sahara occidental",
    "comunidad armenia argentina",
    "argentinian armenian community",
    "mapuche",
    "rapa nui",
    "são paulo",
    "sao paulo",
}


def norm(s):
    s = (
        unicodedata.normalize("NFKD", s or "")
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return re.sub(r"[^a-z0-9 ]", " ", s).strip()


def age_of(name):
    n = norm(name)
    m = re.search(r"(?:sub |u)(15|17|20|23)$", n)
    return int(m.group(1)) if m else None


def load_tables(world_dir):
    db = world_dir / "common/etc/pesdb"
    out = {}
    for name in (
        "Team.bin",
        "Player.bin",
        "PlayerAssignment.bin",
        "Competition.bin",
        "CompetitionRegulation.bin",
        "CompetitionEntry.bin",
    ):
        out[name] = bytearray(pesdb.wesys_unpack((db / name).read_bytes()))
    return db, out


def team_rows(team):
    for o in range(0, len(team), E.T_REC):
        nm = (
            team[o + 0x170 : o + 0x170 + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
        tid = int.from_bytes(team[o + 0x08 : o + 0x0C], "little")
        fid = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
        nat = bool(team[o + 0x53] & 0x80)
        yield o, tid, nm, fid, nat


def abbr(en):
    plain = "".join(
        c
        for c in unicodedata.normalize("NFKD", en.upper())
        if not unicodedata.combining(c) and c.isascii() and c.isalpha()
    )
    return (plain + "XXX")[:3]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--world", required=True, help="staging root (holds SiderAddons/livecpk/...)"
    )
    ap.add_argument(
        "--stable-world", default="", help="stable world root (templates + fids)"
    )
    ap.add_argument(
        "--include-extra",
        action="store_true",
        help="also restore national_extra No-FIFA (7) and Regionales (9) seniors",
    )
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    world_dir = Path(args.world) / "SiderAddons/livecpk" / WORLD
    if not world_dir.exists():
        world_dir = Path(args.world)
    wf_path = world_dir / "fl26world.txt"
    lines = wf_path.read_text(encoding="utf-8-sig").splitlines()
    db, T = load_tables(world_dir)
    team = T["Team.bin"]

    stable_dir = None
    ST = None
    stable_by_norm = {}
    if args.stable_world:
        stable_dir = Path(args.stable_world) / "SiderAddons/livecpk" / WORLD
        if not stable_dir.exists():
            stable_dir = Path(args.stable_world)
        _sdb, ST = load_tables(stable_dir)
        for o, tid, nm, fid, nat in team_rows(ST["Team.bin"]):
            if nm and nat:
                stable_by_norm.setdefault(norm(nm), []).append((o, tid, nm, fid))

    # country confederation (continent) per fid from the stable Country.bin when present,
    # else from this world's Country.bin
    def conf_of(fid, src_dir):
        if fid > 511:
            return None
        raw = pesdb.wesys_unpack(
            (src_dir / "common/etc/pesdb/Country.bin").read_bytes()
        )
        if fid * 1420 + 5 < len(raw):
            return CONTINENTS and CONF_CONT.get(raw[fid * 1420 + 5])
        return None

    built_nat = {}
    built_fids_senior = set()
    built_nat_senior_fids = set()
    built_fids_age = set()
    built_names = set()
    for o, tid, nm, fid, nat in team_rows(team):
        if not nm:
            continue
        built_names.add(norm(nm))
        age0 = age_of(nm)
        if age0 is None:
            built_fids_senior.add(fid)
        else:
            built_fids_age.add((fid, age0))
        if nat and age0 is None:
            built_nat_senior_fids.add(fid)
        if nat:
            built_nat.setdefault(norm(nm), []).append((o, tid, nm, fid))

    # ---- master list of creations
    # each: dict(es, en, fid, section, continent, level, age, src_o, src_tid)
    creations = []
    seen = set()

    def add(es, en, fid, section, continent, level, age, src_o, src_tid):
        key = (fid, age)
        if key in seen:
            return
        seen.add(key)
        creations.append(
            dict(
                es=es,
                en=en,
                fid=fid,
                section=section,
                continent=continent,
                level=level,
                age=age,
                src_o=src_o,
                src_tid=src_tid,
            )
        )

    nations_by_fid = {fid: (es, en, g) for es, en, fid, g in N.NATIONS}

    # 1) recovered seniors from the stable world (same fid/name/roster)
    if stable_dir is not None:
        for keyn, vals in stable_by_norm.items():
            o, tid, nm, fid = vals[0]
            age = age_of(nm)
            if age is not None:
                continue
            present = fid in (
                built_nat_senior_fids if fid >= 256 else built_fids_senior
            )
            if present:
                continue
            if keyn in PRESENT_CL:
                section = "CONIFA"
            elif fid in nations_by_fid:
                g = nations_by_fid[fid][2]
                section = {7: "NOFIFA", 9: "REGIONALES", 12: "WUFA"}.get(g, "CONIFA")
                if g == 7 and not args.include_extra:
                    continue
                if g == 9 and not args.include_extra:
                    continue
            elif fid >= 256:
                section = "CONIFA"
            else:
                section = "FIFA"
            cont = None
            cl = N.CONTINENT_LEVEL.get(fid) or PRESENT_CL.get(keyn)
            if cl:
                cont, lvl = cl
            elif fid in NOFIFA_CONT:
                cont, lvl = NOFIFA_CONT[fid], 3
            elif section == "REGIONALES":
                cont, lvl = "Europa", 3
            else:
                cont = conf_of(fid, stable_dir) or "Europa"
                lvl = 2
            add(nm, nm, fid, section, cont, lvl, None, o, tid)

    # 2) youth (Sub) missing by fid+age, cloned from the stable youth teams
    if stable_dir is not None:
        for keyn, vals in stable_by_norm.items():
            o, tid, nm, fid = vals[0]
            age = age_of(nm)
            if age is None or (fid, age) in built_fids_age:
                continue
            add(
                nm, nm, fid, "SUB", conf_of(fid, stable_dir) or "Europa", 3, age, o, tid
            )

    # 3) brand-new CONIFA/WUFA nations from national_extra (template-cloned, no stable row)
    for es, en, fid, g in N.NATIONS:
        if fid < 320 or g not in (8, 12):
            continue
        if fid in built_fids_senior:
            continue
        cont, lvl = N.CONTINENT_LEVEL.get(fid, ("Europa", 3))
        add(es, en, fid, "WUFA" if g == 12 else "CONIFA", cont, lvl, None, None, None)

    sections = {}
    for c in creations:
        sections[c["section"]] = sections.get(c["section"], 0) + 1
    print("to create:", len(creations), sections)
    for c in creations[:18]:
        print(
            "   [%s %s L%s fid=%s subsrc=%s] %s"
            % (
                c["section"],
                c["continent"],
                c["level"],
                c["fid"],
                "stable" if c["src_tid"] else "new",
                c["en"],
            )
        )

    # allocations preview (also used by apply)
    comp, regs = T["Competition.bin"], T["CompetitionRegulation.bin"]
    taken_cids = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    taken_regs = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), M.REG)
    }
    cid_max = max(taken_cids) if taken_cids else 0
    free_cids = [c for c in range(1, M.CID_LIMIT) if c not in taken_cids]
    free_regs = [r for r in range(300, 4096) if r not in taken_regs]
    used_slots = set()
    for L in lines:
        m = re.search(r"\bslot=(\d+)", L)
        if L.startswith("league ") and m:
            used_slots.add(int(m.group(1)))
    free_slots = [s for s in range(362, 2048) if s not in used_slots]
    print(
        "cid max=%s free gaps=%d (first %s) | regs free 300..4095=%d | slots free=%d (need %d)"
        % (
            cid_max,
            len(free_cids),
            free_cids[0] if free_cids else -1,
            len(free_regs),
            len(free_slots),
            len(creations),
        )
    )
    if len(free_slots) < len(creations) or len(free_regs) < len(creations):
        print("WARNING: not enough free slots/regs")

    if not args.apply:
        print("dry run: no file written")
        return

    if stable_dir is None:
        raise SystemExit("--apply needs --stable-world (senior templates)")

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world_dir.parent / ("conifa-backup-" + stamp)
    backup.mkdir(exist_ok=True)
    for name in (
        "Team.bin",
        "Player.bin",
        "PlayerAssignment.bin",
        "Competition.bin",
        "CompetitionRegulation.bin",
        "CompetitionEntry.bin",
    ):
        shutil.copy2(db / name, backup / name)
    shutil.copy2(wf_path, backup / "fl26world.txt")
    print("backup:", backup)

    sdb = stable_dir / "common/etc/pesdb"
    steam = ST["Team.bin"]
    splayer = ST["Player.bin"]
    sassign = ST["PlayerAssignment.bin"]
    spids = {}
    for o in range(0, len(splayer), E.P_REC):
        spids[int.from_bytes(splayer[o + E.P_ID : o + E.P_ID + 4], "little")] = o
    smoves = {}
    for i2 in range(0, len(sassign), 16):
        smoves.setdefault(
            int.from_bytes(sassign[i2 + 8 : i2 + 12], "little"), []
        ).append(i2)

    roster_cache = {}

    def roster_of(stid):
        if stid in roster_cache:
            return roster_cache[stid]
        rows = smoves.get(stid, [])

        def is_keeper(ai):
            pid0 = int.from_bytes(sassign[ai + 4 : ai + 8], "little")
            off = spids[pid0]
            return E.getf(splayer[off : off + E.P_REC], "Registered Position") == 0

        keep = [ai for ai in rows if is_keeper(ai)][:KEEPERS]
        rest = [ai for ai in rows if ai not in keep]
        out = (keep + rest)[:NATION_SIZE]
        roster_cache[stid] = out
        return out

    stable_senior_by_norm = {}
    for o, tid, nm, fid, nat in team_rows(steam):
        if nm and nat and age_of(nm) is None:
            stable_senior_by_norm.setdefault(norm(nm), (o, tid))
    parent_cache = {}

    def parent_for(cont, lvl):
        key = (cont, lvl)
        if key not in parent_cache:
            pname = N.TEMPLATE_PARENT.get(key, "")
            hit = stable_senior_by_norm.get(norm(pname)) or next(
                iter(stable_senior_by_norm.values())
            )
            parent_cache[key] = (hit[0], roster_of(hit[1]))
        return parent_cache[key]

    used_tids = {tid for _o, tid, _n, _f, _nat in team_rows(team) if tid}
    used_alts = {
        int.from_bytes(team[o : o + 4], "little") for o in range(0, len(team), E.T_REC)
    }
    tid_next = [max(used_tids) + 1]
    alt_next = [max(used_alts) + 1]
    used_pids = {
        int.from_bytes(T["Player.bin"][o + E.P_ID : o + E.P_ID + 4], "little")
        for o in range(0, len(T["Player.bin"]), E.P_REC)
    }
    pid_next = [max(used_pids) + 1]
    eid_next = [
        max(
            int.from_bytes(T["PlayerAssignment.bin"][i2 : i2 + 4], "little")
            for i2 in range(0, len(T["PlayerAssignment.bin"]), 16)
        )
    ]
    comp = T["Competition.bin"]
    regs = T["CompetitionRegulation.bin"]
    ents = T["CompetitionEntry.bin"]
    taken_cids = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    taken_regs = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), M.REG)
    }
    # 09/12/2026: the native band (competition ids 1..255) belongs to the game's own competitions; the
    # builder never hands out an id it had removed. Stay above it, and hand regulations out above the
    # highest one in use instead of filling the low gaps the build left.
    cid_iter = iter([c for c in range(256, M.CID_LIMIT) if c not in taken_cids])
    rid_next = [max(taken_regs) + 1 if taken_regs else 300]

    def free_rid():
        r = rid_next[0]
        while r in taken_regs:
            r += 1
        taken_regs.add(r)
        rid_next[0] = r + 1
        return r

    # region/conf of an existing built league for the same country (youth lines copy it)
    country_region = {}
    for L in lines:
        if L.startswith("league "):
            mc = re.search(r"\bcountry=(\d+)", L)
            mr = re.search(r"\bregion=(\d+)", L)
            mf = re.search(r"\bconf=(\d+)", L)
            if mc and mr and int(mc.group(1)) not in country_region:
                country_region[int(mc.group(1))] = (
                    int(mr.group(1)),
                    int(mf.group(1)) if mf else 0,
                )

    def next_id(counter, used):
        while counter[0] in used:
            counter[0] += 1
        got = counter[0]
        used.add(got)
        counter[0] += 1
        return got

    M.CID_WIDE = (
        True  # standalone run: cids past 255 (the build sets this via use_game)
    )
    created = []  # (slot, fid, section, continent, en, es)
    for idx, c in enumerate(creations):
        if c["src_tid"]:
            tpl_o = c["src_o"]
            picks = roster_of(c["src_tid"])
        else:
            tpl_o, picks = parent_for(c["continent"], c["level"])
        tid = next_id(tid_next, used_tids)
        row = bytearray(steam[tpl_o : tpl_o + E.T_REC])
        row[E.T_ID : E.T_ID + 4] = tid.to_bytes(4, "little")
        row[0x0C:0x10] = next_id(alt_next, used_alts).to_bytes(4, "little")
        bname = c["en"].upper().encode("utf-8")[:69]
        for s in range((E.T_REC - E.T_NAME) // 70):
            off = E.T_NAME + s * 70
            row[off : off + 70] = bname + bytes(70 - len(bname))
        if not c["src_tid"]:
            code3 = abbr(c["en"]).encode("ascii")
            row[B_ABBR : B_ABBR + B_ABBR_LEN] = code3.ljust(B_ABBR_LEN, b"\0")[
                :B_ABBR_LEN
            ]
            row[B_ABBR + B_ABBR_LEN] = 0
            row[0x46:0x48] = (
                (int.from_bytes(row[0x46:0x48], "little") & ~(0x1FF << 2))
                | (c["fid"] << 2)
            ).to_bytes(2, "little")
        row[0x53] |= 0x80
        team.extend(row)
        for ji, ai in enumerate(picks):
            pid = next_id(pid_next, used_pids)
            old_pid = int.from_bytes(sassign[ai + 4 : ai + 8], "little")
            src = spids[old_pid]
            a = bytearray(sassign[ai : ai + 16])
            eid_next[0] += 1
            a[0:4] = eid_next[0].to_bytes(4, "little")
            a[4:8] = pid.to_bytes(4, "little")
            a[8:12] = tid.to_bytes(4, "little")
            T["PlayerAssignment.bin"].extend(a)
            pr = bytearray(splayer[src : src + E.P_REC])
            pr[E.P_ID : E.P_ID + 4] = pid.to_bytes(4, "little")
            pr[E.P_NAME : E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(
                "%s %02d" % (c["en"], ji + 1)
            )
            E.setf(pr, "Nationality", c["fid"])
            T["Player.bin"].extend(pr)
        cid = next(cid_iter)
        rid = free_rid()
        slot = free_slots[idx]
        if c["section"] == "SUB" or c["section"] == "FIFA":
            reg, conf = country_region.get(c["fid"], (REGION, 0))
            tier = 0
        else:
            reg, conf, tier = REGION, 0, 0
        M.add_league(
            comp,
            regs,
            ents,
            cid,
            rid,
            M.enc_region(reg),
            c["en"],
            "FL_CF%d" % idx,
            [tid],
            tier=1,
            quiet=True,
        )
        lines.append(
            "league %d cid=%d region=%d country=%d conf=%d slot=%d tier=%d promote=0 demote=0 clubs=1 legs=1 kickoff=166 name=%s"
            % (rid, cid, reg, c["fid"], conf, slot, tier, c["en"])
        )
        created.append((slot, c["fid"], c["section"], c["continent"], c["en"], c["es"]))

    # confgroups: slots/countries pairs
    conf_i = next(i2 for i2, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[conf_i]

    def pairs_of(key, line):
        m = re.search(r"\b%s=(\S*)" % key, line)
        return (
            [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", m.group(1))]
            if m
            else []
        )

    def group_for_slot(slot):
        # region of this slot's league -> confgroups group (existing mapping wins)
        return 0

    regions_map = dict(pairs_of("regions", conf))
    # recompute group per created slot from its league region
    slot_region = {}
    for L in lines:
        if L.startswith("league "):
            ms = re.search(r"\bslot=(\d+)", L)
            mr = re.search(r"\bregion=(\d+)", L)
            if ms and mr:
                slot_region[int(ms.group(1))] = int(mr.group(1))
    # 09/12/2026: the menu group follows the section, as the stable world does (groups 6..10 are the
    # selection menus; 0..5 are the club menus). Grouping by region left every selection in group 0.
    GROUP_OF = {
        "CONIFA": 8,
        "WUFA": 12,
        "NOFIFA": 7,
        "REGIONALES": 9,
        "SUB": 10,
        "FIFA": 6,
    }
    for key, newpairs in (
        ("slots", [(s, GROUP_OF.get(sec, 6)) for s, _f, sec, *_ in created]),
        ("countries", [(s, f) for s, f, *_ in created]),
    ):
        m = re.search(r"\b%s=(\S*)" % key, conf)
        pairs = [p for p in pairs_of(key, conf) if p[0] not in {n[0] for n in newpairs}]
        value = ",".join("%d:%d" % p for p in sorted(pairs + newpairs))
        conf = conf[: m.start(1)] + value + conf[m.end(1) :]
    lines[conf_i] = conf

    # confnames
    names_i = next(i2 for i2, l in enumerate(lines) if l.startswith("confnames "))
    present = {}
    for part in lines[names_i].split(" ", 1)[1].split("|"):
        if ":" in part:
            k, v = part.split(":", 1)
            if k.strip().isdigit():
                present[int(k)] = v
    for _s, fid, _sec, _cont, en, es in created:
        present.setdefault(fid, "%s/%s" % (es, en))
    lines[names_i] = "confnames " + "|".join(
        "%d:%s" % (k, present[k]) for k in sorted(present)
    )

    # confsub continent folders for CONIFA/WUFA/NOFIFA/REGIONALES seniors
    cs_i = next((i2 for i2, l in enumerate(lines) if l.startswith("confsub ")), None)
    cns_i = next(
        (i2 for i2, l in enumerate(lines) if l.startswith("confsubnames ")), None
    )
    used_folders = set()
    if cns_i is not None:
        for part in lines[cns_i].split(" ", 1)[1].split("|"):
            if ":" in part and part.split(":", 1)[0].strip().isdigit():
                used_folders.add(int(part.split(":", 1)[0]))
    next_folder = [max(used_folders) + 1 if used_folders else 1]
    folder_of = {}
    DISP = {
        "Europa": "Europa",
        "Asia": "Asia",
        "Africa": "África",
        "Norteamerica": "Norteamérica",
        "Sudamerica": "Sudamérica",
        "Oceania": "Oceanía",
    }
    for section in ("CONIFA", "WUFA", "NOFIFA", "REGIONALES"):
        for cont in CONTINENTS:
            if any(
                sec == section and ct == cont for _s, _f, sec, ct, _e, _es in created
            ):
                folder_of[(section, cont)] = next_folder[0]
                next_folder[0] += 1
    folder_pairs = [
        (s, folder_of[(sec, ct)])
        for s, _f, sec, ct, _e, _es in created
        if (sec, ct) in folder_of
    ]
    if cs_i is not None and folder_pairs:
        m = re.search(r"slots=(\S*)", lines[cs_i])
        pairs = (
            [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", m.group(1))]
            if m
            else []
        )
        pairs = [
            p for p in pairs if p[0] not in {n[0] for n in folder_pairs}
        ] + folder_pairs
        lines[cs_i] = (
            lines[cs_i][: m.start(1)]
            + ",".join("%d:%d" % p for p in sorted(pairs))
            + lines[cs_i][m.end(1) :]
        )
    new_folders = [
        "%d:0:0:%s %s" % (fid_f, sec, DISP[ct])
        for (sec, ct), fid_f in sorted(folder_of.items(), key=lambda kv: kv[1])
    ]
    if new_folders:
        if cns_i is not None:
            lines[cns_i] += "|" + "|".join(new_folders)
        else:
            lines.append("confsubnames " + "|".join(new_folders))

    for i2, line in enumerate(lines):
        if line.startswith("game "):

            def bump(l, key, extra):
                mm = re.search(r"\b%s=(\d+)" % key, l)
                return (
                    l[: mm.start(1)] + str(int(mm.group(1)) + extra) + l[mm.end(1) :]
                    if mm
                    else l
                )

            lines[i2] = bump(
                bump(line, "teams", len(created)), "players", NATION_SIZE * len(created)
            )
            break

    # flags: copy from stable by fid, else striped colours
    import mkcountryflag as CF
    from PIL import Image

    flag_dir = world_dir / "common/render/symbol/flag"
    flag_dir.mkdir(parents=True, exist_ok=True)
    stable_flag_dir = stable_dir / "common/render/symbol/flag"
    made = 0
    seen_fids = set()
    for _s, fid, _sec, _ct, _en, _es in created:
        if fid in seen_fids:
            continue
        seen_fids.add(fid)
        copied = False
        if stable_flag_dir.exists():
            for src in stable_flag_dir.glob("e_%06d_*.png" % fid):
                shutil.copy2(src, flag_dir / src.name)
                copied = True
        if copied:
            made += 1
            continue
        colors = N.SPANISH_COLORS.get(fid)
        if colors:
            rgb = [tuple(int(c[j : j + 2], 16) for j in (1, 3, 5)) for c in colors]
            img = Image.new("RGB", (256, 256), rgb[1])
            for i3, color in enumerate(rgb):
                for y in range(i3 * 86, (i3 + 1) * 86 if i3 < 2 else 256):
                    for x in range(256):
                        img.putpixel((x, y), color)
            tmp = world_dir / ("_flag_%03d.png" % fid)
            img.save(tmp)
            CF.write_flag(tmp, world_dir, fid)
            tmp.unlink(missing_ok=True)
            made += 1
    print("flags:", made, "of", len(seen_fids), "fids")

    player = T["Player.bin"]
    order = sorted(
        range(0, len(player), E.P_REC),
        key=lambda o: int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little"),
    )
    T["Player.bin"] = bytearray(b"".join(bytes(player[o : o + E.P_REC]) for o in order))
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(bytes(team)))
    (db / "Player.bin").write_bytes(pesdb.wesys_pack(bytes(T["Player.bin"])))
    (db / "PlayerAssignment.bin").write_bytes(
        pesdb.wesys_pack(bytes(T["PlayerAssignment.bin"]))
    )
    for name, blob in (
        ("Competition.bin", comp),
        ("CompetitionRegulation.bin", regs),
        ("CompetitionEntry.bin", ents),
    ):
        head = (db / name).read_bytes()[:3]
        (db / name).write_bytes(pesdb.wesys_pack(bytes(blob), head))
    wf_path.write_text(chr(10).join(lines) + chr(10), encoding="utf-8")
    print(
        "applied: +%d teams, +%d players; backup %s"
        % (len(created), NATION_SIZE * len(created), backup)
    )


if __name__ == "__main__":
    main()
