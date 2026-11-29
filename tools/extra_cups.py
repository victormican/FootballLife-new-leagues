r"""Add the national-team cups and the missing Brazilian club cups after a Build.

    import extra_cups as XC
    XC.apply(pl, world, base)

The game ships the World Cup, EURO, Copa America, Asian Cup and AFCON, but not the
Gold Cup, the ASEAN Cup, the OFC Nations Cup, the Finalissima or either Nations
League.  Those six are made here as fl26swiss cups (``ccup`` lines): the tables
come from mkccup, the field is given by ``clubs=`` with real national team ids,
and the roles of the regulation rows are switched to the game's own
``natgroups`` / ``natknockout``.  Brazil's shipped Copa do Brasil is refilled
with this world's clubs, and the North-East and state cups it never had are made
the same way.  Nothing shipped is deleted.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import leaguebuilder as B
import mkleague as M
import pesdb
import playeredit as E

# (name, code, confederation, country ids, groups, fill day, round days, like)
# groups 0 means a straight knockout; ``like`` is the FA Cup's single-match row.
NATIONAL_CUPS = [
    (
        "Concacaf Gold Cup",
        "FL_GOLDCUP",
        6,
        (
            135,
            110,
            124,
            112,
            121,
            128,
            119,
            122,
            116,
            120,
            133,
            113,
            115,
            127,
            139,
            140,
        ),
        4,
        177,
        (180, 187, 194, 201, 208, 215),
        None,
    ),
    (
        "UEFA Nations League",
        "FL_UEFANL",
        2,
        (
            236,
            208,
            210,
            215,
            204,
            228,
            224,
            197,
            200,
            238,
            203,
            194,
            226,
            237,
            227,
            202,
        ),
        4,
        247,
        (250, 257, 264, 271, 278, 285),
        None,
    ),
    (
        "Concacaf Nations League",
        "FL_CONCACAFNL",
        6,
        (135, 110, 124, 112, 128, 121, 122, 119),
        2,
        247,
        (250, 257, 264, 271, 278, 285),
        None,
    ),
    (
        "ASEAN Cup",
        "FL_ASEAN",
        3,
        (36, 38, 10, 21, 32, 29, 24, 6),
        2,
        337,
        (340, 347, 354, 5, 12, 19),
        None,
    ),
    (
        "OFC Nations Cup",
        "FL_OFCNAT",
        7,
        (166, 164, 167, 165, 170, 169, 172, 168),
        2,
        147,
        (150, 154, 158, 162, 166, 170),
        None,
    ),
    (
        "Finalissima",
        "FL_FINALISSIMA",
        4,
        (144, 236),
        0,
        147,
        (150, 154, 158, 162, 166, 170),
        23,
    ),
]

# Brazilian club cups.  The teams are references "<league name>/<place>", so
# the field follows this world's clubs rather than the game's orphaned ones.
BRAZIL_CUPS = [
    (
        "Copa do Nordeste",
        "FL_NORDESTE",
        4,
        (
            ("Brasileirão Série A", 0),
            ("Brasileirão Série A", 1),
            ("Brasileirão Série B", 0),
            ("Brasileirão Série B", 1),
            ("Campeonato Baiano", 0),
            ("Campeonato Baiano", 1),
            ("Campeonato Cearense", 0),
            ("Campeonato Cearense", 1),
            ("Campeonato Pernambucano", 0),
            ("Campeonato Pernambucano", 1),
            ("Campeonato Paraibano", 0),
            ("Campeonato Paraibano", 1),
            ("Campeonato Potiguar", 0),
            ("Campeonato Potiguar", 1),
            ("Campeonato Alagoano", 0),
            ("Campeonato Alagoano", 1),
        ),
        4,
        60,
        (63, 70, 77, 84, 91, 98),
        None,
    ),
]

STATE_CUPS = (
    ("Copa Paulista", "FL_CPaulista", "Campeonato Paulista", 2, 2),
    ("Copa Rio", "FL_CRio", "Campeonato Carioca", 2, 2),
    ("Copa Mineiro", "FL_CMineiro", "Campeonato Mineiro", 2, 2),
    ("Copa Paraná", "FL_CParana", "Campeonato Paranaense", 2, 2),
    ("Copa Santa Catarina", "FL_CSC", "Campeonato Catarinense", 2, 2),
    ("Copa do Rio Grande do Sul", "FL_CRS", "Campeonato Gaucho", 2, 2),
    ("Copa Pernambuco", "FL_CPernambuco", "Campeonato Pernambucano", 2, 2),
    ("Copa Fares Lopes", "FL_CFares", "Campeonato Cearense", 2, 2),
)

NAT_ROLE_MASTER = 0x50  # natgroups / natknockout, low nibble kept
NAT_ROLE_KNOCKOUT = 0x70


def _db(world):
    return os.path.join(world, "common", "etc", "pesdb")


def _nation_ids(db):
    """{Country.bin id: the national team id} of the finished world."""
    raw = pesdb.wesys_unpack(open(os.path.join(db, "Team.bin"), "rb").read())
    out = {}
    for o in range(0, len(raw), E.T_REC):
        if not raw[o + 0x53] & 0x80:
            continue
        fid = (int.from_bytes(raw[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
        tid = int.from_bytes(raw[o + E.T_ID : o + E.T_ID + 4], "little")
        out.setdefault(fid, tid)
    return out


def _entries_by_cid(db):
    """{competition id: [team ids]} of the world after its leagues were built."""
    raw = pesdb.wesys_unpack(
        open(os.path.join(db, "CompetitionEntry.bin"), "rb").read()
    )
    out = {}
    for o in range(0, len(raw), M.ENT):
        out.setdefault(M.ent_cid(raw[o : o + M.ENT]), []).append(
            int.from_bytes(raw[o + M.E_TEAM : o + M.E_TEAM + 4], "little")
        )
    return out


def _league_teams(pl, db, base):
    """League names to the team ids actually in them (the plan's teams are refs)."""
    entries = _entries_by_cid(db)
    teams = {}
    leagues = [(L.get("name"), L.get("cid")) for L in pl.get("leagues") or []] + [
        (n, cid) for _r, cid, n, _t in B.game_leagues(base)
    ]
    for name, cid in leagues:
        if cid is None:
            continue
        ids = list(entries.get(cid) or [])
        if ids:
            teams.setdefault(str(name or "").strip().lower(), ids)
    return teams


def _resolve(refs, teams, log):
    """A reference is a team id or ``<league>/<place>``; skip ones this world lacks."""
    out = []
    for ref in refs:
        if isinstance(ref, int):
            tid = ref
        elif isinstance(ref, (tuple, list)) and len(ref) == 2:
            ids = teams.get(str(ref[0]).strip().lower()) or []
            idx = int(ref[1])
            if idx >= len(ids):
                continue
            tid = ids[idx]
        else:
            name, _sep, place = str(ref).rpartition("/")
            ids = teams.get(name.strip().lower()) or []
            idx = int(place) if place.isdigit() else 0
            if idx >= len(ids):
                continue
            tid = ids[idx]
        if tid and tid not in out:
            out.append(tid)
    return out


def _cup_spec(name, code, conf, field, groups, fill, days, host_rid, like=None):
    n = 4 * groups if groups else len(field)
    return {
        "name": name,
        "code": code,
        "conf": conf,
        "groups": groups,
        "entry": [(host_rid, i + 1) for i in range(n)],
        "opts": {
            "fill": fill,
            "national": 1,
            "days": list(days),
            "clubs": list(field),
        },
        "like": like,
    }


def _ids_path(world):
    return os.path.join(os.path.dirname(os.path.dirname(world)), "extra-cup-ids.json")


def _make_cups(specs, world, pl, log):
    """Build the specs the tables do not have yet, then wire them in one pass."""
    db = _db(world)
    comp = M.load(db, "Competition.bin")
    have = {
        M.code_of(comp[i * M.COMP : (i + 1) * M.COMP])
        for i in range(len(comp) // M.COMP)
    }
    new = [s for s in specs if s["code"] not in have]
    if not new:
        log("extra cups: all %d already in the world" % len(specs))
        return 0
    for s in new:
        like = s.pop("like", None)
        if like:
            # continental() passes opts["like"] to mkccup as its 10th field.
            s["opts"]["like"] = like
    path = _ids_path(world)
    saved = {}
    if os.path.isfile(path):
        try:
            import json

            saved = json.load(open(path, encoding="utf-8"))
        except (ValueError, OSError):
            saved = {}
    want = {**saved, **(pl.get("cup_ids") or {})}
    lines = B.continental(new, world, db, log, None, want, pl.get("low_cids"))
    _national_roles(db, new, log)
    _wire(world, lines, log)
    for s in new:
        ids = {k: s[k] for k in ("cid", "reg", "ko") if k in s}
        pl.setdefault("cup_ids", {})["ccup:" + s["code"]] = ids
        saved["ccup:" + s["code"]] = ids
    if saved:
        import json

        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(saved, f)
    log("extra cups: added %d of %d" % (len(new), len(specs)))
    return len(new)


def _national_roles(db, cups, log):
    """Give the new cups' stages the national-team role, not the club role."""
    path = os.path.join(db, "CompetitionRegulation.bin")
    raw = bytearray(pesdb.wesys_unpack(open(path, "rb").read()))
    cids = {c["cid"] for c in cups}
    changed = 0
    for o in range(0, len(raw), M.REG):
        if M.reg_cid(raw[o : o + M.REG]) not in cids:
            continue
        role = NAT_ROLE_KNOCKOUT if raw[o + 0x09] == 3 else NAT_ROLE_MASTER
        raw[o + 0x0D] = (raw[o + 0x0D] & 0x0F) | role
        changed += 1
    if changed:
        open(path, "wb").write(pesdb.wesys_pack(bytes(raw)))
    log("extra cups: national roles on %d stages" % changed)


def _wire(world, lines, log):
    """Append the ccup lines the cups need to be drawn and dated in Master League."""
    path = os.path.join(world, "fl26world.txt")
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        ending = "\r\n" if "\r\n" in f.read(4096) else "\n"
        f.seek(0)
        rows = f.read().splitlines()
    names = {l.split(" name=", 1)[-1] for l in lines}
    rows = [
        l
        for l in rows
        if not l.startswith("ccup ") or l.split(" name=", 1)[-1] not in names
    ]
    at = next(
        (i + 1 for i, l in enumerate(rows) if l.startswith("cupdraw ")), len(rows)
    )
    rows[at:at] = lines
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(ending.join(rows) + ending)
    log("extra cups: wired %d ccup lines" % len(lines))


def _fix_copa_do_brasil(world, teams, base, log):
    """The shipped cup still lists the game's orphaned teams; fill it with ours."""
    db = _db(world)
    path = os.path.join(db, "CompetitionEntry.bin")
    raw = bytearray(pesdb.wesys_unpack(open(path, "rb").read()))
    entries = _entries_by_cid(db)
    native = {n.lower(): cid for _r, cid, n, _t in B.game_leagues(base)}
    ours = []
    for name in ("Brasileirão Série A", "Brasileirão Série B"):
        cid = native.get(name.lower())
        ours += list(entries.get(cid) or []) if cid else []
    for name in (
        "Brasileirão Série C",
        "Campeonato Paulista",
        "Campeonato Carioca",
        "Campeonato Mineiro",
        "Campeonato Gaucho",
    ):
        ours += (teams.get(name.lower()) or [])[:4]
    ours = list(dict.fromkeys(t for t in ours if t))
    if len(ours) < 32:
        log("Copa do Brasil: only %d of our clubs found, left as it was" % len(ours))
        return 0
    changed = i = 0
    for o in range(0, len(raw), M.ENT):
        if M.ent_cid(raw[o : o + M.ENT]) != 24:
            continue
        tid = ours[i % len(ours)]
        raw[o + M.E_TEAM : o + M.E_TEAM + 4] = tid.to_bytes(4, "little")
        i += 1
        changed += 1
    if changed:
        open(path, "wb").write(pesdb.wesys_pack(bytes(raw)))
    log("Copa do Brasil: %d entries refilled with our clubs" % changed)
    return changed


def apply(pl, world, base, log=print):
    """Run after the national teams and their groups are in the tables."""
    db = _db(world)
    teams = _league_teams(pl, db, base)
    nat = _nation_ids(db)
    specs = []
    missing_nations = set()
    for name, code, conf, countries, groups, fill, days, like in NATIONAL_CUPS:
        field = [nat[c] for c in countries if c in nat]
        missing_nations |= {c for c in countries if c not in nat}
        if len(field) < 2:
            log("extra cup %s: too few national teams, skipped" % name)
            continue
        if groups and len(field) < 4 * groups:
            groups = len(field) // 4
        specs.append(_cup_spec(name, code, conf, field, groups, fill, days, 41, like))
    log(
        "extra cups: %d national-team cups, %d countries without a team"
        % (len(specs), len(missing_nations))
    )

    _fix_copa_do_brasil(world, teams, base, log)
    for name, code, conf, refs, groups, fill, days, like in BRAZIL_CUPS:
        field = _resolve(refs, teams, log)
        if groups and len(field) < 4 * groups:
            groups = len(field) // 4
        if not groups or len(field) < 2:
            log("extra cup %s: too few clubs, skipped" % name)
            continue
        specs.append(_cup_spec(name, code, conf, field, groups, fill, days, 41, like))

    for name, code, league, groups, places in STATE_CUPS:
        ids = teams.get(league.lower()) or []
        if len(ids) < 4:
            continue
        field = ids[: 4 * groups]
        specs.append(
            _cup_spec(
                name, code, 4, field, groups, 196, (199, 206, 213, 220, 227, 234), 41
            )
        )
    return _make_cups(specs, world, pl, log)
