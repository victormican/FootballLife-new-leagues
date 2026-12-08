r"""Add regional/historical, CONIFA, No-FIFA and youth Select Team nations.

Run by build_world_combined.py after add_national_groups.apply().  Every team is a
national-team container with its own 26/3 roster, Select Team slot and flag.  The
world file's confgroups line puts each slot in a group: 9 "Regionales e
históricas", 10 "Selecciones Sub".  confnames carries both names
("Spanish/English"); inside group 10 every FIFA country is a row of its own
holding its Sub-15/17/20/23 teams.  The widened fl26confgroups.dll reads both
names; the language comes from SiderAddons\modules\fl26lang.txt ("es" or "en").
"""

import os
import re

import lbplayers as P
import leaguebuilder as B
import mkleague as M
import pesdb
import playeredit as E

WORLD = "_FL26SouthAmerica"

# (Spanish, English, flag id, group).  Group 9 is "Regionales e históricas";
# group 10 holds the four youth sides of every FIFA country.  Country.bin is
# at its 255-row hard limit: every id here is rowless.
NATIONS = [
    ("Andalucía", "Andalusia", 261, 9),
    ("Asturias", "Asturias", 262, 9),
    ("Cantabria", "Cantabria", 263, 9),
    ("Islas Canarias", "Canary Islands", 264, 9),
    ("Islas Baleares", "Balearic Islands", 265, 9),
    ("Aragón", "Aragon", 266, 9),
    ("Navarra", "Navarre", 267, 9),
    ("Comunidad Valenciana", "Valencia", 268, 9),
    ("Murcia", "Murcia", 269, 9),
    ("Extremadura", "Extremadura", 270, 9),
    ("Castilla y León", "Castile and León", 271, 9),
    ("Castilla-La Mancha", "Castile-La Mancha", 272, 9),
    ("La Rioja", "La Rioja", 273, 9),
    ("Madrid", "Madrid", 274, 9),
    ("Székelyfold", "Székely Land", 275, 8),
    ("Kárpátalja", "Kárpátalja", 276, 8),
    ("Armenia Occidental", "Western Armenia", 277, 8),
    ("Condado de Niza", "County of Nice", 278, 8),
    ("Raetia", "Raetia", 279, 8),
    ("Chameria", "Chameria", 280, 8),
    ("República Popular de Donetsk", "Donetsk PR", 281, 8),
    ("República Popular de Luhansk", "Luhansk PR", 282, 8),
    ("Délvidék", "Délvidék", 283, 8),
    ("Felvidék", "Felvidék", 284, 8),
    ("Franconia", "Franconia", 285, 8),
    ("Skåneland", "Skåneland", 286, 8),
    ("Isla de Elba", "Elba Island", 287, 8),
    ("Heligoland", "Heligoland", 288, 8),
    ("Cantón del Tesino", "Canton Ticino", 289, 8),
    ("Islas Marianas del Norte", "Northern Mariana Islands", 290, 7),
    ("Kiribati", "Kiribati", 291, 7),
    ("Tuvalu", "Tuvalu", 292, 7),
    ("Palau", "Palau", 293, 7),
    ("Micronesia", "Micronesia", 294, 7),
    ("Islas Marshall", "Marshall Islands", 295, 7),
    ("Nauru", "Nauru", 296, 7),
    ("Tokelau", "Tokelau", 297, 7),
    ("Isla Norfolk", "Norfolk Island", 298, 7),
    ("Bougainville", "Bougainville", 299, 7),
    ("Ciudad del Vaticano", "Vatican City", 300, 7),
    ("Islas Åland", "Åland Islands", 301, 7),
    ("Agro Pontino FA", "Agro Pontino FA", 321, 8),
    ("Cumann Sacair Gaeilge", "Irish Travellers", 322, 8),
    ("Rouet-Provenza", "Rouet-Provence", 323, 8),
    ("Carnia", "Carnia", 324, 8),
    ("Mariya", "Mariya", 325, 8),
    ("Cachemira", "Kashmir", 326, 8),
    ("Girl Power FA", "Girl Power FA", 327, 8),
    ("Hmong", "Hmong", 328, 8),
    ("Khalistan FA", "Khalistan FA", 329, 8),
    ("Iniciativa de fútbol para refugiados palestinos", "Palestine Refugees Football Initiative", 330, 8),
    ("Panjab", "Punjab", 331, 8),
    ("Rojava", "Rojava", 332, 8),
    ("Turquestán Oriental", "East Turkestan", 333, 8),
    ("Coreanos en Japón", "Koreans in Japan", 334, 8),
    ("Karen", "Karen", 335, 8),
    ("Lazistán", "Lazistan", 336, 8),
    ("Pakistán All Stars", "Pakistan All Stars", 337, 8),
    ("Pueblo Arameo", "Aramean People", 338, 8),
    ("Pueblo Lezguino", "Lezgian People", 339, 8),
    ("Pueblo Rohinyá", "Rohingya People", 340, 8),
    ("Cabilia", "Kabylia", 341, 8),
    ("Ni-Wakati Sports FC", "Ni-Wakati Sports FC", 342, 8),
    ("Barotselandia", "Barotseland", 343, 8),
    ("Barāwe", "Barawe", 344, 8),
    ("Biafra", "Biafra", 345, 8),
    ("Darfur", "Darfur", 346, 8),
    ("Katanga", "Katanga", 347, 8),
    ("Somalilandia", "Somaliland", 348, 8),
    ("Sotho", "Sotho", 349, 8),
    ("Yoruba", "Yoruba", 350, 8),
    ("Consejo de Deportes Indígenas de Alberta", "Alberta Indigenous Sports Council", 351, 8),
    ("SNBM (Balompié Mexicano)", "SNBM", 352, 8),
    ("Pueblo Guna", "Guna People", 353, 8),
    ("Aimara", "Aymara", 354, 8),
    ("São Paulo", "São Paulo", 355, 8),
    ("Comunidad Armenia Argentina", "Argentinian Armenian Community", 356, 8),
    ("Maule Sur", "Maule Sur", 357, 8),
    ("Surrey", "Surrey", 358, 12),
    ("All Black FC Hong Kong", "All Black FC Hong Kong", 359, 12),
    ("California", "California", 360, 12),
    ("Kuskatan", "Kuskatan", 361, 12),
]

GROUPS = {
    6: ("Oceania", "Oceania", 850, 226),
    7: ("No-FIFA", "No-FIFA", 851, 227),
    8: ("CONIFA", "CONIFA", 852, 228),
    9: ("Regionales e históricas", "Regional and historic", 856, 229),
    10: ("Selecciones Sub", "Youth teams", 857, 230),
    11: ("Clubes No-FIFA", "Non-FIFA Clubs", 858, 231),
    12: ("WUFA", "WUFA", 859, 232),
}
GROUP_FID = {6: 401, 7: 402, 8: 403, 9: 404, 10: 405, 11: 406, 12: 320}

SPANISH_COLORS = {
    261: ("#AA151B", "#F1BF00", "#AA151B"),
    262: ("#1B4C9C", "#FFFFFF", "#1B4C9C"),
    263: ("#FFFFFF", "#1B4C9C", "#FFFFFF"),
    264: ("#1B4C9C", "#FFFFFF", "#1B4C9C"),
    265: ("#C60B1E", "#FFC400", "#C60B1E"),
    266: ("#FFFFFF", "#1B4C9C", "#FFFFFF"),
    267: ("#C60B1E", "#FFC400", "#C60B1E"),
    268: ("#C60B1E", "#FFC400", "#C60B1E"),
    269: ("#960018", "#FFD700", "#960018"),
    270: ("#009A44", "#FFFFFF", "#009A44"),
    271: ("#C60B1E", "#F1BF00", "#C60B1E"),
    272: ("#C60B1E", "#F1BF00", "#C60B1E"),
    273: ("#C60B1E", "#F1BF00", "#C60B1E"),
    274: ("#C60B1E", "#F1BF00", "#C60B1E"),
    321: ("#87CEEB", "#FFFFFF", "#87CEEB"),
    322: ("#169B62", "#FFFFFF", "#169B62"),
    323: ("#C60B1E", "#F1BF00", "#C60B1E"),
    324: ("#009246", "#FFFFFF", "#CE2B37"),
    325: ("#FFFFFF", "#D21034", "#FFFFFF"),
    326: ("#046A38", "#FFFFFF", "#046A38"),
    327: ("#000000", "#FFFFFF", "#007A3D"),
    328: ("#CE1126", "#FFFFFF", "#002654"),
    329: ("#F4C300", "#FF671F", "#F4C300"),
    330: ("#007A3D", "#FFFFFF", "#000000"),
    331: ("#FF671F", "#FFFFFF", "#046A38"),
    332: ("#FEBD00", "#CE1126", "#078930"),
    333: ("#29ABA4", "#FFFFFF", "#29ABA4"),
    334: ("#FFFFFF", "#CD2E3A", "#FFFFFF"),
    335: ("#BE1622", "#FFFFFF", "#BE1622"),
    336: ("#FFFFFF", "#007A3D", "#FFFFFF"),
    337: ("#01411C", "#FFFFFF", "#01411C"),
    338: ("#C8102E", "#FFFFFF", "#C8102E"),
    339: ("#009B77", "#FFFFFF", "#009B77"),
    340: ("#007A3D", "#FEBD00", "#007A3D"),
    341: ("#006233", "#FFFFFF", "#D21034"),
    342: ("#FCDD09", "#CE1126", "#FCDD09"),
    343: ("#198A00", "#FFCC00", "#DC143C"),
    344: ("#4189DD", "#FFFFFF", "#4189DD"),
    345: ("#FCDD09", "#000000", "#FCDD09"),
    346: ("#CE1126", "#FFFFFF", "#007A3D"),
    347: ("#007FFF", "#FCDD09", "#007FFF"),
    348: ("#5E9C3C", "#FFFFFF", "#5E9C3C"),
    349: ("#009A44", "#FFFFFF", "#009A44"),
    350: ("#FCDD09", "#009A44", "#FCDD09"),
    351: ("#FF0000", "#FFFFFF", "#FF0000"),
    352: ("#006847", "#FFFFFF", "#CE1126"),
    353: ("#ED1C24", "#FCDD09", "#ED1C24"),
    354: ("#D52B1E", "#FCDD09", "#003893"),
    355: ("#FFFFFF", "#DA291C", "#FFFFFF"),
    356: ("#FCDD09", "#74ACDF", "#FCDD09"),
    357: ("#007A3D", "#F9E814", "#007A3D"),
    358: ("#231F20", "#FFFFFF", "#231F20"),
    359: ("#CE1148", "#FCD116", "#CE1148"),
    360: ("#FFFFFF", "#BF0D3E", "#FFFFFF"),
    361: ("#0047AB", "#FFFFFF", "#0047AB"),
}
CONTINENT_LEVEL = {
    321: ("Europa", 3), 322: ("Europa", 3), 323: ("Europa", 3), 324: ("Europa", 3),
    325: ("Europa", 3), 326: ("Asia", 3), 327: ("Asia", 3), 328: ("Asia", 3),
    329: ("Asia", 3), 330: ("Asia", 3), 331: ("Asia", 3), 332: ("Asia", 3),
    333: ("Asia", 3), 334: ("Asia", 3), 335: ("Asia", 3), 336: ("Asia", 3),
    337: ("Asia", 3), 338: ("Asia", 3), 339: ("Asia", 3), 340: ("Asia", 3),
    341: ("Africa", 3), 342: ("Africa", 3), 343: ("Africa", 3), 344: ("Africa", 3),
    345: ("Africa", 3), 346: ("Africa", 3), 347: ("Africa", 3), 348: ("Africa", 1),
    349: ("Africa", 3), 350: ("Africa", 3), 351: ("Norteamerica", 3), 352: ("Norteamerica", 3),
    353: ("Norteamerica", 3), 354: ("Sudamerica", 3), 355: ("Sudamerica", 3),
    356: ("Sudamerica", 3), 357: ("Sudamerica", 3), 358: ("Europa", 3),
    359: ("Asia", 3), 360: ("Norteamerica", 3), 361: ("Norteamerica", 3),
}
TEMPLATE_PARENT = {
    ("Europa", 1): "France", ("Europa", 2): "Republic of Ireland", ("Europa", 3): "Malta",
    ("Asia", 1): "Japan", ("Asia", 3): "Pakistan",
    ("Africa", 1): "Senegal", ("Africa", 3): "Kenya",
    ("Norteamerica", 3): "Guatemala", ("Sudamerica", 3): "Bolivia",
    ("Oceania", 3): "Vanuatu",
}
YOUTH = (
    ("Sub-15", "U15", 15),
    ("Sub-17", "U17", 17),
    ("Sub-20", "U20", 20),
    ("Sub-23", "U23", 23),
)
NATION_SIZE, KEEPERS = 26, 3
CID_BASE, REG_BASE = 1300, 10000
REGION = 222


def _db(staging):
    return os.path.join(
        staging, "SiderAddons", "livecpk", WORLD, "common", "etc", "pesdb"
    )


def _abbr(name):
    import unicodedata

    plain = "".join(
        c
        for c in unicodedata.normalize("NFKD", name.upper())
        if not unicodedata.combining(c) and c.isascii() and c.isalpha()
    )
    return (plain + "XXX")[:3]


def _line_value(line, key):
    m = re.search(r"\b%s=([^ ]*)" % key, line)
    return m.group(1) if m else ""


def _pairs(value):
    out = []
    for p in value.split(","):
        if ":" in p:
            a, b = p.split(":", 1)
            out.append((int(a), int(b)))
    return out


def _fifa(world_lines, team, confnames):
    """{fid: (English name, Spanish name, tid, template rows)} for FIFA nations."""
    conf = next((l for l in world_lines if l.startswith("confgroups ")), "")
    ctry_slots = dict(_pairs(_line_value(conf, "countries")))
    names = {}
    for p in confnames.split("|"):
        if ":" in p:
            k, v = p.split(":", 1)
            names[int(k)] = v.split("/")[0]
    by_team = {}
    for o in range(0, len(team), E.T_REC):
        if team[o + 0x53] & 0x80:
            fid = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
            tid = int.from_bytes(team[o + E.T_ID : o + E.T_ID + 4], "little")
            by_team[fid] = (o, tid)
    out = {}
    for fid, (o, tid) in sorted(by_team.items()):
        if fid not in ctry_slots.values():
            continue
        slot = next((s for s, c in ctry_slots.items() if c == fid), None)
        if slot is None:
            continue
        en = names.get(fid, "Team %d" % fid)
        es = (
            team[o + 0x170 : 0x170 + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
            or en
        )
        out[fid] = (en, es, tid, o)
    return out


def _free_slots(world_lines, count):
    # 0..122 belong to the shipped competition table: fl26comptab reads them at
    # startup and aborts the whole table when one of ours lands on an occupied
    # slot (Andalusia on 23 where the game keeps competition 4).  Start past
    # them, and past 123, which means "hidden".
    taken = {123}
    for line in world_lines:
        m = re.search(r"\bslot=(\d+)", line)
        if m:
            taken.add(int(m.group(1)))
    # ours start at fl26world.SLOT_BASE (362): the game's own lists are 0..361 and a slot of
    # theirs taken by a one-team league of ours is a native competition missing from Select Team
    return [s for s in range(362, 2048) if s not in taken][:count]


def _make_flags(world_dir, log):
    import mkcountryflag as CF
    from PIL import Image

    src = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sider", "flags"
    )
    made = 0
    for _es, _en, fid, _g in NATIONS:
        colors = SPANISH_COLORS.get(fid)
        if colors:
            rgb = [tuple(int(c[j : j + 2], 16) for j in (1, 3, 5)) for c in colors]
            img = Image.new("RGB", (256, 256), rgb[1])
            for i, color in enumerate(rgb):
                for y in range(i * 86, (i + 1) * 86 if i < 2 else 256):
                    for x in range(256):
                        img.putpixel((x, y), color)
            tmp = os.path.join(world_dir, "_flag_%03d.png" % fid)
            img.save(tmp)
            CF.write_flag(tmp, world_dir, fid)
            os.remove(tmp)
        else:
            base = 236 if 275 <= fid <= 289 else 200
            path = os.path.join(src, "flag_%03d.png" % base)
            if os.path.isfile(path):
                CF.write_flag(path, world_dir, fid)
            else:
                continue
        made += 1
    log("national extra: %d flags written" % made)


def _bump(line, key, extra):
    m = re.search(r"\b%s=(\d+)" % key, line)
    if not m:
        return line
    return line[: m.start(1)] + str(int(m.group(1)) + extra) + line[m.end(1) :]


def apply(staging, base, log=print):
    M.CID_WIDE = True
    db = _db(staging)
    world = os.path.join(staging, "SiderAddons", "livecpk", WORLD, "fl26world.txt")
    if not os.path.isfile(world):
        raise B.BuildError("national extra: no world file at " + world)
    with open(world, "r", encoding="utf-8-sig", newline="") as f:
        ending = "\r\n" if "\r\n" in f.read(4096) else "\n"
        f.seek(0)
        lines = f.read().splitlines()

    team_path, player_path = (
        os.path.join(db, "Team.bin"),
        os.path.join(db, "Player.bin"),
    )
    assign_path = os.path.join(db, "PlayerAssignment.bin")
    team = bytearray(pesdb.wesys_unpack(open(team_path, "rb").read()))
    player = bytearray(pesdb.wesys_unpack(open(player_path, "rb").read()))
    assign = bytearray(pesdb.wesys_unpack(open(assign_path, "rb").read()))
    confnames = next(
        (l[len("confnames ") :] for l in lines if l.startswith("confnames ")), ""
    )
    fifa = _fifa(lines, team, confnames)

    moves = {}
    for i in range(0, len(assign), 16):
        moves.setdefault(int.from_bytes(assign[i + 8 : i + 12], "little"), []).append(i)
    pids = {
        int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little"): o
        for o in range(0, len(player), E.P_REC)
    }
    roster_cache = {}

    def roster(tid):
        if tid not in roster_cache:
            rows = moves.get(tid, [])
            roster_cache[tid] = (
                [
                    ai
                    for ai in rows
                    if E.getf(
                        player[
                            pids[int.from_bytes(assign[ai + 4 : ai + 8], "little")] :
                        ],
                        "Registered Position",
                    )
                    == 0
                ],
                rows,
            )
        return roster_cache[tid]

    used_tids = {
        int.from_bytes(team[o + E.T_ID : o + E.T_ID + 4], "little")
        for o in range(0, len(team), E.T_REC)
    }
    used_alts = {
        int.from_bytes(team[o : o + 4], "little") for o in range(0, len(team), E.T_REC)
    }
    tid_next, alt_next = max(used_tids) + 1, max(used_alts) + 1
    eid_next = max(
        int.from_bytes(assign[i : i + 4], "little") for i in range(0, len(assign), 16)
    )
    free_pids = [i for i in range(1, P.PID_MAX + 1) if i not in pids]

    def next_id(counter, used):
        while counter[0] in used:
            counter[0] += 1
        got = counter[0]
        used.add(got)
        counter[0] += 1
        return got

    fallback = next(iter(moves.values()))
    created = []  # (tid, es, en, fid, group, parent_fid)

    counter_tid = [max(used_tids) + 1]
    counter_alt = [max(used_alts) + 1]
    counter_eid = [eid_next]

    created_ages = {}

    def clone(es, en, fid, group, parent_fid, tpl_o, age=None, abbr=None):
        tid = next_id(counter_tid, used_tids)
        row = bytearray(team[tpl_o : tpl_o + E.T_REC])
        row[E.T_ID : E.T_ID + 4] = tid.to_bytes(4, "little")
        row[0x0C:0x10] = next_id(counter_alt, used_alts).to_bytes(4, "little")
        for s in range((E.T_REC - E.T_NAME) // 70):
            off = E.T_NAME + s * 70
            b = en.upper().encode("utf-8")[:69]
            row[off : off + 70] = b + bytes(70 - len(b))
        if isinstance(abbr, (bytes, bytearray)):
            code = bytes(abbr)[: B.W.T_ABBR_LEN]
        else:
            code = (abbr or _abbr(en)).encode("ascii")[: B.W.T_ABBR_LEN]
        row[B.W.T_ABBR : B.W.T_ABBR + B.W.T_ABBR_LEN] = code.ljust(
            B.W.T_ABBR_LEN, b"\0"
        )
        row[B.W.T_ABBR + B.W.T_ABBR_LEN] = 0
        old = int.from_bytes(row[0x46:0x48], "little")
        row[0x46:0x48] = ((old & ~(0x1FF << 2)) | (fid << 2)).to_bytes(2, "little")
        row[0x53] |= 0x80
        team.extend(row)

        # The template's own roster is taken from the parent team's id.
        parent_tid = int.from_bytes(team[tpl_o + E.T_ID : E.T_ID + 4], "little")
        keepers, rows = roster(parent_tid)
        if not rows:
            rows, keepers = fallback, []
        picks = (keepers[:KEEPERS] + [ai for ai in rows if ai not in keepers])[
            :NATION_SIZE
        ]
        for ji, ai in enumerate(picks):
            pid = free_pids.pop(0)
            old_pid = int.from_bytes(assign[ai + 4 : ai + 8], "little")
            src = pids[old_pid]
            a = bytearray(assign[ai : ai + 16])
            counter_eid[0] += 1
            a[0:4] = counter_eid[0].to_bytes(4, "little")
            a[4:8] = pid.to_bytes(4, "little")
            a[8:12] = tid.to_bytes(4, "little")
            assign.extend(a)
            p = bytearray(player[src : src + E.P_REC])
            p[E.P_ID : E.P_ID + 4] = pid.to_bytes(4, "little")
            p[E.P_NAME : E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(
                "%s %02d" % (en, ji + 1)
            )
            E.setf(p, "Nationality", fid)
            if age is not None:
                E.setf(p, "Age", age)
            player.extend(p)
            pids[pid] = len(player) - E.P_REC
        created.append((tid, es, en, fid, group, parent_fid))
        if age is not None:
            created_ages[tid] = age
        return tid

    template_o = {}
    for fid, (_en, _es, tid, o) in fifa.items():
        template_o[tid] = o
    fallback_o = next(iter(template_o.values()))
    parent_by_name = {}
    for part in confnames.split("|"):
        if ":" in part:
            kk, vv = part.split(":", 1)
            if kk.strip().isdigit():
                for side in vv.split("/"):
                    parent_by_name.setdefault(side.strip().lower(), int(kk))

    def parent_o_for(fid):
        cl = CONTINENT_LEVEL.get(fid)
        if not cl:
            return fallback_o
        pfid = parent_by_name.get((TEMPLATE_PARENT.get(cl) or "").lower())
        ptid = fifa.get(pfid, (None, None, None, None))[2] if pfid else None
        return template_o.get(ptid, fallback_o)

    for es, en, fid, group in NATIONS:
        clone(es, en, fid, group, None, parent_o_for(fid))
    for fid, (en, es, tid, _o) in sorted(fifa.items()):
        for es_y, en_y, age in YOUTH:
            yfid = fid
            tpl_o = template_o.get(tid, fallback_o)
            clone(
                "%s %s" % (es, es_y),
                "%s %s" % (en, en_y),
                yfid,
                10,
                fid,
                tpl_o,
                age,
                team[tpl_o + B.W.T_ABBR : tpl_o + B.W.T_ABBR + B.W.T_ABBR_LEN],
            )

    order = sorted(
        range(0, len(player), E.P_REC),
        key=lambda o: int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little"),
    )
    player = bytearray(b"".join(bytes(player[o : o + E.P_REC]) for o in order))

    comp = bytearray(M.load(db, "Competition.bin"))
    regs = bytearray(M.load(db, "CompetitionRegulation.bin"))
    ents = bytearray(M.load(db, "CompetitionEntry.bin"))
    taken_cids = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    taken_regs = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), M.REG)
    }
    cids = (c for c in range(CID_BASE, M.CID_LIMIT) if c not in taken_cids)
    regs_free = (r for r in range(REG_BASE, 60000) if r not in taken_regs)

    def make_league(name, code, teams, reg, slot):
        cid, rid = next(cids), next(regs_free)
        M.add_league(
            comp, regs, ents, cid, rid, M.enc_region(reg),
            name, code, list(teams), tier=1, quiet=True,
        )
        return cid, rid

    free_slots = _free_slots(lines, len(created) + 3)  # 9/10/11: three group heads
    print(
        "national extra: %d creations, %d free slots (need %d)"
        % (len(created), len(free_slots), len(created) + 2),
        flush=True,
    )
    slots = iter(free_slots)
    slot_of_tid = {}
    own_leagues = os.environ.get("FL26_NATIONAL_LEAGUES", "0") == "1"
    if own_leagues:
        for i, (tid, es, en, fid, group, parent) in enumerate(created):
            s = next(slots)
            slot_of_tid[tid] = s
            cid, rid = make_league(en, "FL_NX%d" % i, [tid], REGION, s)
            lines.append(
                "league %d cid=%d region=%d country=%d conf=0 slot=%d tier=0 promote=0 "
                "demote=0 clubs=1 legs=1 kickoff=166 name=%s"
                % (rid, cid, REGION, fid, s, en)
            )
    else:
        # a national team is listed by its country: it needs no competition of its own, and a
        # one-team "league" per selection is what took the game's own slots (the Premier League
        # turned into "Navarre").  The teams stay; the leagues and their slots do not.
        log(
            "national extra: the %d selections get no league of their own (FL26_NATIONAL_LEAGUES=0)"
            % len(created)
        )
    heads = {}
    for g in (9, 10, 11) if own_leagues else ():
        es, en, _old_head, reg = GROUPS[g]
        head_slot = next(slots)
        # `reg` is the group's region id (229/230), not a regulation id.
        GROUPS[g] = (es, en, head_slot, reg)
        heads[g] = head_slot
        cid, rid = make_league(en, "FL_NXG%d" % g, [], reg, head_slot)
        lines.append(
            "league %d cid=%d region=%d country=%d conf=0 slot=%d tier=0 promote=0 "
            "demote=0 clubs=0 legs=1 kickoff=166 name=%s"
            % (rid, cid, reg, GROUP_FID[g], head_slot, en)
        )
    for i, line in enumerate(lines):
        if line.startswith("confgroups ") and " heads=" in line:
            m = re.search(r"\bheads=([^ ]*)", line)
            pairs = [p for p in m.group(1).split(",") if p]
            for g, s in heads.items():
                pairs = [p for p in pairs if not p.startswith("%d:" % g)]
                pairs.append("%d:%d" % (g, s))
            lines[i] = line[: m.start(1)] + ",".join(pairs) + line[m.end(1) :]
    log("national extra: %d separate selection slots" % (len(slot_of_tid) + 3))

    open(team_path, "wb").write(pesdb.wesys_pack(bytes(team)))
    open(player_path, "wb").write(pesdb.wesys_pack(bytes(player)))
    open(assign_path, "wb").write(pesdb.wesys_pack(bytes(assign)))
    for name, blob in (
        ("Competition.bin", comp),
        ("CompetitionRegulation.bin", regs),
        ("CompetitionEntry.bin", ents),
    ):
        open(os.path.join(db, name), "wb").write(pesdb.wesys_pack(bytes(blob)))

    _rewrite_lines(lines, created, slot_of_tid, fifa)
    for i, line in enumerate(lines):
        if line.startswith("game "):
            lines[i] = _bump(
                _bump(line, "teams", len(created)),
                "players",
                NATION_SIZE * len(created),
            )
            break
    open(world, "w", encoding="utf-8", newline="").write(ending.join(lines) + ending)
    _make_flags(os.path.dirname(world), log)
    log(
        "national extra: +%d teams (%d youth), %d players"
        % (len(created), len(created) - len(NATIONS), NATION_SIZE * len(created))
    )
    return len(created)


def _rewrite_lines(lines, created, slot_of_tid, fifa):
    conf_i = next((i for i, l in enumerate(lines) if l.startswith("confgroups ")), None)
    names_i = next((i for i, l in enumerate(lines) if l.startswith("confnames ")), None)
    if conf_i is None:
        return
    line = lines[conf_i]
    group_of_slot = {}
    country_of_slot = {}
    for _tid, _es, _en, fid, group, _parent in created:
        s = slot_of_tid.get(_tid)
        if s is not None:
            group_of_slot[s] = group
            country_of_slot[s] = fid
    for g in (9, 10, 11):
        _es, _en, slot, _reg = GROUPS[g]
        group_of_slot[slot] = g
        country_of_slot[slot] = GROUP_FID[g]
    region_of_group = {
        reg: g for g, (_es, _en, _slot, reg) in GROUPS.items() if g in (9, 10, 11)
    }
    for key, mapping in (
        ("slots", group_of_slot),
        ("regions", region_of_group),
        ("countries", country_of_slot),
    ):
        mm = re.search(r"\b%s=([^ ]*)" % key, line)
        if mm:
            pairs = [(s, g) for s, g in _pairs(mm.group(1)) if s not in mapping]
            pairs += sorted(mapping.items())
            line = (
                line[: mm.start(1)]
                + ",".join("%d:%d" % p for p in pairs)
                + line[mm.end(1) :]
            )
    lines[conf_i] = line

    names = []
    present = set()
    if names_i is not None:
        for part in lines[names_i][len("confnames ") :].split("|"):
            if ":" in part:
                present.add(int(part.split(":", 1)[0]))

    def add_name(fid, es, en):
        if fid in present:
            return
        present.add(fid)
        names.append("%d:%s/%s" % (fid, es, en))

    for _tid, es, en, fid, _g, _p in created:
        add_name(fid, es, en)
    for g, (es, en, _s, _r) in GROUPS.items():
        add_name(GROUP_FID[g], es, en)
    if names_i is None:
        lines.append("confnames " + "|".join(names))
    elif names:
        lines[names_i] += "|" + "|".join(names)
