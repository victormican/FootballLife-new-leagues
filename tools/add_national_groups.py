"""Add the Oceania, No-FIFA and CONIFA national-team groups to the built world.

The three groups are Select Team first-level rows served by fl26confgroups.dll
(groups 6, 7 and 8).  They are NATIONAL TEAMS, not football leagues: the game
needs a national-team competition container (CompetitionRegulation type 4) to
give each squad a Select Team slot, but its entries are countries with 26/3
squads and national flags, and the world line marks it `tier=0`.  The teams are
cloned from an existing national squad of their confederation with an exclusive
26-player roster (three keepers), as add_missing_nations() does for the 70
Countries without a team.  Nothing here reuses an orphaned player id.
"""

import os
import re
import unicodedata

import lbplayers as P
import leaguebuilder as B
import mkleague as M
import pesdb
import playeredit as E

# name, free Country.bin flag id, Select Team group (6 Oceania, 7 No-FIFA, 8 CONIFA)
NATIONS = [
    # No-FIFA (Caribbean, Pacific, Africa and Monaco): Wallis and Futuna and Niue
    # are Oceanian geographically but non-FIFA, so they stay here, not in Oceania.
    ("WALLIS AND FUTUNA", 248, 7),
    ("NIUE", 249, 7),
    ("MARTINIQUE", 96, 7),
    ("GUADELOUPE", 97, 7),
    ("FRENCH GUIANA", 99, 7),
    ("SAINT MARTIN", 100, 7),
    ("SINT MAARTEN", 101, 7),
    ("BONAIRE", 102, 7),
    ("RÉUNION", 302, 7),
    ("FALKLAND ISLANDS", 305, 7),
    ("ZANZIBAR", 306, 7),
    ("HAWAII", 251, 7),
    ("MAYOTTE", 185, 7),
    (
        "MONACO",
        250,
        7,
    ),  # not a FIFA member: its team already exists, only the group changes
    # CONIFA
    ("CATALONIA", 118, 8),
    ("PADANIA", 123, 8),
    ("BASQUE COUNTRY", 126, 8),
    ("GALICIA", 138, 8),
    ("BRITTANY", 141, 8),
    ("CORSICA", 142, 8),
    ("SICILY", 143, 8),
    ("SARDINIA", 154, 8),
    ("OCCITANIA", 155, 8),
    ("CORNWALL", 156, 8),
    ("PROVENCE", 157, 8),
    ("TWO SICILIES", 158, 8),
    ("ABKHAZIA", 160, 8),
    ("SOUTH OSSETIA", 173, 8),
    ("TRANSNISTRIA", 174, 8),
    ("NORTHERN CYPRUS", 175, 8),
    ("SAPMI", 177, 8),
    ("ROMANI", 178, 8),
    ("GREENLAND", 179, 8),
    ("ELLAN VANNIN", 180, 8),
    ("GUERNSEY", 181, 8),
    ("JERSEY", 182, 8),
    ("GOZO", 183, 8),
    ("SOMALILAND", 186, 8),
    ("WESTERN SAHARA", 187, 8),
    ("KABYLIE", 188, 8),
    ("ARTSAKH", 233, 8),
    ("KURDISTAN", 242, 8),
    ("TAMIL EELAM", 243, 8),
    ("TIBET", 244, 8),
    ("MAPUCHE", 246, 8),
    ("AYMARA", 247, 8),  # its own row: reuse the unused "Otros" row 260
    # Ten more CONIFA nations.  Country.bin is already at its 255-row hard limit, so
    # these ten have no country row: their teams carry their own flag and emblem.
    ("YORKSHIRE", 35, 8),
    ("EAST TURKESTAN", 252, 8),
    ("RYUKYU ISLANDS", 253, 8),
    ("WEST PAPUA", 254, 8),
    ("QUEBEC", 255, 8),
    ("CASCADIA", 256, 8),
    ("RAPA NUI", 257, 8),
    ("MATABELELAND", 258, 8),
    ("BARAWA", 259, 8),
    ("CHAGOS ISLANDS", 260, 8),
]
ROWLESS_FIDS = frozenset(
    (35, 252, 253, 254, 255, 256, 257, 258, 259, 260, 302, 305, 306)
)

# 30.11.2026: in the 832-league / 4,096-regulation world 850, 1294 and 1900
# are taken. These ids are free in the built world (checked against its tables
# and world file); a future build should reserve them like the CWC family.
GROUPS = {
    6: ("Oceania", 1890, 4000, 183, 253, 401),
    7: ("No-FIFA", 1891, 4001, 184, 254, 402),
    8: ("CONIFA", 1892, 4002, 185, 255, 403),
}
# The OFC's FIFA/affiliated nations already have a team of their own in the game;
# they belong in the Oceania group too, beside the two non-FIFA teams above.
# Australia, Guam and Palau are AFC in FL27, so they are not in this list.
OFC_FIDS = (161, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172)
GAME = os.environ.get("FL26_CAPS_GAME") or r"D:\SP Football Life 2027 - pruebas"
NATION_SIZE, KEEPERS = 26, 3
WORLD = "_FL26SouthAmerica"
C_NAMES = list(range(148, 1420 - 69, 70)) + [288]
FLAG_SOURCE = {
    "AYMARA": 247,  # Wiphala was fetched under the old id
    "RÉUNION": 208,  # French tricolour until a local flag is added
    "FALKLAND ISLANDS": 204,  # British territory
    "ZANZIBAR": 90,  # Tanzania
}


def install_flags(world_dir, team, log=print):
    """Write every group's flag and emblem into the world, OFC's included."""
    src = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sider", "flags"
    )
    if not os.path.isdir(src):
        log("national groups: no flag sources in %s" % src)
        return
    import glob
    import shutil
    import tempfile

    import cpkread
    import mkcountryflag as CF

    by_name = {
        name.upper(): (fid, FLAG_SOURCE.get(name, fid)) for name, fid, _g in NATIONS
    }
    for name, fid, _group in NATIONS:
        old = FLAG_SOURCE.get(name, fid)
        path = os.path.join(src, "flag_%03d.png" % old)
        if os.path.isfile(path):
            CF.write_flag(path, world_dir, fid)

    # The OFC nations' flags are not among our 52 pictures: the game ships them in
    # dt15*.cpk.  Extract them once and write the three sizes plus each team's emblem
    # so the eleven FIFA teams show with their own flag in the Oceania group.
    ofc_src, tmp = {}, tempfile.mkdtemp(prefix="fl26ofcflag")
    rels = ["%s/flag_%03d_l.png" % (CF.FLAGS, fid) for fid in sorted(OFC_FIDS)]
    pending = list(rels)
    cpks = sorted(glob.glob(os.path.join(GAME, "download", "dt15*.cpk")))
    cpks += sorted(glob.glob(os.path.join(GAME, "Data", "dt15*.cpk")))
    for cpk in cpks:
        if not pending:
            break
        try:
            cpkread.extract(cpk, tmp, pending)
        except (OSError, ValueError, KeyError, IndexError):
            continue
        pending = [
            r for r in pending if not os.path.exists(os.path.join(tmp, *r.split("/")))
        ]
    for fid in OFC_FIDS:
        path = os.path.join(tmp, *("%s/flag_%03d_l.png" % (CF.FLAGS, fid)).split("/"))
        if os.path.isfile(path):
            ofc_src[fid] = path

    written = 0
    ofc_tid = {}
    for o in range(0, len(team), E.T_REC):
        fid = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
        tid = int.from_bytes(team[o + E.T_ID : o + E.T_ID + 4], "little")
        if fid in OFC_FIDS and team[o + 0x53] & 0x80:
            ofc_tid[fid] = tid
        nm = (
            team[o + E.T_NAME : o + E.T_NAME + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
            .upper()
        )
        pair = by_name.get(nm)
        if not pair:
            continue
        fid, old = pair
        path = os.path.join(src, "flag_%03d.png" % old)
        if not os.path.isfile(path):
            continue
        CF.write_emblem(path, world_dir, tid)
        written += 1
    for fid, tid in ofc_tid.items():
        path = ofc_src.get(fid)
        if not path:
            log("national groups: no OFC flag source for fid %d" % fid)
            continue
        CF.write_pngs(CF.load_source(path, True), world_dir, "flag_%03d" % fid)
        CF.write_emblem(path, world_dir, tid, framed=True)
        written += 1
    log("national groups: flags and emblems written for %d teams" % written)
    shutil.rmtree(tmp, ignore_errors=True)


def _abbr(name):
    # 30.11.2026: É (and any accent) is alphabetic but not ASCII; fold first.
    s = unicodedata.normalize("NFKD", name.upper())
    return ("".join(c for c in s if "A" <= c <= "Z") + "XXX")[:3]


def apply(staging, base, log=print):
    """Clone the teams, add the three leagues and wire their world-file lines."""
    M.CID_WIDE = (
        True  # the world has competitions past 255; its caps carry the cidwide step
    )
    db = os.path.join(
        staging, "SiderAddons", "livecpk", WORLD, "common", "etc", "pesdb"
    )
    world = os.path.join(staging, "SiderAddons", "livecpk", WORLD, "fl26world.txt")
    if not os.path.isfile(world):
        raise B.BuildError("national groups: no world file at " + world)

    cty_path = os.path.join(db, "Country.bin")
    team_path = os.path.join(db, "Team.bin")
    player_path = os.path.join(db, "Player.bin")
    assign_path = os.path.join(db, "PlayerAssignment.bin")

    # The world overrides the other tables but did not ship Country.bin: read
    # the base copy and write the extended one into the world so the game sees
    # the new flag ids.
    country_src = (
        cty_path if os.path.isfile(cty_path) else os.path.join(base, "Country.bin")
    )
    if not os.path.isfile(country_src):
        raise B.BuildError("national groups: no Country.bin in the world or base")
    cty = bytearray(pesdb.wesys_unpack(open(country_src, "rb").read()))
    team = bytearray(pesdb.wesys_unpack(open(team_path, "rb").read()))
    have = {
        ((int.from_bytes(cty[o : o + 4], "little") >> 10) & 0x1FF)
        for o in range(0, len(cty), 1420)
    }
    team_nations = set()
    for o in range(0, len(team), E.T_REC):
        if not team[o + 0x53] & 0x80:
            continue
        fid = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
        nm = (
            team[o + E.T_NAME : o + E.T_NAME + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
            .upper()
        )
        team_nations.add((nm, fid))
    # AYMARA gets row 247 of its own; the unused "Otros" row 260 is recycled for it so
    # the table stays at 255 records (the game's hard limit).
    recycle = {247: 260}

    def needs_row(name, fid):
        # Match by flag id, not by name: an older build may have filed AYMARA under
        # the recycled id 260 and it must be moved to its own id 247.
        return fid not in have and fid not in ROWLESS_FIDS

    if (
        len(cty) // 1420
        + sum(needs_row(n, f) for n, f, _g in NATIONS if f not in recycle)
        > 255
    ):
        raise B.BuildError(
            "national groups: the Country.bin table would exceed 255 rows"
        )
    rows_to_fix = [n for n in NATIONS if needs_row(n[0], n[1])]
    todo = [n for n in NATIONS if (n[0].upper(), n[1]) not in team_nations]
    if not todo and not rows_to_fix:
        log("national groups: all %d teams already present" % len(NATIONS))

    player = bytearray(pesdb.wesys_unpack(open(player_path, "rb").read()))
    assign = bytearray(pesdb.wesys_unpack(open(assign_path, "rb").read()))

    a_rec, a_eid, a_pid, a_tid = 16, 0, 4, 8
    by_team = {}
    for i in range(0, len(assign), a_rec):
        by_team.setdefault(
            int.from_bytes(assign[i + a_tid : i + a_tid + 4], "little"), []
        ).append(i)
    pids = {
        int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little"): o
        for o in range(0, len(player), E.P_REC)
    }
    free_pids = [i for i in range(1, P.PID_MAX + 1) if i not in pids]
    need = NATION_SIZE * len(todo)
    if len(free_pids) < need:
        raise B.BuildError(
            "national groups: %d free player ids for %d needed" % (len(free_pids), need)
        )

    def is_keeper(pid):
        o = pids.get(pid)
        return (
            o is not None
            and E.getf(player[o : o + E.P_REC], "Registered Position") == 0
        )

    def pid_of(ai):
        return int.from_bytes(assign[ai + a_pid : ai + a_pid + 4], "little")

    conf = B.confederations(base)
    generic = re.compile(r" [0-9]{2}$")
    pool = {}
    for o in range(0, len(player), E.P_REC):
        nm = (
            player[o + E.P_NAME : o + E.P_NAME + E.P_NAME_LEN]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
        if not nm or generic.search(nm):
            continue
        fid = E.getf(player[o : o + E.P_REC], "Nationality")
        pool.setdefault(conf.get(fid, 0), []).append(nm)

    templates = []
    for o in range(0, len(team), E.T_REC):
        if not team[o + 0x53] & 0x80:
            continue
        tid = int.from_bytes(team[o + E.T_ID : o + E.T_ID + 4], "little")
        rows = by_team.get(tid, [])
        if (
            len(rows) >= NATION_SIZE
            and sum(is_keeper(pid_of(ai)) for ai in rows) >= KEEPERS
        ):
            templates.append((o, rows))
    if not templates:
        raise B.BuildError("national groups: no 26/3 national template")

    used_tids = {
        int.from_bytes(team[o + E.T_ID : o + E.T_ID + 4], "little")
        for o in range(0, len(team), E.T_REC)
    }
    used_alts = {
        int.from_bytes(team[o : o + 4], "little") for o in range(0, len(team), E.T_REC)
    }
    tid_next = [max(used_tids) + 1]
    alt_next = [max(used_alts) + 1]
    eid_next = max(
        int.from_bytes(assign[i + a_eid : i + a_eid + 4], "little")
        for i in range(0, len(assign), a_rec)
    )

    def next_id(counter, used):
        while counter[0] in used:
            counter[0] += 1
        got = counter[0]
        used.add(got)
        counter[0] += 1
        return got

    # Country.bin rows: copy an existing national country and overwrite its flag and names.
    c_tpl = cty[0:1420]
    for name, fid, _group in rows_to_fix:
        row = bytearray(c_tpl)
        blob = (int.from_bytes(row[0:4], "little") & ~(0x1FF << 10)) | (fid << 10)
        row[0:4] = blob.to_bytes(4, "little")
        for off in C_NAMES:
            b = name.upper().encode("utf-8")[:69]
            row[off : off + 70] = b + bytes(70 - len(b))
        row_id = fid if fid in have else recycle.get(fid)
        if row_id is not None:
            for o in range(0, len(cty), 1420):
                if ((int.from_bytes(cty[o : o + 4], "little") >> 10) & 0x1FF) == row_id:
                    cty[o : o + 1420] = row
                    break
            else:
                raise B.BuildError("national groups: country row %d not found" % row_id)
            have.discard(row_id)
        else:
            cty += row
        have.add(fid)

    for name, fid, group in todo:
        tpl_o, tpl_rows = templates[(fid + group) % len(templates)]
        tid = next_id(tid_next, used_tids)
        trow = bytearray(team[tpl_o : tpl_o + E.T_REC])
        trow[E.T_ID : E.T_ID + 4] = tid.to_bytes(4, "little")
        trow[0x0C:0x10] = next_id(alt_next, used_alts).to_bytes(4, "little")
        for s in range((E.T_REC - E.T_NAME) // 70):
            off = E.T_NAME + s * 70
            b = name.upper().encode("utf-8")[:69]
            trow[off : off + 70] = b + bytes(70 - len(b))
        trow[B.W.T_ABBR : B.W.T_ABBR + B.W.T_ABBR_LEN] = (
            _abbr(name).encode("ascii").ljust(B.W.T_ABBR_LEN, b"\0")
        )
        trow[B.W.T_ABBR + B.W.T_ABBR_LEN] = 0
        old = int.from_bytes(trow[0x46:0x48], "little")
        trow[0x46:0x48] = ((old & ~(0x1FF << 2)) | (fid << 2)).to_bytes(2, "little")
        trow[0x53] |= 0x80
        team += trow

        gks = [ai for ai in tpl_rows if is_keeper(pid_of(ai))][:KEEPERS]
        gk_set = set(gks)
        picks = (
            gks + [ai for ai in tpl_rows if ai not in gk_set][: NATION_SIZE - len(gks)]
        )
        conf_id = conf.get(fid) or {6: 7, 7: 6, 8: 2, 9: 2}[group]
        names = pool.get(conf_id) or pool.get(2) or []
        for ji, ai in enumerate(picks):
            a = bytearray(assign[ai : ai + a_rec])
            pid = free_pids.pop(0)
            old_pid = pid_of(ai)
            src = pids[old_pid]
            eid_next += 1
            a[a_eid : a_eid + 4] = eid_next.to_bytes(4, "little")
            a[a_pid : a_pid + 4] = pid.to_bytes(4, "little")
            a[a_tid : a_tid + 4] = tid.to_bytes(4, "little")
            assign += a
            p = bytearray(player[src : src + E.P_REC])
            p[E.P_ID : E.P_ID + 4] = pid.to_bytes(4, "little")
            pname = names[ji % len(names)] if names else "%s %02d" % (name, ji + 1)
            p[E.P_NAME : E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(pname)
            E.setf(p, "Nationality", fid)
            player += p
            pids[pid] = len(player) - E.P_REC

    order = sorted(
        range(0, len(player), E.P_REC),
        key=lambda o: int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little"),
    )
    player = bytearray(b"".join(bytes(player[o : o + E.P_REC]) for o in order))

    # The group tables are rebuilt in full, not just extended with the new teams: a
    # resumed build already has the earlier nations in Team.bin, and its competition
    # rows still list them.  Match by both name and flag id so a club of the same
    # name can never be pulled into a Select Team group.
    wanted = {(name.upper(), fid): group for name, fid, group in NATIONS}
    cty_by_group = {6: [], 7: [], 8: [], 9: []}
    for o in range(0, len(team), E.T_REC):
        if not team[o + 0x53] & 0x80:
            continue
        fid = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
        nm = (
            team[o + E.T_NAME : o + E.T_NAME + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
            .upper()
        )
        group = wanted.get((nm, fid))
        if group is None:
            continue
        tid = int.from_bytes(team[o + E.T_ID : o + E.T_ID + 4], "little")
        if tid not in cty_by_group[group]:
            cty_by_group[group].append(tid)

    # The eleven OFC nations of the game are not cloned: they already have their own
    # 26/3 squad, flag and emblem.  Oceania is their group alone; the two non-FIFA
    # island teams stay in No-FIFA and are never moved back here.
    ofc_teams = []
    for o in range(0, len(team), E.T_REC):
        fid = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
        if fid not in OFC_FIDS or not team[o + 0x53] & 0x80:
            continue
        tid = int.from_bytes(team[o + E.T_ID : o + E.T_ID + 4], "little")
        if tid not in cty_by_group[6] and tid not in ofc_teams:
            ofc_teams.append(tid)
    cty_by_group[6].extend(ofc_teams)
    if len(ofc_teams) != len(OFC_FIDS):
        log(
            "national groups: %d of %d OFC teams found for Oceania"
            % (len(ofc_teams), len(OFC_FIDS))
        )

    comp = bytearray(M.load(db, "Competition.bin"))
    regs = bytearray(M.load(db, "CompetitionRegulation.bin"))
    ents = bytearray(M.load(db, "CompetitionEntry.bin"))

    def drop_cid(rows, rec, reader, cid):
        for o in range(len(rows) - rec, -1, -rec):
            if reader(rows, o) == cid:
                del rows[o : o + rec]

    added = []
    for group, (name, slot, cid, reg, region, _gid) in GROUPS.items():
        teams = cty_by_group[group]
        if not teams:
            continue
        # A resumed build already carries these three competitions; rebuild them
        # from the current team lists instead of failing on the duplicate id.
        for rows, rec, reader in (
            (comp, M.COMP, M.comp_cid),
            (regs, M.REG, M.reg_cid),
            (ents, M.ENT, M.ent_cid),
        ):
            drop_cid(rows, rec, reader, cid)
        M.add_league(
            comp,
            regs,
            ents,
            cid,
            reg,
            M.enc_region(region),
            name,
            "FL_NATG%d" % group,
            teams,
            tier=1,
            quiet=True,
        )
        added.append((reg, cid, slot, group, region, len(teams), name))

    open(cty_path, "wb").write(pesdb.wesys_pack(bytes(cty)))
    open(team_path, "wb").write(pesdb.wesys_pack(bytes(team)))
    open(player_path, "wb").write(pesdb.wesys_pack(bytes(player)))
    open(assign_path, "wb").write(pesdb.wesys_pack(bytes(assign)))
    for name, blob in (
        ("Competition.bin", comp),
        ("CompetitionRegulation.bin", regs),
        ("CompetitionEntry.bin", ents),
    ):
        open(os.path.join(db, name), "wb").write(pesdb.wesys_pack(bytes(blob)))

    with open(world, "r", encoding="utf-8-sig", newline="") as f:
        ending = "\r\n" if "\r\n" in f.read(4096) else "\n"
        f.seek(0)
        lines = f.read().splitlines()
    for reg, cid, slot, group, region, n, name in added:
        lines = [l for l in lines if not l.startswith("league %d " % reg)]
        lines.append(
            "league %d cid=%d region=%d country=%d conf=0 slot=%d tier=0 promote=0 "
            "demote=0 clubs=%d legs=1 kickoff=166 name=%s"
            % (reg, cid, region, GROUPS[group][5], slot, n, name)
        )
    # The game line carries the table sizes used by the caps report.
    for i, line in enumerate(lines):
        if not line.startswith("game "):
            continue
        for key, extra in (("teams", len(todo)), ("players", NATION_SIZE * len(todo))):
            m = re.search(r"\b%s=(\d+)" % key, line)
            if m:
                line = (
                    line[: m.start(1)] + str(int(m.group(1)) + extra) + line[m.end(1) :]
                )
        lines[i] = line
        break
    # Patch the confgroups line: these slots and regions belong to groups 6/7/8
    # and have no country row, so their teams are listed directly under the group.
    for i, line in enumerate(lines):
        m = re.match(r"^confgroups (.*)$", line)
        if not m:
            continue
        rest = m.group(1)
        if "slots=" not in rest:
            continue
        new_slots = {a[2]: a[3] for a in added}
        new_regions = {a[4]: a[3] for a in added}

        def rewrite(key, drop, add=None):
            nonlocal rest
            mm = re.search(r"\b%s=([^ ]*)" % key, rest)
            if not mm:
                return
            kept = [
                p
                for p in mm.group(1).split(",")
                if p and int(p.split(":")[0]) not in drop
            ]
            kept.extend("%d:%d" % (k, v) for k, v in sorted((add or {}).items()))
            rest = rest[: mm.start(1)] + ",".join(kept) + rest[mm.end(1) :]

        rewrite("slots", set(new_slots), new_slots)
        rewrite("regions", set(new_regions), new_regions)
        rewrite("countries", set(new_slots))
        lines[i] = "confgroups " + rest
        break
    for i, line in enumerate(lines):
        if not line.startswith("confnames "):
            continue
        present = {
            int(p.split(":", 1)[0])
            for p in line[len("confnames ") :].split("|")
            if ":" in p
        }
        extra = [
            "%d:%s" % (fid, name.title())
            for name, fid, _group in todo
            if fid not in present
        ]
        extra.extend(
            "%d:%s" % (gid, GROUPS[g][0])
            for g, gid in ((6, 401), (7, 402), (8, 403))
            if gid not in present
        )
        if extra:
            lines[i] = line + "|" + "|".join(extra)
        break
    with open(world, "w", encoding="utf-8", newline="") as f:
        f.write(ending.join(lines) + ending)

    install_flags(os.path.dirname(world), team, log=log)
    log(
        "national groups: +%d teams, %d players, %d leagues (%s)"
        % (
            len(todo),
            NATION_SIZE * len(todo),
            len(added),
            ", ".join("%s %d" % (a[6], a[5]) for a in added),
        )
    )
    return len(todo)
