"""Add the Oceania, No-FIFA and CONIFA national-team groups to the built world.

The three groups are Select Team first-level rows served by fl26confgroups.dll
(groups 6, 7 and 8).  Each is a real league (CompetitionRegulation type 4)
whose entries are national teams, on a slot fl26clubs.lua serves.  The teams are
cloned from an existing national squad of their confederation with an exclusive
26-player roster (three keepers), as add_missing_nations() does for the 70
Countries without a team.  Nothing here reuses an orphaned player id.
"""

import os
import re

import lbplayers as P
import leaguebuilder as B
import mkleague as M
import pesdb
import playeredit as E

# name, free Country.bin flag id, Select Team group (6 Oceania, 7 No-FIFA, 8 CONIFA)
NATIONS = [
    # Oceania (non-FIFA)
    ("WALLIS AND FUTUNA", 248, 6),
    ("NIUE", 249, 6),
    # No-FIFA (Caribbean, Pacific and Africa)
    ("MARTINIQUE", 96, 7),
    ("GUADELOUPE", 97, 7),
    ("FRENCH GUIANA", 99, 7),
    ("SAINT MARTIN", 100, 7),
    ("SINT MAARTEN", 101, 7),
    ("BONAIRE", 102, 7),
    ("HAWAII", 251, 7),
    ("MAYOTTE", 185, 7),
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
    ("AYMARA", 260, 8),  # reuses row 260 ("Otros", no team) to stay at 255 rows
]

GROUPS = {
    6: ("Oceania", 850, 1294, 1900, 250),
    7: ("No-FIFA", 851, 1295, 1901, 251),
    8: ("CONIFA", 852, 1296, 1902, 252),
}
NATION_SIZE, KEEPERS = 26, 3
WORLD = "_FL26SouthAmerica"
C_NAMES = list(range(148, 1420 - 69, 70)) + [288]
FLAG_SOURCE = {"AYMARA": 247}  # Wiphala was fetched under the old id


def install_flags(world_dir, team, log=print):
    """Write each country's flag and each new national team's emblem into the world."""
    src = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sider", "flags"
    )
    if not os.path.isdir(src):
        log("national groups: no flag sources in %s" % src)
        return
    import mkcountryflag as CF

    by_name = {
        name.upper(): (fid, FLAG_SOURCE.get(name, fid)) for name, fid, _g in NATIONS
    }
    for name, fid, _group in NATIONS:
        old = FLAG_SOURCE.get(name, fid)
        path = os.path.join(src, "flag_%03d.png" % old)
        if os.path.isfile(path):
            CF.write_flag(path, world_dir, fid)
    written = 0
    for o in range(0, len(team), E.T_REC):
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
        tid = int.from_bytes(team[o + E.T_ID : o + E.T_ID + 4], "little")
        CF.write_emblem(path, world_dir, tid)
        written += 1
    log("national groups: flags and emblems written for %d teams" % written)


def _abbr(name):
    return ("".join(c for c in name.upper() if c.isalpha()) + "XXX")[:3]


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
    have = {
        ((int.from_bytes(cty[o : o + 4], "little") >> 10) & 0x1FF)
        for o in range(0, len(cty), 1420)
    }
    existing_names = {
        cty[o + off : o + off + 70].split(b"\0")[0].decode("utf-8", "replace").upper()
        for o in range(0, len(cty), 1420)
        for off in C_NAMES
        if o + off + 70 <= len(cty)
    }
    todo = [
        n
        for n in NATIONS
        if n[0] not in existing_names and (n[1] not in have or n[1] == 260)
    ]
    if len(cty) // 1420 + len([n for n in todo if n[1] not in have]) > 255:
        raise B.BuildError(
            "national groups: the Country.bin table would exceed 255 rows"
        )
    if not todo:
        log("national groups: all %d teams already present" % len(NATIONS))
        return 0

    team = bytearray(pesdb.wesys_unpack(open(team_path, "rb").read()))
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
    cty_by_group = {6: [], 7: [], 8: []}
    for name, fid, group in todo:
        row = bytearray(c_tpl)
        blob = (int.from_bytes(row[0:4], "little") & ~(0x1FF << 10)) | (fid << 10)
        row[0:4] = blob.to_bytes(4, "little")
        for off in C_NAMES:
            b = name.upper().encode("utf-8")[:69]
            row[off : off + 70] = b + bytes(70 - len(b))
        if fid in have:
            for o in range(0, len(cty), 1420):
                if ((int.from_bytes(cty[o : o + 4], "little") >> 10) & 0x1FF) == fid:
                    cty[o : o + 1420] = row
                    break
            else:
                raise B.BuildError("national groups: country row %d not found" % fid)
        else:
            cty += row

        tpl_o, tpl_rows = templates[(fid + group) % len(templates)]
        tid = next_id(tid_next, used_tids)
        cty_by_group[group].append(tid)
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
        old = int.from_bytes(trow[0x46:0x48], "little")
        trow[0x46:0x48] = ((old & ~(0x1FF << 2)) | (fid << 2)).to_bytes(2, "little")
        trow[0x53] |= 0x80
        team += trow

        gks = [ai for ai in tpl_rows if is_keeper(pid_of(ai))][:KEEPERS]
        gk_set = set(gks)
        picks = (
            gks + [ai for ai in tpl_rows if ai not in gk_set][: NATION_SIZE - len(gks)]
        )
        for ai in picks:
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
            p[E.P_NAME : E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(
                "%s %02d" % (name, len(cty_by_group[group]) % NATION_SIZE + 1)
            )
            E.setf(p, "Nationality", fid)
            player += p
            pids[pid] = len(player) - E.P_REC

    order = sorted(
        range(0, len(player), E.P_REC),
        key=lambda o: int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little"),
    )
    player = bytearray(b"".join(bytes(player[o : o + E.P_REC]) for o in order))

    comp = bytearray(M.load(db, "Competition.bin"))
    regs = bytearray(M.load(db, "CompetitionRegulation.bin"))
    ents = bytearray(M.load(db, "CompetitionEntry.bin"))
    added = []
    for group, (name, slot, cid, reg, region) in GROUPS.items():
        teams = cty_by_group[group]
        if not teams:
            continue
        if cid in {M.comp_cid(comp, i) for i in range(0, len(comp), M.COMP)}:
            raise B.BuildError("national groups: competition id %d taken" % cid)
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
            "league %d cid=%d region=%d country=200 conf=0 slot=%d tier=1 promote=0 "
            "demote=0 clubs=%d legs=1 kickoff=166 name=%s"
            % (reg, cid, region, slot, n, name)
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
