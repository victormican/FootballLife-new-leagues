"""Leagues and pictures the GigaPack base does not ship, taken from GigaPack OFC.

GigaPack stays the base world and the owner of every asset it already has.  The
separate OFC GigaPack is a *donor*: every OFC-only league (Canada, Oceania,
Africa, CONCACAF ...) and every picture missing from the base is copied forward.
Wikipedia's Canadian names are kept as aliases of the real OFC leagues, and the
requested non-FIFA rows are synthesised here because Country.bin is full.
"""

import copy
import os
import re
import zipfile

import leaguebuilder as B
import mkflags as MF

WORLD = "_FL26SouthAmerica"
CLUBS = 30

OFC_PLAN = os.environ.get("FL26_OFC_PLAN") or os.path.join(
    r"D:\opencode-world-build",
    "ofc-gigapack",
    "SiderAddons",
    "livecpk",
    "_FL26Megapack",
    "leaguebuilder-plan.json",
)
OFC_ZIP = os.environ.get("FL26_OFC_ZIP") or r"D:\OFCGigapack.zip"

# Requested/Wikipedia names that are not separate leagues in the OFC pack.
# They are copied as standalone divisions so the real Canadian pyramid keeps
# its five promotions into the Canadian Premier League (eight clubs).
OFC_ALIASES = (
    ("Ontario Premier League 1", "Ontario Premier League"),
    ("Ligue1 Québec", "Ligue 1 Québec"),
    ("LS Pro", "Ligue 1 Québec"),
)

# (requested league name, pseudo country, flag id, Select Team group)
ROWLESS = (
    ("Kiribati National Championship", "Kiribati", 291, 7),
    ("NPF League", "Tuvalu", 292, 7),
    ("Liga FFB", "Bonaire", 102, 7),
    ("French Guiana Régional 1", "French Guiana", 99, 7),
    ("Guadeloupe Division of Honour", "Guadeloupe", 97, 7),
    ("Martinique Championnat National", "Martinique", 96, 7),
    ("Saint-Martin Senior League", "Saint Martin", 100, 7),
    ("Sint Maarten Premier League", "Sint Maarten", 101, 7),
    ("Marianas Soccer League 1", "Northern Mariana Islands", 290, 7),
    ("Marianas Soccer League 2", "Northern Mariana Islands", 290, 7),
    ("Superliga APSNY", "Abkhazia", 160, 11),
    ("Coca Cola GM", "Greenland", 179, 11),
    ("KTFF Süper Lig", "Northern Cyprus", 175, 11),
    ("Campionato della Città del Vaticano", "Vatican City", 300, 11),
    ("Stanley Services Football League", "Falkland Islands", 305, 11),
    ("Zanzibar Premier League", "Zanzibar", 306, 11),
    ("Championnat de La Réunion de football", "Réunion", 302, 11),
)

PSEUDO = tuple(sorted({(country, fid) for _n, country, fid, _g in ROWLESS}))
NAMES = {
    name.casefold(): (country, fid, group) for name, country, fid, group in ROWLESS
}
ES_EN = {
    "Kiribati": ("Kiribati", "Kiribati"),
    "Tuvalu": ("Tuvalu", "Tuvalu"),
    "Bonaire": ("Bonaire", "Bonaire"),
    "French Guiana": ("Guayana Francesa", "French Guiana"),
    "Guadeloupe": ("Guadalupe", "Guadeloupe"),
    "Martinique": ("Martinica", "Martinique"),
    "Saint Martin": ("San Martín", "Saint Martin"),
    "Sint Maarten": ("Sint Maarten", "Sint Maarten"),
    "Northern Mariana Islands": (
        "Islas Marianas del Norte",
        "Northern Mariana Islands",
    ),
    "Abkhazia": ("Abjasia", "Abkhazia"),
    "Greenland": ("Groenlandia", "Greenland"),
    "Northern Cyprus": ("Chipre del Norte", "Northern Cyprus"),
    "Vatican City": ("Ciudad del Vaticano", "Vatican City"),
    "Falkland Islands": ("Islas Malvinas", "Falkland Islands"),
    "Zanzibar": ("Zanzíbar", "Zanzibar"),
    "Réunion": ("Reunión", "Réunion"),
}


def _league(name, country, season):
    return {
        "name": name,
        "country": country,
        "clubs": CLUBS,
        "legs": 1,
        "exchange": 0,
        "season": season,
        "club_names": ["%s %02d" % (name[:28], i) for i in range(1, CLUBS + 1)],
    }


def _standalone(league):
    """A copy with no promotion link: an extra division, not another feeder."""
    for key in (
        "above",
        "relegate",
        "playoff",
        "promo_name",
        "promo_logo",
        "zone_clubs",
        "zone_border",
        "mover",
    ):
        league.pop(key, None)
    league["exchange"] = 0
    return league


def _used_game_ids(recipe):
    """Player ids the recipe already assigns or edits: GigaPack and Academy win."""
    used = set()
    for value in (recipe.get("players") or {}).values():
        if not isinstance(value, dict):
            continue
        for key in value.get("join") or []:
            if str(key).strip().isdigit():
                used.add(str(key).strip())
        for key in value.get("remove") or []:
            if str(key).strip().isdigit():
                used.add(str(key).strip())
    return used


def _carry_players(recipe, ofc_players, source_name, target_name, used):
    """Copy one OFC league's squads under `target_name`, without stealing players
    already given to the GigaPack/Academy clubs."""
    players = recipe.setdefault("players", {})
    copied = 0
    for key, value in ofc_players.items():
        league, sep, place = key.rpartition("/")
        if not sep or league.casefold() != source_name.casefold():
            continue
        target = "%s/%s" % (target_name, place)
        if target in players:
            continue
        value = copy.deepcopy(value)
        if value.get("join"):
            keep = []
            for pid in value["join"]:
                pid = str(pid).strip()
                if pid.isdigit() and pid in used:
                    continue
                keep.append(pid)
                used.add(pid)
            if keep:
                value["join"] = keep
            else:
                value.pop("join", None)
        players[target] = value
        copied += 1
    return copied


def _from_ofc(recipe, base, have, log):
    if not os.path.isfile(OFC_PLAN):
        log("OFC expansion: no plan at " + OFC_PLAN)
        return 0
    import bigjson

    ofc_recipe = B.recipe_from_plan(bigjson.load_path(OFC_PLAN), base)
    ofc = ofc_recipe["leagues"]
    ofc_players = ofc_recipe.get("players") or {}
    source = {}
    for L in ofc:
        key = L.get("name", "").casefold()
        if key:
            source[key] = L
    made = 0
    squads = 0
    used = _used_game_ids(recipe)

    # Every OFC league GigaPack and our own recipe do not already have.  The
    # real leagues take their squads first; the requested aliases below are
    # extra divisions and get the remaining players plus placeholders.
    for L in ofc:
        name = L.get("name", "")
        if not name or name.casefold() in have:
            continue
        L = copy.deepcopy(L)
        L.pop("newlife", None)
        L.pop("club_ids", None)
        above = L.get("above")
        if above and above.casefold() not in have:
            _standalone(L)
        recipe["leagues"].append(L)
        squads += _carry_players(recipe, ofc_players, name, name, used)
        have.add(name.casefold())
        made += 1

    # The Wikipedia / requested names, as standalone clones.
    for target, src_name in OFC_ALIASES:
        found = source.get(src_name.casefold())
        if target.casefold() in have or not found:
            continue
        L = _standalone(copy.deepcopy(found))
        L.pop("newlife", None)
        L.pop("club_ids", None)
        L["name"] = target
        L["country"] = "Canada"
        recipe["leagues"].append(L)
        squads += _carry_players(
            recipe, ofc_players, found.get("name", src_name), target, used
        )
        have.add(target.casefold())
        made += 1
    log(
        "OFC expansion: %d new leagues and %d squads added from the OFC pack"
        % (made, squads)
    )
    return made


def inject(recipe, base, log=print):
    """Add the OFC expansion and teach plan() the rowless country names."""
    have = {L.get("name", "").casefold() for L in recipe["leagues"]}
    made = _from_ofc(recipe, base, have, log)
    for name, country, _fid, _group in ROWLESS:
        if name.casefold() in have:
            continue
        recipe["leagues"].append(_league(name, country, "calendar"))
        have.add(name.casefold())
        made += 1

    # plan() validates `country` against Country.bin, which is full.  Extend that
    # lookup for the duration of plan() only: the flag id goes straight into the
    # team records and the world file, no Country.bin row is needed.
    real_countries = MF.countries
    pseudo = {}
    for country, fid in PSEUDO:
        es, en = ES_EN[country]
        pseudo[fid] = (en, {country.upper(), es.upper(), en.upper()})

    def countries(raw):
        found = real_countries(raw)
        for fid, row in pseudo.items():
            if fid in found:
                found[fid] = (found[fid][0], set(found[fid][1]) | row[1])
            else:
                found[fid] = row
        return found

    real_ids = B.country_ids

    def country_ids(b):
        rows = real_ids(b)
        known = {fid for _nm, fid in rows}
        return rows + [(nm, fid) for nm, fid in PSEUDO if fid not in known]

    real_plan = B.plan

    def plan(recipe, base, prev=None):
        MF.countries = countries
        B.country_ids = country_ids
        try:
            return real_plan(recipe, base, prev=prev)
        finally:
            MF.countries = real_countries
            B.country_ids = real_ids

    B.plan = plan
    log(
        "requested expansion: %d leagues added (%d rowless countries)"
        % (made, len(PSEUDO))
    )
    return made


def _pairs(value):
    out = []
    for part in value.split(","):
        if ":" in part:
            a, b = part.split(":", 1)
            out.append((int(a), int(b)))
    return out


def finish(staging, log=print):
    """Put the rowless leagues under their group and name their flags."""
    world = os.path.join(staging, "SiderAddons", "livecpk", WORLD, "fl26world.txt")
    if not os.path.isfile(world):
        raise B.BuildError("requested expansion: no world file at " + world)
    with open(world, "r", encoding="utf-8-sig", newline="") as f:
        ending = "\r\n" if "\r\n" in f.read(4096) else "\n"
        f.seek(0)
        lines = f.read().splitlines()

    group_of_slot, country_of_slot, group_of_region = {}, {}, {}
    names = {}
    for line in lines:
        if not line.startswith("league "):
            continue
        m = re.search(r"\bname=(.*)$", line)
        if not m:
            continue
        row = NAMES.get(m.group(1).casefold())
        if not row:
            continue
        _name, country, fid, group = row
        sl = re.search(r"\bslot=(\d+)", line)
        rg = re.search(r"\bregion=(\d+)", line)
        cf = re.search(r"\bcountry=(\d+)", line)
        if sl:
            group_of_slot[int(sl.group(1))] = group
        if rg:
            group_of_region[int(rg.group(1))] = group
        if sl and cf:
            country_of_slot[int(sl.group(1))] = int(cf.group(1))
        es, en = ES_EN[country]
        names[fid] = "%s/%s" % (es, en)

    conf_i = next((i for i, l in enumerate(lines) if l.startswith("confgroups ")), None)
    if conf_i is None:
        raise B.BuildError("requested expansion: no confgroups line")
    line = lines[conf_i]
    for key, mapping in (
        ("slots", group_of_slot),
        ("regions", group_of_region),
        ("countries", country_of_slot),
    ):
        m = re.search(r"\b%s=([^ ]*)" % key, line)
        if not m:
            continue
        pairs = [(s, g) for s, g in _pairs(m.group(1)) if s not in mapping]
        pairs += sorted(mapping.items())
        line = (
            line[: m.start(1)] + ",".join("%d:%d" % p for p in pairs) + line[m.end(1) :]
        )
    lines[conf_i] = line

    names_i = next((i for i, l in enumerate(lines) if l.startswith("confnames ")), None)
    if names_i is None:
        lines.append(
            "confnames " + "|".join("%d:%s" % p for p in sorted(names.items()))
        )
    else:
        head, sep, tail = lines[names_i][len("confnames ") :].partition("|")
        pairs = {}
        for part in [head] + (tail.split("|") if sep else []):
            if ":" in part:
                k, v = part.split(":", 1)
                pairs[int(k)] = v
        pairs.update(names)
        lines[names_i] = "confnames " + "|".join(
            "%d:%s" % p for p in sorted(pairs.items())
        )
    with open(world, "w", encoding="utf-8", newline="") as f:
        f.write(ending.join(lines) + ending)
    log(
        "requested expansion: %d league slots grouped (%d in Non-FIFA Clubs)"
        % (len(group_of_slot), sum(g == 11 for g in group_of_slot.values()))
    )


def _put(world, rel, data):
    out = os.path.join(world, rel.replace("/", os.sep))
    if os.path.exists(out):
        return 0
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "wb") as dst:
        dst.write(data)
    return 1


def carry_visuals(world, log=print):
    """Copy every OFC-only picture under the ids the combined plan actually uses.

    GigaPack's own files are never touched: only file names absent from the base
    zip are carried, and an already-installed target is left alone.
    """
    if not os.path.isfile(OFC_PLAN) or not os.path.isfile(OFC_ZIP):
        return 0
    plan = os.path.join(world, "leaguebuilder-plan.json")
    if not os.path.isfile(plan):
        return 0
    import bigjson
    import giga_visuals as GV

    ofc = bigjson.load_path(OFC_PLAN)
    final = bigjson.load_path(plan)
    teams, leagues = GV._map_ids(ofc, final, lambda *a: None)

    with zipfile.ZipFile(GV.GIGA_ZIP) as z:
        base_files = {
            i.filename[len(GV.PREFIX) :]
            for i in z.infolist()
            if not i.is_dir() and i.filename.startswith(GV.PREFIX)
        }

    flag_dir = "common/render/symbol/flag/"
    emblem_dir = "common/render/symbol/emblemLc/"
    uniform_dir = "common/character0/model/character/uniform/team/"
    copied = skipped = 0
    with zipfile.ZipFile(OFC_ZIP) as z:
        for info in z.infolist():
            if info.is_dir() or not info.filename.startswith(GV.PREFIX):
                continue
            rel = info.filename[len(GV.PREFIX) :]
            if rel in base_files or not rel.startswith("common/"):
                continue
            data = z.read(info)
            if rel.startswith(flag_dir):
                name = rel[len(flag_dir) :]
                m = GV.CREST.match(name)
                tid = teams.get(int(m.group(1))) if m else None
                if tid is None:
                    skipped += 1
                    continue
                suffix = m.group(2)
                copied += _put(world, flag_dir + "e_%06d%s" % (tid, suffix), data)
                if suffix == "_r.png":
                    for alt in ("_r_w", "_r_b"):
                        copied += _put(
                            world, flag_dir + "e_%06d%s.png" % (tid, alt), data
                        )
            elif rel.startswith(emblem_dir):
                name = rel[len(emblem_dir) :]
                m = GV.EMBLEM.match(name)
                cid = leagues.get(int(m.group(1))) if m else None
                if cid is None:
                    skipped += 1
                    continue
                copied += _put(
                    world,
                    emblem_dir + "emb_%04d%s" % (cid, m.group(2)),
                    data,
                )
            elif rel.startswith(uniform_dir):
                rest = rel[len(uniform_dir) :]
                folder, _, name = rest.partition("/")
                if not folder.isdigit():
                    copied += _put(world, rel, data)
                    continue
                tid = teams.get(int(folder))
                m = re.match(r"^(\d+)(_.*)$", name)
                if tid is None or not m:
                    skipped += 1
                    continue
                copied += _put(
                    world,
                    uniform_dir + "%d/%d%s" % (tid, tid, m.group(2)),
                    data,
                )
            else:
                copied += _put(world, rel, data)
    log(
        "OFC expansion: %d exclusive pictures/ kits carried, %d unmapped skipped"
        % (copied, skipped)
    )
    return copied
