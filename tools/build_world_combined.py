"""Build the final FL27 world with GigaPack as the base.

Order of precedence: GigaPack first (all of its leagues, clubs, ids, squads and
crests stay), then our own investigations and additions move on top of it, then
Argentina PR #171 completes the pyramid.  GigaPack and our world are complements:
its three Argentine leagues are kept with their real squads and crests, and the
author supplies the other 86; nothing of GigaPack is deleted or replaced.
The author's new leagues and our added leagues get their own ids via the plan.

Nothing is installed by this script: it builds an offline staging world under
out/world-combined.  --plan-only stops after the combined plan is written.
"""

import argparse
import copy
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata

GAME = os.environ.get("FL26_CAPS_GAME") or r"D:\SP Football Life 2027 - pruebas"
os.environ.setdefault("FL26_EXE", os.path.join(GAME, "FL_2027.exe"))

os.environ.setdefault("FL26_CIDWIDE", "1")
os.environ.setdefault("FL26_TOPBAND", "1")
os.environ.setdefault("FL26_WIDE_BAND", "1")
os.environ.setdefault("FL26_SLOTS", "2048")
os.environ.setdefault("FL26_CLUB_GAPS", "1")
os.environ.setdefault("FL26_LOW_CIDS", "1")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bigjson
import add_national_groups as NG
import academy_pack as AP
import brazil_state_system as BZ
import conmebol_groups as CG
import conmebol_world_lines as W
import extra_cups as XC
import leaguebuilder as B
import requested_expansion as RE
import competition_folders as LF
import state_flags as SF

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.environ.get("FL26_WORLD_OUT") or os.path.join(ROOT, "out", "world-combined")
BASE = os.environ.get("FL26_PESDB") or os.path.join(ROOT, "out", "conmebol-base")
CUR_PLAN = os.path.join(
    ROOT,
    "out",
    "world-south-america-arg",
    "SiderAddons",
    "livecpk",
    "_FL26SouthAmerica",
    "leaguebuilder-plan.json",
)
GIGA_PLAN = os.environ.get("FL26_GIGA_PLAN") or os.path.join(
    os.environ.get("TEMP", r"C:\Users\viarm\AppData\Local\Temp"),
    "opencode",
    "gigapack",
    "SiderAddons",
    "livecpk",
    "_FL26Megapack",
    "leaguebuilder-plan.json",
)
AUTHOR_PLAN = os.environ.get("FL26_AUTHOR_PLAN") or max(
    glob.glob(
        os.path.join(
            ROOT,
            "out",
            "argentina-pr171-*",
            "world",
            "SiderAddons",
            "livecpk",
            "_FL26ArgentinaPack",
            "leaguebuilder-plan.json",
        )
    ),
    key=os.path.getmtime,
)
WORLD = "_FL26SouthAmerica"

# First divisions of countries that have a flag in Country.bin but no league at all.
# The clubs are placeholders: the point is a playable league, a cup and a super cup.
FIRST_NAMES = {
    "Afghanistan": "Afghanistan Premier League",
    "Bahamas": "Bahamas Premier League",
    "Bermuda": "Bermuda Premier Division",
    "British Virgin Islands": "BVIFA National League",
    "Cayman Islands": "Cayman Islands Premier League",
    "Cook Islands": "Cook Islands Round Cup",
    "Cuba": "Cuban Premier League",
    "Djibouti": "Djibouti Premier League",
    "Eritrea": "Eritrean Premier League",
    "Guam": "Guam Soccer League",
    "Liechtenstein": "Liechtenstein Super League",
    "Monaco": "Monaco Premier League",
    "Montserrat": "Montserrat Championship",
    "Palau": "Palau Soccer League",
    "Papua New Guinea": "PNG National Soccer League",
    "Sri Lanka": "Sri Lanka Super League",
    "Tonga": "Tonga Major League",
    "Turks and Caicos Is.": "Turks and Caicos Premier League",
    "Us Virgin Islands": "US Virgin Islands Premier League",
}
FIRST_CLUBS = 12
ARG_PC_OLD = "Primera C"
ARG_PC_NEW = "Primera C (Argentina)"

# Argentine competitions GigaPack already ships.  PR #171 calls the first one
# simply "Primera Nacional"; the clubs are the same 18, so Giga's real squads,
# crests and ids are kept and the author's duplicate is not added.
ARG_GIGA_KEEP = {
    "Primera Nacional": "Primera Nacional Zona A",
    "Primera Nacional Zona B": "Primera Nacional Zona B",
    "Primera B Metropolitana": "Primera B Metropolitana",
}
COLOMBIA_CD = os.path.join(HERE, "data", "colombia_cd_final.json")
ARG_REPORT = os.path.join(ROOT, "out", "argentina_merge_analysis.txt")

# Giga name -> name of the league already in our world.  A None value means the
# same competition is already covered by several of our leagues (split groups).
# Select Team truncates long Spanish names in game; keep the "Pref." marker and
# the division but drop the duplicated words from the old recipe labels.
SPAIN_SHORT = {
    "Preferente 1ª Autonómica Pref. Castilla-La Mancha G1": "Pref. Castilla-La Mancha G1",
    "Preferente 1ª Autonómica Pref. Castilla-La Mancha G2": "Pref. Castilla-La Mancha G2",
    "Preferente División Honor Andalucía 1": "Pref. D. Honor Andalucía 1",
    "Preferente División Honor Andalucía 2": "Pref. D. Honor Andalucía 2",
    "Preferente División Honor Vizcaya": "Pref. D. Honor Vizcaya",
    "Preferente Lliga Comunitat Valenciana 2": "Pref. Lliga Valenciana 2",
    "Preferente Preferente Autonómica Galicia Norte": "Pref. Galicia Norte",
    "Preferente Preferente Autonómica Galicia Sur": "Pref. Galicia Sur",
    "Preferente Preferente Las Palmas": "Pref. Las Palmas",
    "Preferente Preferente Madrid 1": "Pref. Madrid 1",
    "Preferente Preferente Madrid 2": "Pref. Madrid 2",
    "Preferente Preferente Tenerife": "Pref. Tenerife",
    "Preferente Primera Autonómica Navarra": "Pref. Navarra",
    "Preferente Primera Federación Asturiana": "Pref. Asturiana",
    "Preferente Superlliga Catalana": "Pref. Superlliga Catalana",
    "Preferente Territorial Preferente Murcia": "Pref. Murcia",
}
for _n in range(1, 6):
    SPAIN_SHORT["Segunda Federacion %d" % _n] = "Segunda Federación %d" % _n
for _n in range(1, 19):
    SPAIN_SHORT["Tercera Federacion %d" % _n] = "Tercera Federación %d" % _n
SPAIN_SHORT["Spanish Federation Third Group 1"] = "Tercera Federación 1"


def shorten_spanish_names(plan, log=print):
    """Apply SPAIN_SHORT to a plan or recipe before it is merged."""
    changed = 0
    for league in (plan or {}).get("leagues") or []:
        old = league.get("name")
        new = SPAIN_SHORT.get(old)
        if new and new != old:
            league["name"] = new
            changed += 1
    if changed:
        log("Spanish league names shortened: %d" % changed)
    return changed


VARIANTS = {
    "Primera Nacional Zona A": "Primera Nacional",
    "Brasileirão Série D": None,
    "Primera B de Chile": "Primera B Chile",
    "Segunda División Profesional": "Segunda Division Chile",
    "Primera B de Colombia": "Primera B",
    "Primera C": None,
    "LigaPro Serie B": "Serie B",
    "Primera División de Paraguay": "Primera Division Paraguay",
    "Primera División B de Paraguay": "Primera B Metropolitana Paraguay",
    "Segunda División Uruguay": "Segunda Division",
    "National 1 Groupe A": "Championnat National",
    "National 1 Groupe B": "Championnat National",
    "National 1 Groupe C": "Championnat National",
    "Serie C Girone A": "Serie C A",
    "Serie C Girone B": "Serie C B",
    "Serie C Girone C": "Serie C C",
    "Liga 3": "Liga 3 North",
    "Primera Federación Grupo 1": "Primera Federacion A",
    "Primera Federación Grupo 2": "Primera Federacion B",
    "Copa Simón Bolívar": "Copa Simon Bolivar A",
    "Liga Premier de México": "Liga Premier Serie A",
    "Regionalliga Nord": "Regionalliga North",
    "Regionalliga Nordost": "Regionalliga Northeast",
    "Regionalliga Südwest": "Regionalliga Southwest",
    "Regionalliga Bayern": "Regionalliga Bavaria",
}

NOISE = {
    "club",
    "atletico",
    "atletica",
    "futbol",
    "football",
    "fc",
    "cf",
    "cd",
    "sc",
    "ac",
    "de",
    "del",
    "la",
    "el",
    "los",
    "las",
    "y",
    "and",
    "the",
    "sporting",
    "asociacion",
    "sociedad",
    "union",
    "real",
    "sd",
    "ud",
    "cp",
    "if",
    "bk",
    "ss",
}
PLACEHOLDER = re.compile(r"^(.*?)\s+\d+$")


def norm(text):
    s = (
        unicodedata.normalize("NFKD", str(text or ""))
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def tokens(text):
    return [t for t in norm(text).split() if t not in NOISE and len(t) > 1]


def club_match(a, b):
    ka, kb = " ".join(tokens(a)), " ".join(tokens(b))
    if not ka or not kb:
        return False
    if ka == kb:
        return True
    ta, tb = set(ka.split()), set(kb.split())
    return len(ta) > 1 and len(tb) > 1 and (ta <= tb or tb <= ta)


def placeholder(names):
    names = [n for n in (names or []) if n]
    return (
        bool(names)
        and sum(1 for n in names if PLACEHOLDER.match(n)) >= len(names) * 0.8
    )


CUP_SETTINGS = (
    "game_cups",
    "preseason_cups",
    "ccup_names",
    "ccup_logos",
    "caf_super_cup",
    "caf_super_cup_logo",
    "samerica_super_cup",
    "samerica_super_cup_logo",
    "samerica_super_cup_first",
    "sudamericana_calendar",
    "conmebol",
    "conmebol_associations",
)


def merge_europe(C, G):
    """Keep our access and add Giga's, without duplicating a place."""
    have = {tuple(str(x) for x in e) for e in (C.get("europe") or [])}
    for e in G.get("europe") or []:
        key = tuple(str(x) for x in e)
        if key not in have:
            C.setdefault("europe", []).append(list(e))
            have.add(key)


def is_argentina(league):
    """A recipe league of Argentina, whatever form its country field took."""
    return str(league.get("country")) in ("Argentina", "144")


def apply_colombia_cd(ours_plan, log=print):
    """Put the final 219-club Primera C into our plan before the recipe is made."""
    if not os.path.exists(COLOMBIA_CD):
        log("Colombia Primera C: %s missing; keeping the previous plan" % COLOMBIA_CD)
        return
    data = json.load(open(COLOMBIA_CD, encoding="utf-8"))
    prim_c = data.get("primera_c") or {}
    groups = prim_c.get("groups") or []
    if prim_c.get("total") != 219 or len(groups) != 27:
        raise B.BuildError("Colombia Primera C must be 219 clubs in 27 groups")
    by_name = {L["name"]: L for L in ours_plan.get("leagues") or []}
    for group in groups:
        name = "Primera C %02d" % int(group["group"])
        league = by_name.get(name)
        if league is None:
            raise B.BuildError("%s is missing from our plan" % name)
        league["club_names"] = list(group["teams"])
        league["clubs"] = len(group["teams"])
        league["game_clubs"] = {}
        league.pop("newlife_tid", None)
    log(
        "Colombia Primera C: %d groups, %d clubs"
        % (len(groups), sum(len(g["teams"]) for g in groups))
    )


def club_key(name):
    """Match club names regardless of dots, spaces and accents (F. C. == FC)."""
    plain = (
        unicodedata.normalize("NFKD", str(name or ""))
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return "".join(c for c in plain if c.isalnum())


def merge_giga_primera_c(merged, log=print):
    """GigaPack's 19-club Primera C goes into our 27 numbered groups: the 19 game
    clubs keep their ids and names, and the extra regulation leaves the group set."""
    by_name = {L["name"]: L for L in merged["leagues"]}
    giga = by_name.get("Primera C")
    groups = [
        L for L in merged["leagues"] if re.fullmatch(r"Primera C \d\d", L["name"])
    ]
    if (
        not giga
        or len(groups) != 27
        or str(giga.get("country")) not in ("Colombia", "148")
    ):
        raise B.BuildError("GigaPack's Colombian Primera C must sit beside 27 groups")
    names = list(giga.get("club_names") or [])
    nl = list((giga.get("newlife") or {}).get("clubs") or [])
    pins = merged.get("newlife_ids") or {}
    game = {}
    for e in giga.get("game_clubs") or []:
        game[int(e["at"])] = copy.deepcopy(e)
        game[int(e["at"])].setdefault("keep", True)
    for i, tid in enumerate(giga.get("club_ids") or []):
        if str(tid or "").strip().isdigit() and i not in game:
            game[i] = {"at": i, "id": int(tid), "keep": True}
    entries = []
    for i, name in enumerate(names):
        nl_id = int(nl[i]) if i < len(nl) and str(nl[i]).isdigit() else None
        if i in game:
            tid = int(game[i]["id"])
        elif nl_id is not None:
            tid = int(pins[str(nl_id)])
        else:
            tid = None
        entries.append(
            {"name": name, "old": i, "nl": nl_id, "game": game.get(i), "tid": tid}
        )
    # Every Giga id is also a club of the FL27 base, under the very same name. Use the
    # game's club for all 19 so their ids, names, badges and rosters stay exactly put.
    for e in entries:
        if e["tid"] is not None:
            e["game"] = {"at": e["old"], "id": e["tid"], "keep": True}
            e["nl"] = None
    placements = {g["name"]: {} for g in groups}
    used = set()
    for g in groups:
        for k, name in enumerate(g["club_names"]):
            hit = next(
                (
                    j
                    for j, e in enumerate(entries)
                    if j not in used and club_key(e["name"]) == club_key(name)
                ),
                None,
            )
            if hit is not None:
                placements[g["name"]][k] = entries[hit]
                used.add(hit)
    extras = [e for j, e in enumerate(entries) if j not in used]
    for e in extras:
        g = min(
            groups,
            key=lambda q: (len(q["club_names"]), int(q["name"].rsplit(" ", 1)[1])),
        )
        k = len(g["club_names"])
        g["club_names"].append(e["name"])
        placements[g["name"]][k] = e
    for g in groups:
        spots = placements[g["name"]]
        g["clubs"] = len(g["club_names"])
        g["club_ids"] = None
        game_clubs = []
        for k in sorted(spots):
            entry = spots[k]["game"]
            if entry:
                moved = copy.deepcopy(entry)
                moved["at"] = k
                game_clubs.append(moved)
        g["game_clubs"] = game_clubs or None
        g.pop("newlife", None)
    players = {
        key: value
        for key, value in (merged.get("players") or {}).items()
        if not key.startswith("Primera C/")
    }
    merged["players"] = players
    merged["leagues"] = [L for L in merged["leagues"] if L is not giga]
    log(
        "Colombia Primera C: %d Giga clubs kept (%d reused, %d added), %d clubs in 27 groups"
        % (
            len(entries),
            len(entries) - len(extras),
            len(extras),
            sum(len(g["club_names"]) for g in groups),
        )
    )


SERIE_D_ALIASES = {
    club_key("ABC Futebol Clube"): club_key("ABC"),
    club_key("ASA de Arapiraca"): club_key("ASA"),
    club_key("CS Alagoano"): club_key("CSA"),
    club_key("Nacional de Manaus"): club_key("Nacional-AM"),
}


def merge_giga_serie_d(merged, log=print):
    """GigaPack's 20-club Série D goes into our 16 groups: its NewLife clubs keep
    their ids, badges and squads; the groups' other clubs stay as they are."""
    by_name = {L["name"]: L for L in merged["leagues"]}
    giga = by_name.get("Brasileirão Série D")
    groups = [
        L
        for L in merged["leagues"]
        if re.fullmatch(r"Brasileirao Serie D \d\d", L["name"])
    ]
    if not giga or len(groups) != 16:
        raise B.BuildError("GigaPack's Série D must sit beside our 16 groups")
    names = list(giga.get("club_names") or [])
    nl = list((giga.get("newlife") or {}).get("clubs") or [])
    entries = [
        {
            "name": name,
            "old": i,
            "nl": int(nl[i]) if i < len(nl) and str(nl[i]).isdigit() else None,
        }
        for i, name in enumerate(names)
    ]
    placements = {g["name"]: {} for g in groups}
    used = set()
    for g in groups:
        for k, name in enumerate(g["club_names"]):
            want = club_key(name)
            hit = next(
                (
                    j
                    for j, e in enumerate(entries)
                    if j not in used
                    and want
                    in (club_key(e["name"]), SERIE_D_ALIASES.get(club_key(e["name"])))
                ),
                None,
            )
            if hit is not None:
                placements[g["name"]][k] = entries[hit]
                used.add(hit)
    extras = [e for j, e in enumerate(entries) if j not in used]
    for e in extras:
        g = min(
            groups,
            key=lambda q: (len(q["club_names"]), int(q["name"].rsplit(" ", 1)[1])),
        )
        k = len(g["club_names"])
        g["club_names"].append(e["name"])
        placements[g["name"]][k] = e
    players = dict(merged.get("players") or {})
    prefix = giga["name"] + "/"
    giga_players = {k: v for k, v in players.items() if str(k).startswith(prefix)}
    for key in giga_players:
        del players[key]
    for g in groups:
        spots = placements[g["name"]]
        g["clubs"] = len(g["club_names"])
        g["club_ids"] = None
        g["game_clubs"] = None
        g["newlife"] = {
            "clubs": [
                spots[k]["nl"] if spots[k]["nl"] is not None else None
                for k in sorted(spots)
            ]
        }
        g.pop("newlife_tid", None)
        for k in sorted(spots):
            old = prefix + str(spots[k]["old"])
            if old in giga_players:
                players["%s/%d" % (g["name"], k)] = giga_players[old]
    merged["players"] = players
    merged["leagues"] = [L for L in merged["leagues"] if L is not giga]
    log(
        "Brazil Serie D: %d Giga clubs kept (%d reused, %d added), %d clubs in 16 groups"
        % (
            len(entries),
            len(entries) - len(extras),
            len(extras),
            sum(len(g["club_names"]) for g in groups),
        )
    )


def merge_author_argentina(merged, author_recipe, ours_plan, giga_plan, stats):
    """GigaPack keeps its Argentine leagues; PR #171 completes the other 86."""
    kept = {L["name"]: L for L in merged["leagues"] if is_argentina(L)}
    giga_arg = {
        L["name"]: L for L in giga_plan.get("leagues") or [] if L.get("country") == 144
    }
    author_leagues = copy.deepcopy(author_recipe.get("leagues") or [])
    reused = [L for L in author_leagues if L["name"] in ARG_GIGA_KEEP]
    author_leagues = [L for L in author_leagues if L["name"] not in ARG_GIGA_KEEP]
    ours_by_name = {L["name"]: L for L in ours_plan.get("leagues") or []}
    for league in author_leagues:
        built = ours_by_name.get(league["name"])
        if built and built.get("mover"):
            league["mover"] = built["mover"]
    for league in author_leagues:
        if league["name"] == ARG_PC_OLD:
            league["name"] = ARG_PC_NEW
        for field in ("above", "group_of"):
            value = league.get(field)
            if value == ARG_PC_OLD:
                league[field] = ARG_PC_NEW
            elif value in ARG_GIGA_KEEP:
                league[field] = ARG_GIGA_KEEP[value]
    merged["leagues"].extend(author_leagues)

    # Giga's squads, crests and pins for the three shared competitions stay;
    # the author's duplicate rosters for those clubs are not imported again.
    reused_tids = set()
    for league in reused:
        giga = giga_arg.get(ARG_GIGA_KEEP[league["name"]]) or {}
        reused_tids.update(t for t in (giga.get("teams") or []) if isinstance(t, int))
    players = merged.setdefault("players", {})
    for key, value in (author_recipe.get("players") or {}).items():
        if key.split("/", 1)[0] in ARG_GIGA_KEEP:
            continue
        if key.startswith(ARG_PC_OLD + "/"):
            key = ARG_PC_NEW + key[len(ARG_PC_OLD) :]
        players[key] = copy.deepcopy(value)
    pins = merged.setdefault("newlife_ids", {})
    dropped_pins = 0
    for nid, tid in (author_recipe.get("newlife_ids") or {}).items():
        if tid in reused_tids:
            dropped_pins += 1
            continue
        pins[nid] = tid

    rules = list(merged.get("country_rules") or [])
    for rule in author_recipe.get("country_rules") or []:
        if rule not in rules:
            rules.append(rule)
    if rules:
        merged["country_rules"] = rules
    stats["argentina"] = len(author_leagues)
    stats["argentina_giga_kept"] = len(kept)
    stats["argentina_reused"] = len(reused)
    print(
        "Argentina: %d GigaPack leagues kept + %d author leagues added"
        % (len(kept), len(author_leagues)),
        flush=True,
    )
    lines = [
        "Orden: GigaPack (plantillas y escudos) -> nuestro mundo -> Argentina PR171",
        "",
        "GigaPack conservadas (%d):" % len(kept),
    ]
    for name in sorted(kept):
        giga = giga_arg.get(name) or {}
        lines.append(
            "  %-30s rid=%-5s clubs=%-3s %s"
            % (
                name,
                giga.get("rid"),
                giga.get("clubs"),
                ", ".join(giga.get("club_names") or []),
            )
        )
    lines += ["", "Author omitidas por duplicar a GigaPack (%d):" % len(reused)]
    for league in reused:
        lines.append(
            "  %-30s -> GigaPack: %-30s (%d clubes, los mismos equipos)"
            % (
                league["name"],
                ARG_GIGA_KEEP[league["name"]],
                len(league.get("club_names") or []),
            )
        )
    lines += ["", "Author añadidas (%d):" % len(author_leagues)]
    lines += ["  " + L["name"] for L in author_leagues]
    lines += [
        "",
        "Pins del author descartados por reutilizar los de GigaPack: %d" % dropped_pins,
        "Plantillas y escudos de esos equipos: los que ya trae GigaPack.",
    ]
    with open(ARG_REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def add_our_leagues(merged, our_recipe, stats):
    """Only our countries/leagues GigaPack and Argentina do not already provide."""
    covered = {norm(L["name"]) for L in merged["leagues"]}
    actual_name = {norm(L["name"]): L["name"] for L in merged["leagues"]}
    split_prefixes = []
    for giga_name, target in VARIANTS.items():
        if norm(giga_name) not in covered:
            continue
        if target:
            covered.add(norm(target))
            actual_name.setdefault(norm(target), actual_name[norm(giga_name)])
        elif norm(giga_name) not in ("primera c", "brasileirao serie d"):
            split_prefixes.append(norm(giga_name))
    # GigaPack ships a single 20-club Série D; merge_giga_serie_d folds its clubs into
    # our 16 groups.  Group 01 inherits GigaPack's regulation and Select Team slot.
    giga_serie_d = next(
        (L for L in merged["leagues"] if norm(L["name"]) == "brasileirao serie d"),
        None,
    )
    players = merged.setdefault("players", {})
    added = []
    for L in our_recipe.get("leagues") or []:
        if is_argentina(L):
            continue
        name = norm(L["name"])
        if name in covered or any(name.startswith(p + " ") for p in split_prefixes):
            continue
        add = copy.deepcopy(L)
        if (
            giga_serie_d is not None
            and name.startswith("brasileirao serie d ")
            and name.endswith(" 01")
        ):
            add.setdefault("built_as", []).append(giga_serie_d["name"])
        for field in ("above", "group_of"):
            value = add.get(field)
            if isinstance(value, str) and norm(value) in actual_name:
                add[field] = actual_name[norm(value)]
        merged["leagues"].append(add)
        added.append(L["name"])
        for key, value in (our_recipe.get("players") or {}).items():
            if key.split("/", 1)[0] == L["name"]:
                players[key] = copy.deepcopy(value)
    stats["new"] = len(added)
    print("our additions: %d leagues" % len(added), flush=True)


def merged_prev_plan(giga_plan, author_plan):
    """Keep every GigaPack id; add only the author leagues Giga does not ship."""
    prev = copy.deepcopy(giga_plan)
    kept = [L for L in prev.get("leagues") or [] if L.get("country") == 144]
    added = copy.deepcopy(
        [
            L
            for L in author_plan.get("leagues") or []
            if L.get("country") == 144 and L.get("name") not in ARG_GIGA_KEEP
        ]
    )
    for league in added:
        if league.get("name") == ARG_PC_OLD:
            league["name"] = ARG_PC_NEW
    prev["leagues"].extend(added)
    return prev, len(kept)


def copy_argentina_assets(world_dir, log=print):
    """The author's real crests, keyed by the NewLife team ids of its plan.

    Its character0/uniform files are left out: their team ids are leftovers from an
    earlier pass of the author's build (none is in its final Team.bin), and in our
    world they would land on unrelated national teams.
    """
    src_world = os.path.dirname(AUTHOR_PLAN)
    src_dir = os.path.join(src_world, "common", "render", "symbol", "flag")
    dst_dir = os.path.join(world_dir, "common", "render", "symbol", "flag")
    if not os.path.isdir(src_dir):
        log("Argentina crests: source missing " + src_dir)
        return
    os.makedirs(dst_dir, exist_ok=True)
    copied = 0
    for suffix in ("_r.png", "_r_l.png", "_r_ll.png"):
        for name in os.listdir(src_dir):
            if not name.endswith(suffix) or not name.startswith("e_"):
                continue
            src = os.path.join(src_dir, name)
            shutil.copy2(src, os.path.join(dst_dir, name))
            copied += 1
    log("Argentina crests: %d copied" % copied)


def restore_giga_home_cups(pl, giga_plan):
    """Plan-time promos/playoffs are not in RECIPE_SETTINGS, so carry them over by name."""
    giga_leagues = {L["rid"]: L for L in giga_plan.get("leagues") or []}
    giga_names = {rid: norm(L["name"]) for rid, L in giga_leagues.items()}
    ours = {norm(L["name"]): L["rid"] for L in pl.get("leagues") or []}
    by_rid = {L["rid"]: L for L in pl.get("leagues") or []}
    existing = {str(c.get("name")).strip().lower() for c in pl.get("home_cups") or []}
    added = splits = 0

    def rid(value):
        if not isinstance(value, int):
            return value
        name = giga_names.get(value)
        return ours.get(name, value) if name else value

    def cell(value):
        if isinstance(value, (list, tuple)):
            return [rid(v) for v in value]
        return rid(value)

    for cup in giga_plan.get("home_cups") or []:
        if cup.get("kind") not in ("promo", "playoff"):
            continue
        if str(cup.get("name")).strip().lower() in existing:
            continue
        c = copy.deepcopy(cup)
        for field in ("cid", "reg", "ko", "pre_reg"):
            c.pop(field, None)
        c["entry"] = [cell(e) for e in c.get("entry") or []]
        c["refs"] = [cell(e) for e in c.get("refs") or []]
        for field in ("league", "promo_up", "promo_low", "promo_hold"):
            if field in c:
                c[field] = rid(c[field])
        source = giga_leagues.get(cup.get("league"))
        target = by_rid.get(c.get("league"))
        if source and target and source.get("split") and not target.get("split"):
            # A playoff cup needs its Apertura/Clausura phases. Our copy of the
            # league came without them; the phases get new ids when mksplit runs.
            target["split"] = copy.deepcopy(source["split"])
            if source.get("apertura"):
                target["apertura"] = copy.deepcopy(source["apertura"])
            splits += 1
        pl.setdefault("home_cups", []).append(c)
        existing.add(str(c.get("name")).strip().lower())
        added += 1
    print(
        "restored GigaPack home cups",
        added,
        "split seasons carried over",
        splits,
        flush=True,
    )


def write_json(obj, path):
    """Write a plan/recipe with orjson when available (the 220-280 MB dumps)."""
    try:
        import orjson
    except ImportError:
        orjson = None
    if orjson is not None:
        try:
            data = orjson.dumps(obj)
        except TypeError:
            data = None
        else:
            with open(path, "wb") as f:
                f.write(data)
            return
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


def merge_dict(a, b):
    """Recursive dict merge; values of a win."""
    out = dict(a or {})
    for k, v in (b or {}).items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = merge_dict(out[k], v)
        elif k not in out:
            out[k] = v
    return out


def fit_player_changes(recipe, places):
    """Keep only changes a squad of `places` slots can hold (30 here).

    Removals are capped by the joins that survive: with a 30-place squad a new
    club may not end up with fewer than 30 players.
    """
    cut = 0
    for club, c in (recipe.get("players") or {}).items():
        if club.isdigit():
            continue
        edits = c.get("edits")
        if isinstance(edits, dict):
            over = [k for k in edits if str(k).isdigit() and int(k) >= places]
            for k in over:
                del edits[k]
            cut += len(over)
        joins = []
        for ref in c.get("join") or []:
            _src, _sep, slot = str(ref).rpartition("/")
            if _sep and slot.isdigit() and int(slot) >= places:
                cut += 1
            else:
                joins.append(ref)
        if joins:
            c["join"] = joins
        else:
            c.pop("join", None)
        remove = [
            k
            for k in (c.get("remove") or [])
            if not str(k).isdigit() or int(k) < places
        ]
        if len(remove) > len(joins):
            cut += len(remove) - len(joins)
            remove = remove[: len(joins)]
        if remove:
            c["remove"] = remove
        else:
            c.pop("remove", None)
    return cut


def country_map(base):
    """{flag id: country name} and the game's own competitions per country."""
    name_to_fid = dict(B.country_ids(base))
    fid_to_name = {v: k for k, v in name_to_fid.items()}
    regs = B.M.load(base, "CompetitionRegulation.bin")
    comp = B.M.load(base, "Competition.bin")
    regrow = {
        B.u16(regs[i * B.M.REG :], B.M.R_ID): regs[i * B.M.REG : (i + 1) * B.M.REG]
        for i in range(len(regs) // B.M.REG)
    }
    region_of_cid = {
        B.M.comp_cid(comp, i * B.M.COMP): B.M.dec_region(
            comp[i * B.M.COMP + B.M.REGION_OFF]
        )
        for i in range(len(comp) // B.M.COMP)
    }
    game_region_of = {rid: region_of_cid[B.M.reg_cid(g)] for rid, g in regrow.items()}
    country_region = {}
    for rid, name in B.game_league_countries(base).items():
        country_region.setdefault(name, game_region_of.get(rid))
    native_cups, native_supers = set(), set()
    for name, region in country_region.items():
        fid = name_to_fid.get(name)
        if B.home_cup(regrow, region_of_cid, region):
            native_cups.add(fid)
        if B.home_supercup(regrow, region_of_cid, region):
            native_supers.add(fid)
    return (
        name_to_fid,
        fid_to_name,
        B.game_league_countries(base),
        native_cups,
        native_supers,
    )


def nation_abbr(name):
    """Three letters for Select Team, with the names the initials do not cover."""
    special = {
        "Usa": "USA",
        "Us Virgin Islands": "VIR",
        "British Virgin Islands": "BVI",
        "Central African Rep.": "CAF",
        "Congo Dr": "COD",
        "Curaçao": "CUW",
        "Sri Lanka": "SRI",
        "Turks and Caicos Is.": "TCA",
    }
    if name in special:
        return special[name]
    return ("".join(c for c in name.upper() if c.isalpha()) + "XXX")[:3]


def restamp_player_count(world_dir):
    """The stamp was written before the national squads and the reserve records were added."""
    import worldgame as WG

    db = os.path.join(world_dir, "common", "etc", "pesdb")
    stamp = WG.stamp_line(
        "fl27",
        WG.records(os.path.join(db, "Team.bin"), 1532),
        WG.records(os.path.join(db, "Player.bin"), 312),
    )
    path = os.path.join(world_dir, "fl26world.txt")
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    for i, line in enumerate(lines):
        if line.startswith("game "):
            lines[i] = stamp + "\n"
            break
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    print("world stamp:", stamp, flush=True)


def add_missing_nations(staging, base):
    """Give every country of Country.bin a playable national team.

    The shipped world holds 143 national teams. Each of the other 70 gets a clone
    of a national team of its confederation: a Team.bin row with name slots and an
    abbreviation, a 26-player squad with three keepers, fresh assignments and
    players, and the extracted flag when one exists. Player ids come from free
    slots up to lbplayers.PID_MAX (3598848); fl26match.lua finds ids past the old
    18-bit bound by their full 32-bit value, and the 2632 ids left orphaned by
    assignment rows are never reused. National teams already in the game keep
    their shared club players; a short one is topped up with exclusive clones.
    """
    import lbplayers as P
    import playeredit as E
    import pesdb

    NATION_SIZE = 26
    KEEPERS = 3

    db = os.path.join(
        staging, "SiderAddons", "livecpk", WORLD, "common", "etc", "pesdb"
    )
    team_path = os.path.join(db, "Team.bin")
    player_path = os.path.join(db, "Player.bin")
    assign_path = os.path.join(db, "PlayerAssignment.bin")
    team = bytearray(pesdb.wesys_unpack(open(team_path, "rb").read()))
    player = bytearray(pesdb.wesys_unpack(open(player_path, "rb").read()))
    assign = bytearray(pesdb.wesys_unpack(open(assign_path, "rb").read()))

    names = dict(B.country_ids(base))
    conf = B.confederations(base)
    fid_to_name = {fid: name for name, fid in names.items()}
    t_nat, t_id, t_alt, t_cty = 0x53, E.T_ID, 0, 0x46
    nat = {}
    for o in range(0, len(team), E.T_REC):
        if team[o + t_nat] & 0x80:
            fid = (
                int.from_bytes(team[o + t_cty : o + t_cty + 2], "little") >> 2
            ) & 0x1FF
            tid = int.from_bytes(team[o + t_id : o + t_id + 4], "little")
            nat.setdefault(fid, []).append((tid, o))
    missing = sorted(f for f in fid_to_name if f != 260 and f not in nat)
    if not missing:
        print("nations: all %d present" % len(fid_to_name), flush=True)
        return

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
    free = [i for i in range(1, P.PID_MAX + 1) if i not in pids]
    if len(free) < NATION_SIZE * len(missing):
        raise B.BuildError(
            "nations: %d free player ids for %d teams (need %d)"
            % (len(free), len(missing), NATION_SIZE * len(missing))
        )
    sizes = [NATION_SIZE] * len(missing)
    used_tids = {
        int.from_bytes(team[o + t_id : o + t_id + 4], "little")
        for o in range(0, len(team), E.T_REC)
    }
    used_alts = {
        int.from_bytes(team[o : o + 4], "little") for o in range(0, len(team), E.T_REC)
    }
    tid_counter = [max(t for offs in nat.values() for t, _o in offs) + 1]
    alt_counter = [max(used_alts) + 1]
    top_eid = max(
        int.from_bytes(assign[i + a_eid : i + a_eid + 4], "little")
        for i in range(0, len(assign), a_rec)
    )

    def free_id(counter, used):
        while counter[0] in used:
            counter[0] += 1
        got = counter[0]
        used.add(got)
        counter[0] += 1
        return got

    def assignment_pid(ai):
        return int.from_bytes(assign[ai + a_pid : ai + a_pid + 4], "little")

    def is_keeper(pid):
        o = pids.get(pid)
        return (
            o is not None
            and E.getf(player[o : o + E.P_REC], "Registered Position") == 0
        )

    generic = re.compile(r" [0-9]{2}$")
    real = {}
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
        real.setdefault(fid, []).append(
            int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little")
        )

    def real_squad(fid):
        gks = [pid for pid in real.get(fid, []) if is_keeper(pid)]
        outs = [pid for pid in real.get(fid, []) if not is_keeper(pid)]
        if len(gks) >= KEEPERS and len(gks) + len(outs) >= NATION_SIZE:
            return gks[:KEEPERS] + outs[: NATION_SIZE - KEEPERS]
        return None

    def template_for(fid):
        same = []
        for c, offs in nat.items():
            if conf.get(c) != conf.get(fid):
                continue
            for _t, o in offs:
                tid = int.from_bytes(team[o + t_id : o + t_id + 4], "little")
                rows = by_team.get(tid, [])
                if (
                    len(rows) >= NATION_SIZE
                    and sum(is_keeper(assignment_pid(ai)) for ai in rows) >= KEEPERS
                ):
                    same.append(o)
        if not same:
            raise B.BuildError(
                "nations: no %d-player template with %d keepers for fid %d"
                % (NATION_SIZE, KEEPERS, fid)
            )
        return same[0]

    squad_size, new_tids = 0, []
    for n, fid in enumerate(missing):
        name = fid_to_name[fid]
        code = nation_abbr(name)
        tpl = template_for(fid)
        tid = free_id(tid_counter, used_tids)
        new_tids.append(tid)
        row = bytearray(team[tpl : tpl + E.T_REC])
        row[t_id : t_id + 4] = tid.to_bytes(4, "little")
        row[t_alt : t_alt + 4] = free_id(alt_counter, used_alts).to_bytes(4, "little")
        for s in range((E.T_REC - E.T_NAME) // 70):
            o = E.T_NAME + s * 70
            b = name.encode("utf-8")[:69]
            row[o : o + 70] = b + bytes(70 - len(b))
        row[B.W.T_ABBR : B.W.T_ABBR + B.W.T_ABBR_LEN] = code.encode("ascii").ljust(
            B.W.T_ABBR_LEN, b"\0"
        )
        row[B.W.T_ABBR + B.W.T_ABBR_LEN] = 0
        old = int.from_bytes(row[t_cty : t_cty + 2], "little")
        row[t_cty : t_cty + 2] = ((old & ~(0x1FF << 2)) | (fid << 2)).to_bytes(
            2, "little"
        )
        row[t_nat] |= 0x80
        team += row

        tpl_tid = int.from_bytes(team[tpl + t_id : tpl + t_id + 4], "little")
        tpl_rows = by_team[tpl_tid]
        chosen = real_squad(fid)
        if chosen:
            # Reuse the game's own players of this nationality: real names, real faces,
            # no duplicate players (the club keeps the same id as before).
            base_assign = bytearray(assign[tpl_rows[0] : tpl_rows[0] + a_rec])
            for pid in chosen:
                a = bytearray(base_assign)
                a[a_eid : a_eid + 4] = (top_eid + 1).to_bytes(4, "little")
                a[a_pid : a_pid + 4] = pid.to_bytes(4, "little")
                a[a_tid : a_tid + 4] = tid.to_bytes(4, "little")
                assign += a
                top_eid += 1
            continue

        gks = [ai for ai in tpl_rows if is_keeper(assignment_pid(ai))][:KEEPERS]
        gk_set = set(gks)
        picks = gks + [ai for ai in tpl_rows if ai not in gk_set][: sizes[n] - len(gks)]
        real_names = [pid for pid in real.get(fid, [])]
        for ji, ai in enumerate(picks):
            a = bytearray(assign[ai : ai + a_rec])
            pid = free.pop(0)
            old_pid = int.from_bytes(a[a_pid : a_pid + 4], "little")
            src = pids[old_pid]
            a[a_eid : a_eid + 4] = (top_eid + 1).to_bytes(4, "little")
            a[a_pid : a_pid + 4] = pid.to_bytes(4, "little")
            a[a_tid : a_tid + 4] = tid.to_bytes(4, "little")
            assign += a
            p = bytearray(player[src : src + E.P_REC])
            p[E.P_ID : E.P_ID + 4] = pid.to_bytes(4, "little")
            pname = "%s %02d" % (name, ji + 1)
            if ji < len(real_names):
                rp = pids.get(real_names[ji])
                if rp is not None:
                    pname = (
                        player[rp + E.P_NAME : rp + E.P_NAME + E.P_NAME_LEN]
                        .split(b"\0")[0]
                        .decode("utf-8", "replace")
                        .strip()
                    )
            p[E.P_NAME : E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(pname)
            E.setf(p, "Nationality", fid)
            player += p
            pids[pid] = len(player) - E.P_REC
            top_eid += 1
            squad_size += 1

    order = sorted(
        range(0, len(player), E.P_REC),
        key=lambda o: int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little"),
    )
    player = bytearray(b"".join(bytes(player[o : o + E.P_REC]) for o in order))

    open(team_path, "wb").write(pesdb.wesys_pack(bytes(team)))
    open(player_path, "wb").write(pesdb.wesys_pack(bytes(player)))
    open(assign_path, "wb").write(pesdb.wesys_pack(bytes(assign)))

    import fix_national_teams as FNT

    world_dir = os.path.dirname(os.path.dirname(os.path.dirname(db)))
    flags = FNT.install_flags(world_dir, log=lambda s: None)
    print(
        "nations: +%d teams (%d..%d), %d players, %d emblems from dt15*.cpk"
        % (len(missing), min(new_tids), max(new_tids), squad_size, flags),
        flush=True,
    )


def normalize_national_squads(staging, base):
    """Leave every national team with 26 players and exactly three keepers.

    The 143 teams shipped by the game keep their existing shared club players.
    A fourth keeper is removed only from that national team's assignment row
    (the player stays with its club). Short squads get fresh, exclusive clones
    of a same-confederation team. The 2632 ids orphaned by assignment rows are
    never used for the clones.
    """
    import lbplayers as P
    import playeredit as E
    import pesdb

    SIZE, KEEPERS = 26, 3
    db = os.path.join(
        staging, "SiderAddons", "livecpk", WORLD, "common", "etc", "pesdb"
    )
    team_path = os.path.join(db, "Team.bin")
    player_path = os.path.join(db, "Player.bin")
    assign_path = os.path.join(db, "PlayerAssignment.bin")
    team = bytearray(pesdb.wesys_unpack(open(team_path, "rb").read()))
    player = bytearray(pesdb.wesys_unpack(open(player_path, "rb").read()))
    assign = bytearray(pesdb.wesys_unpack(open(assign_path, "rb").read()))

    t_nat, t_id, t_cty = 0x53, E.T_ID, 0x46
    a_rec, a_eid, a_pid, a_tid = 16, 0, 4, 8
    pids = {
        int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little"): o
        for o in range(0, len(player), E.P_REC)
    }
    free = [i for i in range(1, P.PID_MAX + 1) if i not in pids]
    nat = {}
    for o in range(0, len(team), E.T_REC):
        if team[o + t_nat] & 0x80:
            fid = (
                int.from_bytes(team[o + t_cty : o + t_cty + 2], "little") >> 2
            ) & 0x1FF
            tid = int.from_bytes(team[o + t_id : o + t_id + 4], "little")
            nat[tid] = (fid, o)

    def rows_of(rows):
        result = {}
        for i in range(0, len(assign), a_rec):
            tid = int.from_bytes(assign[i + a_tid : i + a_tid + 4], "little")
            result.setdefault(tid, []).append(i)
        return result

    by_team = rows_of(assign)

    def pid_at(ai):
        return int.from_bytes(assign[ai + a_pid : ai + a_pid + 4], "little")

    def is_keeper(pid):
        o = pids.get(pid)
        return (
            o is not None
            and E.getf(player[o : o + E.P_REC], "Registered Position") == 0
        )

    extra = set()
    for tid in nat:
        gks = [ai for ai in by_team.get(tid, []) if is_keeper(pid_at(ai))][KEEPERS:]
        extra.update(gks)
    if extra:
        assign = bytearray(
            b"".join(
                bytes(assign[i : i + a_rec])
                for i in range(0, len(assign), a_rec)
                if i not in extra
            )
        )
        by_team = rows_of(assign)

    names = dict(B.country_ids(base))
    conf = B.confederations(base)
    top_eid = max(
        int.from_bytes(assign[i + a_eid : i + a_eid + 4], "little")
        for i in range(0, len(assign), a_rec)
    )
    added, trimmed = 0, len(extra)
    counters = {}
    for tid, (fid, _o) in nat.items():
        rows = by_team.get(tid, [])
        need = SIZE - len(rows)
        if need <= 0:
            continue
        donors = [
            other
            for other, (fid2, _o2) in nat.items()
            if other != tid
            and conf.get(fid2) == conf.get(fid)
            and len(by_team.get(other, [])) >= SIZE
        ]
        donor = donors[0] if donors else None
        if donor is None:
            raise B.BuildError(
                "nations: no donor with %d players for fid %d" % (SIZE, fid)
            )
        have_gk = sum(is_keeper(pid_at(ai)) for ai in rows)
        pool = [
            ai for ai in by_team[donor] if is_keeper(pid_at(ai)) == (have_gk < KEEPERS)
        ]
        if not pool:
            raise B.BuildError("nations: donor %d has no suitable player" % donor)
        name = names.get(fid, "Nation %d" % fid)
        counter = counters.get(tid, len(rows) + 1)
        for k in range(need):
            ai = pool[k % len(pool)]
            pid = free.pop(0)
            src = pids[pid_at(ai)]
            a = bytearray(assign[ai : ai + a_rec])
            a[a_eid : a_eid + 4] = (top_eid + 1).to_bytes(4, "little")
            a[a_pid : a_pid + 4] = pid.to_bytes(4, "little")
            a[a_tid : a_tid + 4] = tid.to_bytes(4, "little")
            assign += a
            p = bytearray(player[src : src + E.P_REC])
            p[E.P_ID : E.P_ID + 4] = pid.to_bytes(4, "little")
            p[E.P_NAME : E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(
                "%s %02d" % (name, counter + k)
            )
            E.setf(p, "Nationality", fid)
            player += p
            pids[pid] = len(player) - E.P_REC
            top_eid += 1
            added += 1
        counters[tid] = counter + need

    order = sorted(
        range(0, len(player), E.P_REC),
        key=lambda o: int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little"),
    )
    player = bytearray(b"".join(bytes(player[o : o + E.P_REC]) for o in order))
    open(player_path, "wb").write(pesdb.wesys_pack(bytes(player)))
    open(assign_path, "wb").write(pesdb.wesys_pack(bytes(assign)))
    print(
        "nations: normalized %d teams to %d players / %d keepers "
        "(%d extra keepers removed, %d players added)"
        % (len(nat), SIZE, KEEPERS, trimmed, added),
        flush=True,
    )


CARIBBEAN = (
    "Anguilla",
    "Antigua and Barbuda",
    "Aruba",
    "Bahamas",
    "Barbados",
    "Bermuda",
    "British Virgin Islands",
    "Cayman Islands",
    "Cuba",
    "Curaçao",
    "Dominica",
    "Dominican Republic",
    "Grenada",
    "Guyana",
    "Haiti",
    "Jamaica",
    "Montserrat",
    "Puerto Rico",
    "Saint Kitts and Nevis",
    "Saint Lucia",
    "St Vincent & Grenadines",
    "Suriname",
    "Trinidad and Tobago",
    "Turks and Caicos Is.",
    "Us Virgin Islands",
)

CENTRAL_AMERICA = (
    "Belize",
    "Costa Rica",
    "El Salvador",
    "Guatemala",
    "Honduras",
    "Nicaragua",
    "Panama",
)

OCEANIA = (
    "American Samoa",
    "Cook Islands",
    "Fiji",
    "New Caledonia",
    "New Zealand",
    "Palau",
    "Papua New Guinea",
    "Samoa",
    "Solomon Islands",
    "Tahiti",
    "Tonga",
    "Vanuatu",
)

# Homegrown Club World Cup: 12 UEFA, 7 CONMEBOL, 4 CAF, 4 AFC, 4 CONCACAF, 1 OFC.
# Every (regulation, position) is free from the continental cups and from the
# European access list, so no league place is listed for two competitions.
CWC_ACCESS = (
    (17, 8),
    (17, 9),
    (19, 7),
    (19, 8),
    (18, 7),
    (18, 8),
    (50, 7),
    (50, 8),
    (20, 7),
    (20, 8),
    (22, 5),
    (22, 6),
    (29, 15),
    (29, 16),
    (29, 17),
    (29, 18),
    (30, 15),
    (30, 16),
    (67, 11),
    (1339, 4),
    (1534, 4),
    (1536, 4),
    (1548, 4),
    (52, 6),
    (1297, 5),
    (162, 6),
    (1020, 3),
    (445, 17),
    (166, 1),
    (1562, 6),
    (1563, 5),
    (1671, 1),
)
CWC_CYCLE = 1
# The second, home-grown Club World Cup: its own competition and regulation ids, added beside
# the game's annual one (competition 1 / regulation 1), which now plays the six-team
# Intercontinental Cup through fl26_swiss_icc.
HOME_CWC_CID = 900
# 30.11.2026: the world's cups now use 850 and its stage multiples. In the built
# world the family 2224, 3248 ... 10416 (base 176, stage 2) and ko 177 are free.
HOME_CWC_REG = 2224
HOME_CWC_KO = 177
HOME_CWC_NAME = "FIFA Club World Cup"
HOME_CWC_REG_IDS = (HOME_CWC_REG, HOME_CWC_KO) + tuple(
    HOME_CWC_REG + 1024 * (g + 1) for g in range(8)
)


def set_cwc_access(pl, base):
    """Pin the home Club World Cup's 32 places and its four-year season offset."""
    native = {rid for rid, _cid, _name, _clubs in B.game_leagues(base)}
    added = {L["rid"] for L in pl["leagues"]}
    missing = sorted({rid for rid, _pos in CWC_ACCESS} - native - added)
    if missing or len(CWC_ACCESS) != 32 or len(set(CWC_ACCESS)) != 32:
        raise B.BuildError(
            "Club World Cup access: %d places, bad ids %s" % (len(CWC_ACCESS), missing)
        )
    pl["cwc_access"] = [list(p) for p in CWC_ACCESS]
    pl["cwc_cycle"] = CWC_CYCLE


def add_home_cwc(world_dir):
    """Add the second Club World Cup's tables after the world's tables are built."""
    import mkleague as M

    pesdb = os.path.join(world_dir, "common", "etc", "pesdb")
    regs = M.load(pesdb, "CompetitionRegulation.bin")
    ids = {
        int.from_bytes(regs[i + M.R_ID : i + M.R_ID + 2], "little")
        for i in range(0, len(regs), M.REG)
    }
    comp = M.load(pesdb, "Competition.bin")
    cids = {M.comp_cid(comp, i) for i in range(0, len(comp), M.COMP)}
    if HOME_CWC_CID in cids and set(HOME_CWC_REG_IDS) <= ids:
        print("Home Club World Cup tables already added", flush=True)
        return
    subprocess.run(
        [
            sys.executable,
            os.path.join(HERE, "mkcwc.py"),
            "--base",
            pesdb,
            "--out",
            world_dir,
            "--cid",
            str(HOME_CWC_CID),
            "--reg",
            str(HOME_CWC_REG),
            "--ko",
            str(HOME_CWC_KO),
        ],
        check=True,
    )


def wire_home_cwc(world_dir, pl):
    """Name the second Club World Cup in fl26world.txt and give it its four-year cycle.

    The DLL's ccup runner fills, draws, registers and progresses this competition exactly as
    it does the other new cups. The old `cwcaccess` line would instead reshape the game's
    native annual competition, so it is removed.
    """
    path = os.path.join(world_dir, "fl26world.txt")
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        ending = "\r\n" if "\r\n" in f.read(4096) else "\n"
        f.seek(0)
        lines = f.read().splitlines()
    entry = ",".join("%d:%d" % (p[0], p[1]) for p in pl["cwc_access"])
    cup = "ccup %d ko=%d groups=8 entry=%s name=%s" % (
        HOME_CWC_REG,
        HOME_CWC_KO,
        entry,
        HOME_CWC_NAME,
    )
    cycle = "xline fl26_swiss_ccup_cycle %d %d" % (HOME_CWC_KO, pl["cwc_cycle"])
    lines = [
        l
        for l in lines
        if not l.startswith("cwcaccess ")
        and not l.startswith("ccup %d " % HOME_CWC_REG)
        and not l.startswith("xline fl26_swiss_ccup_cycle ")
    ]
    at = next(
        (i + 1 for i, l in enumerate(lines) if l.startswith("cupdraw ")), len(lines)
    )
    lines[at:at] = [cup, cycle]
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(ending.join(lines) + ending)
    print(
        "Home Club World Cup wired: 32 places, four-year cycle %d" % pl["cwc_cycle"],
        flush=True,
    )


# The game's annual Intercontinental Cup (competition 1 / regulation 1) in its current
# six-team, five-match format. The dates are 26 Aug, 19 Sep, 9 Dec, 12 Dec and 16 Dec;
# the AFC and CAF champions alternate in the play-off from 2026.
NATIVE_ICC_REG = 1
ICC_ROTATION_YEAR = 2026
ICC_DAYS = (238, 262, 343, 346, 350)
ICC_NATIVE_REGS = {"afc": 16, "ofc": 1678, "conmebol": 10, "uefa": 4}


def wire_icc(world_dir, pl):
    """Give the game's own competition 1 the real 5-round Intercontinental Cup."""
    cups = pl.get("cup_ids") or {}
    # A cup's winner is found on its knockout regulation (mkccup's `ko`); a straight knockout
    # has the same id as its group regulation, so `reg` is only a fallback.
    caf_cup = cups.get("ccup:FL_CAFCL") or {}
    concacaf_cup = cups.get("ccup:FL_CONCACAF") or {}
    caf = caf_cup.get("ko") or caf_cup.get("reg")
    concacaf = concacaf_cup.get("ko") or concacaf_cup.get("reg")
    ofc = next(
        (L["rid"] for L in pl.get("leagues", []) if L.get("name") == "OFC Pro League"),
        ICC_NATIVE_REGS["ofc"],
    )
    if not caf or not concacaf:
        raise B.BuildError(
            "Intercontinental Cup: the CAF/CONCACAF champions' regulations are not in the plan"
        )
    values = [
        NATIVE_ICC_REG,
        ICC_ROTATION_YEAR,
        ICC_NATIVE_REGS["afc"],
        ofc,
        caf,
        ICC_NATIVE_REGS["conmebol"],
        concacaf,
        ICC_NATIVE_REGS["uefa"],
        *ICC_DAYS,
    ]
    line = "sline fl26_swiss_icc " + " ".join(str(v) for v in values)
    path = os.path.join(world_dir, "fl26world.txt")
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        ending = "\r\n" if "\r\n" in f.read(4096) else "\n"
        f.seek(0)
        lines = f.read().splitlines()
    lines = [l for l in lines if not l.startswith("sline fl26_swiss_icc ")]
    at = next(
        (i + 1 for i, l in enumerate(lines) if l.startswith("cupdraw ")), len(lines)
    )
    lines[at:at] = [line]
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(ending.join(lines) + ending)
    print(
        "Native Intercontinental Cup wired: six champions, five matches (AFC %d, OFC %d, CAF %d, "
        "CONMEBOL %d, CONCACAF %d, UEFA %d)"
        % (
            ICC_NATIVE_REGS["afc"],
            ofc,
            caf,
            ICC_NATIVE_REGS["conmebol"],
            concacaf,
            ICC_NATIVE_REGS["uefa"],
        ),
        flush=True,
    )


def top_leagues(merged):
    """{country name: first-division league} for the recipe's own leagues."""
    out = {}
    for L in merged["leagues"]:
        if not L.get("above") and L.get("country") not in out:
            out[L["country"]] = L
    return out


def seed_cup(league, number, positions):
    """Add [position, competition] places to a league, without repeating a place."""
    places = league.setdefault("europe", [])
    have = {(int(e[0]), int(e[1])) for e in places}
    added = 0
    for pos in positions:
        key = (int(pos), int(number))
        if key not in have:
            places.append([key[0], key[1]])
            have.add(key)
            added += 1
    return added


def clear_cup(league, numbers):
    """Forget old places of these competitions before seeding them again."""
    league["europe"] = [e for e in league.get("europe", []) if int(e[1]) not in numbers]


def clear_pre_cup(league, numbers):
    """Forget the preliminary-round marks of these competitions."""
    league["europe_pre"] = [
        e for e in league.get("europe_pre", []) if int(e[1]) not in numbers
    ]


def add_concacaf_cups(merged, base):
    """PR #172's CONCACAF club cups, shaped for this engine's group/KO cups.

    Champions Cup: 27 clubs -- Canada's 2nd through 5th go straight to the
    round of 16, the other 22 clubs (including Canada's champion) come from
    eleven two-leg ties. Every league may name a finishing position only
    once, so the other cups are
    split: CFU 2, Caribbean 3/4, Central America 2/3/4 and Liga MX 1..16 for
    the Leagues Cup. Mexico's four Champions Cup places move to Canada.
    """
    own = {14, 20, 21, 22, 23}
    for league in merged["leagues"]:
        clear_cup(league, own)
    by_country = top_leagues(merged)

    mexican = by_country.get("Mexico")
    canadian = by_country.get("Canada")
    if mexican:
        clear_cup(mexican, {13})
        clear_pre_cup(mexican, {13})
    if canadian:
        clear_pre_cup(canadian, {13})
        seed_cup(canadian, 13, (2, 3, 4, 5))
    grenadian = by_country.get("Grenada")
    if grenadian:
        clear_cup(grenadian, {13})
        clear_pre_cup(grenadian, {13})

    count = 0
    for name in CARIBBEAN:
        league = by_country.get(name)
        if league and seed_cup(league, 20, (2,)):
            count += 1
        if count >= 8:
            break
    print("CFU seeds", count, flush=True)

    count = 0
    for name in CARIBBEAN:
        league = by_country.get(name)
        if not league:
            continue
        for pos in (3, 4):
            count += seed_cup(league, 22, (pos,))
            if count >= 16:
                break
        if count >= 16:
            break
    print("Caribbean Cup seeds", count, flush=True)

    count = 0
    for pos in (2, 3, 4):
        for name in CENTRAL_AMERICA:
            league = by_country.get(name)
            if not league:
                continue
            count += seed_cup(league, 23, (pos,))
            if count >= 16:
                break
        if count >= 16:
            break
    print("Central American Cup seeds", count, flush=True)

    places = seed_cup(mexican, 21, range(1, 17)) if mexican else 0
    print("Leagues Cup Liga MX seeds", places, flush=True)

    count = 0
    for name in OCEANIA:
        league = by_country.get(name)
        if not league:
            continue
        for pos in (2, 3):
            count += seed_cup(league, 14, (pos,))
            if count >= 16:
                break
        if count >= 16:
            break
    print("OFC Champions League seeds", count, flush=True)


# New Zealand's real pyramid (2026): three regional leagues send 4 + 3 + 2 clubs up to the
# twelve-club National League. The three regional winners are not promoted automatically in the
# game's engine -- the group setter moves the set at the season's end -- but the places, the tier
# and the Master League slots are all real, so the whole system plays as a pyramid.
NZ_NATIONAL_NAME = "New Zealand National League"
NZ_NATIONAL_CLUBS = [
    "Auckland City FC",
    "Auckland FC Reserves",
    "Auckland United FC",
    "Eastern Suburbs AFC",
    "Western Springs AFC",
    "Wellington Olympic AFC",
    "Miramar Rangers AFC",
    "Napier City Rovers AFC",
    "Phoenix Reserves",
    "Cashmere Technical",
    "Christchurch United",
    "Coastal Spirit",
]
NZ_SOUTHERN_NAME = "Southern League"
NZ_SOUTHERN_CLUBS = [
    "FC Nelson",
    "Rangers AFC Blenheim",
    "St. Albans Shirley FC",
    "Grants Braes AFC",
    "Tahuna FC",
    "West Coast Rangers FC",
    "Geraldine FC",
    "Dunedin City Royals",
    "Nelson Suburbs",
    "Ferrymead Bays",
    "Halswell United",
    "Waimakariri United",
]
NZ_SOUTHERN_NEWLIFE = [
    101835,
    101901,
    101902,
    104208,
    102018,
    102092,
    111329,
    None,
    None,
    None,
    None,
    None,
]


def add_new_zealand_pyramid(merged):
    """Northern, Central and a new Southern league under a 12-club National League.

    Called after add_world_coverage so the Chatham Cup stays where GigaPack put it (on Northern)
    and before add_concacaf_cups so the OFC Champions League is seeded from the new top division.
    """
    by_name = {L.get("name"): L for L in merged["leagues"]}
    if NZ_NATIONAL_NAME in by_name:
        return
    northern = by_name.get("NRFL Northern League") or by_name.get("Northern League")
    central = by_name.get("Central League")
    if not northern or not central:
        raise B.BuildError("New Zealand pyramid: Northern or Central League is missing")
    for league, places in ((northern, 4), (central, 3)):
        league["above"] = NZ_NATIONAL_NAME
        league["exchange"] = places
        league.pop(
            "season", None
        )  # a lower division follows its top division's calendar
    national = {
        "name": NZ_NATIONAL_NAME,
        "country": "New Zealand",
        "clubs": len(NZ_NATIONAL_CLUBS),
        "legs": 2,
        "exchange": 0,
        "relegate": 9,
        "season": "calendar",
        "club_names": list(NZ_NATIONAL_CLUBS),
    }
    southern = {
        "name": NZ_SOUTHERN_NAME,
        "country": "New Zealand",
        "clubs": len(NZ_SOUTHERN_CLUBS),
        "legs": 2,
        "above": NZ_NATIONAL_NAME,
        "exchange": 2,
        "club_names": list(NZ_SOUTHERN_CLUBS),
        "newlife": {"clubs": list(NZ_SOUTHERN_NEWLIFE), "version": "1.6b4"},
    }
    merged["leagues"].extend([national, southern])
    print(
        "New Zealand pyramid: National %d, Northern 4 + Central 3 + Southern 2 in, 9 down"
        % len(NZ_NATIONAL_CLUBS),
        flush=True,
    )


GIGA_REAL_PYRAMIDS = (
    ("Eerste Divisie", "Netherlands", 20, 21, 3, None),
    ("Tweede Divisie", "Netherlands", 18, "Eerste Divisie", 2, None),
    ("TFF 1. Lig", "Turkey", 20, 118, 3, None),
    ("TFF 2. Lig Beyaz Grup", "Turkey", 18, "TFF 1. Lig", 2, 4),
    ("TFF 2. Lig K\u0131rm\u0131z\u0131 Grup", "Turkey", 17, "TFF 1. Lig", 2, 2),
    (
        "TFF 3. Lig 1. Grup",
        "Turkey",
        18,
        "TFF 2. Lig K\u0131rm\u0131z\u0131 Grup",
        2,
        None,
    ),
    ("TFF 3. Lig 2. Grup", "Turkey", 18, "TFF 2. Lig Beyaz Grup", 2, None),
    ("TFF 3. Lig 3. Grup", "Turkey", 18, "TFF 2. Lig Beyaz Grup", 2, None),
)


def enforce_giga_real_pyramids(merged):
    """Keep GigaPack's complete Netherlands and Turkey league systems intact.

    The top divisions are native (rid 21 / 118); every lower division comes
    from GigaPack. A later world-coverage or cup pass must not rename, drop or
    rewire any of these eight leagues.
    """
    by_name = {L.get("name"): L for L in merged["leagues"]}
    for name, country, clubs, above, exchange, relegate in GIGA_REAL_PYRAMIDS:
        league = by_name.get(name)
        if league is None:
            raise B.BuildError("%s: GigaPack league is missing" % name)
        league["country"] = country
        league["clubs"] = clubs
        league["above"] = above
        league["exchange"] = exchange
        league["relegate"] = relegate
    print(
        "GigaPack real pyramids: Netherlands Eerste 20 / Tweede 18; "
        "Turkey 1. Lig 20 / Beyaz 18 / Kirmizi 17 / three 3. Lig groups of 18",
        flush=True,
    )


def enforce_portugal_pyramid(merged):
    """Keep GigaPack's Portugal pyramid intact; only fix ours when Giga did not ship it."""
    by_name = {L.get("name"): L for L in merged["leagues"]}
    needed = ["Liga 3 North", "Liga 3 South"] + [
        "Campeonato de Portugal " + g for g in "ABCD"
    ]
    if any(name not in by_name for name in needed):
        print("Portugal pyramid: kept GigaPack's Liga 3 groups", flush=True)
        return
    for name in ("Liga 3 North", "Liga 3 South"):
        by_name[name]["above"] = "Liga Portugal 2"
    by_name["Liga 3 North"]["exchange"] = 4
    for group in "ABCD":
        name = "Campeonato de Portugal " + group
        by_name[name]["above"] = "Liga 3 North"
        by_name[name]["exchange"] = 1
    print(
        "Portugal pyramid: Liga 3 above the four Campeonato de Portugal series",
        flush=True,
    )


BELGIAN_LOWER = (
    (
        "Belgian Division 2 VV A",
        16,
        "Nationale 1 VV",
        1,
        1,
        (
            "Racing Gent",
            "Gullegem",
            "Petegem",
            "Oudenaarde",
            "Oostkamp",
            "Torhout",
            "Jong Essevee",
            "Lebbeke",
            "Westhoek",
            "Diksmuide-Oostende",
            "Hamme",
            "Kalken",
            "Mandel United",
            "Wetteren",
            "Jong KV Mechelen",
            "Sint-Eloois-Winkel",
        ),
    ),
    (
        "Belgian Division 2 VV B",
        16,
        "Nationale 1 VV",
        1,
        1,
        (
            "Bocholt",
            "Hades",
            "Berchem Sport",
            "Tongeren",
            "KRC Mechelen",
            "Rupel Boom",
            "Termien",
            "Wellen",
            "Berg en Dal",
            "Jong STVV",
            "Cappellen",
            "Londerzeel",
            "Nijlen",
            "Young Reds Antwerp",
            "Rotselaar",
            "City Pirates",
        ),
    ),
    (
        "Belgian Division 2 ACFF",
        16,
        "Nationale 1 ACFF",
        1,
        2,
        (
            "Acren-Lessines",
            "Ganshoren",
            "Jette",
            "La Calamine",
            "CSE Manageoise",
            "Ostiches-Ath",
            "Verviers",
            "Aywaille",
            "Union Hutoise",
            "Raeren-Eynatten",
            "Binche",
            "Braine",
            "Richelle United",
            "Sporting Bruxelles",
            "Tilff",
            "Tournai",
        ),
    ),
    (
        "Belgian Division 3 VV A",
        16,
        "Belgian Division 2 VV A",
        1,
        None,
        (
            "Berlare",
            "Blankenberge",
            "Olsa Brakel",
            "Boezinge",
            "Drongen",
            "Elene-Grotenberge",
            "Erpe-Mere",
            "Fenixx BeigHum",
            "Huldenberg",
            "Lauwe",
            "Lede",
            "Tempo Overijse",
            "Rumbeke",
            "Sint-Denijs Sport",
            "Voorde-Appelterre",
            "Wambeek Ternat",
        ),
    ),
    (
        "Belgian Division 3 VV B",
        16,
        "Belgian Division 2 VV B",
        1,
        None,
        (
            "Achel",
            "Betekom",
            "Bevel",
            "De Kempen",
            "Geel",
            "Lommel SK B",
            "Sint-Lenaarts",
            "Schoonbeek-Beverst",
            "Turnhout",
            "Zepperen-Brustem",
            "Wezel",
            "Wilrijk",
            "Zwarte Leeuw",
            "Lille United",
            "Pelt",
            "Elewijt",
        ),
    ),
    (
        "Belgian Division 3 ACFF A",
        16,
        "Belgian Division 2 ACFF",
        1,
        None,
        (
            "Aische",
            "Arquet",
            "Biesme",
            "Buzet",
            "Ciney",
            "Condruzien",
            "Evelette-Jallet",
            "Evere",
            "Kosova Schaerbeek",
            "Jodoigne",
            "La Louviere Centre",
            "La Louviere U23",
            "Loyers",
            "Monceau",
            "Stade Mouscronnois",
            "Saint-Michel",
        ),
    ),
    (
        "Belgian Division 3 ACFF B",
        16,
        "Belgian Division 2 ACFF",
        1,
        None,
        (
            "Aubel",
            "Du Geer",
            "Elsautoise",
            "Eupen 1963",
            "Eupen U23",
            "Gouvy",
            "Hamoir",
            "Harre-Manhay",
            "Libramont",
            "Marloie Sport",
            "Messancy",
            "Momalloise",
            "Mormont",
            "Oppagne-Weris",
            "Sprimont",
            "Waremmien",
        ),
    ),
)

DUTCH_LOWER = (
    (
        "Derde Divisie A",
        18,
        "Tweede Divisie",
        1,
        2,
        (
            "ADO '20",
            "DOVO",
            "DVS '33",
            "VV Eemdijk",
            "Excelsior '31",
            "SC Genemuiden",
            "Harkemase Boys",
            "Hercules",
            "VV Hoogeveen",
            "HSC '21",
            "SV Huizen",
            "ROHDA Raalte",
            "VV Scherpenzeel",
            "Sparta Nijkerk",
            "Sportlust '46",
            "VV Staphorst",
            "TEC",
            "SV Urk",
        ),
    ),
    (
        "Derde Divisie B",
        18,
        "Tweede Divisie",
        1,
        2,
        (
            "ASWH",
            "Blauw Geel '38",
            "FC Lisse",
            "VV Gemert",
            "VV GOES",
            "Groene Ster",
            "VV Kloetinge",
            "VV Noordwijk",
            "RBC",
            "Rijnvogels",
            "SVV Scheveningen",
            "SteDoCo",
            "SV Meerssen",
            "TOGB",
            "UDI '19",
            "UNA",
            "VVSB",
            "Zwaluwen",
        ),
    ),
    (
        "Vierde Divisie A",
        16,
        "Derde Divisie A",
        1,
        None,
        (
            "AFC '34",
            "Ajax Amateurs",
            "RKVV DEM",
            "DVVA",
            "FC Aalsmeer",
            "HBC",
            "HVV Hollandia",
            "SV Hoofddorp",
            "JOS Watergraafsmeer",
            "SV Kampong",
            "ODIN '59",
            "VPV Purmersteijn",
            "SJC",
            "AVV Swift",
            "Ter Leede",
            "Victoria",
        ),
    ),
    (
        "Vierde Divisie B",
        16,
        "Derde Divisie A",
        1,
        None,
        (
            "VV Capelle",
            "FC 's-Gravenzande",
            "RKSV Halsteren",
            "HBS",
            "VV Heerjansdam",
            "De Jodan Boys",
            "Quick '20 Den Haag",
            "RKAVV",
            "SC Feyenoord",
            "VV SHO",
            "Smitshoek",
            "SV Poortugaal",
            "VOC",
            "VUC",
            "Westlandia",
            "XerxesDZB",
        ),
    ),
    (
        "Vierde Divisie C",
        16,
        "Derde Divisie B",
        1,
        None,
        (
            "Achilles Veen",
            "AWC",
            "Baronie",
            "VV Dongen",
            "EVV",
            "Juliana '31",
            "SV Laar",
            "LRC",
            "MASV",
            "Mierlo-Hout",
            "OJC Rosmalen",
            "SV Orion",
            "Unitas '30",
            "Valkenswaard",
            "SV Venray",
            "RKSV Wittenhorst",
        ),
    ),
    (
        "Vierde Divisie D",
        16,
        "Derde Divisie B",
        1,
        None,
        (
            "AZSV",
            "DETO",
            "DZC '68",
            "Flevo Boys",
            "VV Heino",
            "VV Hoogland",
            "HZVV",
            "NEO",
            "Olde Veste",
            "ONS Sneek",
            "PKC '83",
            "Quick '20",
            "SDV Barneveld",
            "SVZW",
            "TVC '28",
            "WHC",
        ),
    ),
)


GERMAN_REGIONALLIGA_RELEGATE = {
    "Regionalliga Nord": 3,
    "Regionalliga Nordost": 2,
    "Regionalliga West": 4,
    "Regionalliga Südwest": 2,
    "Regionalliga Bayern": 2,
}


def fix_german_regionalligas(merged):
    """GigaPack's five Regionalligas take the 13 promoted Oberliga champions."""
    for L in merged["leagues"]:
        down = GERMAN_REGIONALLIGA_RELEGATE.get(L["name"])
        if down is not None:
            L["relegate"] = down
    print("German Regionalligas: 13 Oberliga promotions shared 3/2/4/2/2", flush=True)


def build_five_level_pyramids(merged):
    """Belgium and the Netherlands: five real levels, groups where the country has them.

    GigaPack ships both second divisions and Belgium's two third-division groups. The
    fourth and fifth levels are built here from the real 2025/26 club lists. Group
    exchanges add up at every level and fl26chain.dll moves a whole set at once.
    """
    by_name = {L.get("name"): L for L in merged["leagues"]}
    for name, down in (
        ("Challenger Pro League", 2),
        ("Nationale 1 VV", 2),
        ("Nationale 1 ACFF", 1),
        ("Belgian Division 2 VV A", 1),
        ("Belgian Division 2 VV B", 1),
        ("Belgian Division 2 ACFF", 2),
        ("Tweede Divisie", 2),
        ("Derde Divisie A", 2),
        ("Derde Divisie B", 2),
    ):
        parent = by_name.get(name)
        if parent is not None:
            parent["relegate"] = down
    made = 0
    for country, rows in (
        ("Belgium", BELGIAN_LOWER),
        ("Netherlands", DUTCH_LOWER),
    ):
        for name, clubs, above, exchange, relegate, club_names in rows:
            league = by_name.get(name)
            if league is None:
                league = {"name": name, "country": country}
                merged["leagues"].append(league)
                by_name[name] = league
                made += 1
            league.update(
                {
                    "clubs": clubs,
                    "legs": 2,
                    "above": above,
                    "exchange": exchange,
                    "group_label": name,
                    "club_names": list(club_names),
                    "europe": [],
                }
            )
            if relegate is not None:
                league["relegate"] = relegate
    print(
        "Five-level pyramids: Belgium 2 -> 2 groups -> 3 groups -> 4 groups; "
        "Netherlands 2 -> 3 -> 2 groups -> 4 groups (%d new leagues)" % made,
        flush=True,
    )


def add_ofc_pro_league(merged):
    """The real OFC Professional League (2026), beside the playable OFC Select XI league."""
    if any(L.get("name") == "OFC Pro League" for L in merged["leagues"]):
        return
    clubs = [
        "Auckland FC",
        "South Island United",
        "Bula FC",
        "PNG Hekari",
        "Solomon Kings",
        "Tahiti United",
        "Vanuatu United",
        "South Melbourne FC",
        "Suva FC",
        "AS Magenta",
        "Auckland City FC",
        "Wellington Olympic AFC",
    ]
    merged["leagues"].append(
        {
            "name": "OFC Pro League",
            "country": "New Zealand",
            "clubs": len(clubs),
            "legs": 2,
            "exchange": 0,
            "season": "calendar",
            "club_names": clubs,
        }
    )
    print("OFC Pro League clubs", len(clubs), flush=True)


def add_world_coverage(merged, base):
    """One first division, national cup and super cup for every country of Country.bin.

    Countries with a native top division keep it: they only get a super cup through
    game_cups when the shipped tables have none.  Our own countries get cup= and
    supercup= on the league that already carries the national cup, so no cup is
    duplicated.  CFU is a continental cup in fl26world.CCUPS, not a recipe setting.
    """
    name_to_fid, fid_to_name, native, native_cups, native_supers = country_map(base)
    all_fids = {f for f in name_to_fid.values() if f != 260}
    by_country = {}
    for L in merged["leagues"]:
        by_country.setdefault(L["country"], []).append(L)
    our_cups, our_supers = set(), set()
    for name, leagues in by_country.items():
        fid = name_to_fid.get(name)
        for L in leagues:
            if L.get("cup"):
                our_cups.add(fid)
            if L.get("supercup"):
                our_supers.add(fid)

    def add_game_super(rid, name):
        for c in merged.setdefault("game_cups", []):
            if int(c.get("league")) == rid:
                c["super_cup"] = True
                c.setdefault("super_name", name + " Super Cup")
                return
        merged["game_cups"].append(
            {
                "league": rid,
                "league_cup": False,
                "super_cup": True,
                "super_name": name + " Super Cup",
            }
        )

    for c in merged.get("game_cups") or []:
        if c.get("super_cup"):
            native_supers.add(name_to_fid.get(native.get(int(c.get("league")))))

    missing_league = sorted(
        f
        for f in all_fids
        if f not in {name_to_fid.get(n) for n in by_country}
        and f not in {name_to_fid.get(n) for n in native}
    )
    made = 0
    for fid in missing_league:
        name = fid_to_name[fid]
        league = {
            "name": FIRST_NAMES.get(name, name + " Premier League"),
            "country": name,
            "clubs": FIRST_CLUBS,
            "legs": 2,
            "exchange": 3,
            "season": "august" if B.confederations(base).get(fid) == 2 else "calendar",
            "club_names": [
                "%s Club %02d" % (name, i) for i in range(1, FIRST_CLUBS + 1)
            ],
        }
        merged["leagues"].append(league)
        by_country.setdefault(name, []).append(league)
        made += 1

    cups, supers, game_supers = 0, 0, 0
    for fid in sorted(all_fids):
        name = fid_to_name[fid]
        leagues = by_country.get(name) or []
        need_cup = fid not in native_cups and fid not in our_cups
        need_super = fid not in native_supers and fid not in our_supers
        if not need_cup and not need_super:
            continue
        if leagues:
            top = next((L for L in leagues if not L.get("above")), leagues[0])
            if need_cup:
                top["cup"] = True
                our_cups.add(fid)
                cups += 1
            if need_super:
                if not top.get("cup"):
                    rid = next((r for r, n in native.items() if n == name), None)
                    if rid is None:
                        raise B.BuildError(
                            "%s: a super cup needs the national cup first" % name
                        )
                    add_game_super(rid, name)
                    native_supers.add(fid)
                    game_supers += 1
                else:
                    top["supercup"] = True
                    our_supers.add(fid)
                    supers += 1
        else:
            rid = next((r for r, n in native.items() if n == name), None)
            if rid is None:
                raise B.BuildError("%s: no league to carry a super cup" % name)
            add_game_super(rid, name)
            native_supers.add(fid)
            game_supers += 1
    print(
        "coverage: %d new leagues, %d cups, %d super cups, %d game super cups"
        % (made, cups, supers, game_supers),
        flush=True,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--plan-only", action="store_true", help="write the plan but do not build"
    )
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    os.environ.setdefault("FL26_BUILD_TIMES", "1")

    # Phase 0 (30.11.2026): the build used to go silent for tens of minutes because
    # leaguebuilder.build buffers its log. These marks say where the wall time goes.
    started = time.time()
    last = [started]

    def mark(what):
        now = time.time()
        print(
            "[time] %-32s %7.1f s (total %7.1f s)"
            % (what, now - last[0], now - started),
            flush=True,
        )
        last[0] = now

    staging = OUT
    modules = os.path.join(staging, "SiderAddons", "modules")
    os.makedirs(modules, exist_ok=True)
    srcmods = os.path.join(B.siderdir.find(GAME), "modules")
    for name in ("fl26match.lua", "fl26slots250.lua"):
        shutil.copy2(os.path.join(srcmods, name), os.path.join(modules, name))
    caps_lua = os.environ.get("FL26_CAPS_LUA") or os.path.join(srcmods, "fl26caps.lua")
    shutil.copy2(caps_lua, os.path.join(modules, "fl26caps.lua"))
    for name in (
        "fl26join.dll",
        "fl26swiss.dll",
        "fl26chain.dll",
        "fl26confgroups.dll",
    ):
        src = os.path.join(ROOT, "tools", "native", name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(modules, name))
    with open(os.path.join(staging, "FL_2027.exe"), "wb") as f:
        f.write(b"MZ")
    B.use_game(staging)
    B.EXTRA_RESERVED.update(HOME_CWC_REG_IDS)
    B.AVOID_CIDS.add(HOME_CWC_CID)
    B.SQUAD_BASE = B.SQUAD = B.SQUAD_FIT = B.SQUAD_MAX = 40
    print(
        "MODE cid=%d top=%s wide=%s slots=%d"
        % (
            B.W.CID_MAX,
            B.TOP_BAND if hasattr(B, "TOP_BAND") else "?",
            B.WIDE_BAND if hasattr(B, "WIDE_BAND") else "?",
            B.W.SLOT_COUNT if hasattr(B.W, "SLOT_COUNT") else 0,
        ),
        flush=True,
    )

    ours_plan = bigjson.load_path(CUR_PLAN)
    giga_plan = bigjson.load_path(GIGA_PLAN)
    author_plan = bigjson.load_path(AUTHOR_PLAN)
    apply_colombia_cd(ours_plan, log=print)
    shorten_spanish_names(ours_plan, log=print)
    base = B.base_dir(BASE)
    ours_recipe = B.recipe_from_plan(ours_plan, base)
    giga_recipe = B.recipe_from_plan(giga_plan, base)
    author_recipe = B.recipe_from_plan(author_plan, base)
    mark("load plans + recipes")

    # GigaPack is the winner: every league, club, cup and id it brings stays.
    merged = copy.deepcopy(giga_recipe)
    merged["world"] = WORLD
    merged["squad"] = 40
    crest_sources = {}
    stats = {
        "exact": 0,
        "variant": 0,
        "placeholder": 0,
        "new": 0,
        "crests": 0,
        "clubs": 0,
        "argentina": 0,
    }
    merge_author_argentina(merged, author_recipe, ours_plan, giga_plan, stats)
    add_our_leagues(merged, ours_recipe, stats)
    merge_giga_primera_c(merged, log=print)
    merge_giga_serie_d(merged, log=print)
    mark("Argentina/Brazil merges")

    # The author's Argentina and our additions are new to GigaPack's ids.
    prev_plan, giga_arg = merged_prev_plan(giga_plan, author_plan)
    print(
        "id precedence: GigaPack %d leagues (%d Argentine kept), PR171 adds %d"
        % (len(giga_plan.get("leagues") or []), giga_arg, stats["argentina"]),
        flush=True,
    )

    # GigaPack was built against the FL26 base: ids it calls its own are game clubs in
    # our FL27 base.  Hand those places back to the game instead of claiming them.
    import pesdb

    raw = pesdb.wesys_unpack(open(os.path.join(BASE, "Team.bin"), "rb").read())
    game_ids = {
        int.from_bytes(raw[o + B.W.T_ID : o + B.W.T_ID + 4], "little")
        for o in range(0, len(raw), B.W.T_REC)
    }
    converted = 0
    for L in merged["leagues"]:
        gc = {
            int(e["at"]): e
            for e in L.get("game_clubs") or []
            if e.get("at") is not None
        }
        cids = list(L.get("club_ids") or [])
        for i, tid in enumerate(cids):
            t = int(tid) if str(tid or "").strip().isdigit() else None
            if t in game_ids and i not in gc:
                gc[i] = {"at": i, "id": t, "keep": True}
                cids[i] = None
                converted += 1
        if gc:
            L["game_clubs"] = [gc[k] for k in sorted(gc)]
        if cids:
            L["club_ids"] = cids
    print("game club ids handed back", converted, flush=True)

    # Giga's three Argentine leagues keep their real clubs, but two of them still
    # play in those competitions on FL27.  The game needs a free club to take each
    # place so the original keeps its continental places, as GigaPack intended.
    info = B.game_info(base)
    busy = {
        int(g["id"])
        for L in merged["leagues"]
        for g in (L.get("game_clubs") or [])
        if isinstance(g.get("id"), int)
    }
    free = [
        tid
        for tid in sorted(info.get("clubs") or {})
        if tid not in busy
        and not (info.get("entries") or {}).get(tid)
        and not B.game_club_problem(info, tid)
    ]
    swapped = 0
    for L in merged["leagues"]:
        if L.get("name") not in ARG_GIGA_KEEP.values():
            continue
        # a competition of the game's keeps the field the game gave it: filling one of its
        # places with any free club put Schalke in the Argentine Primera Nacional
        if isinstance(L.get("cid"), int) and L["cid"] < 256:
            continue
        for g in L.get("game_clubs") or []:
            tid = g.get("id")
            if not isinstance(tid, int) or g.get("swap") is not None:
                continue
            if not B.game_club_where(info, tid, g.get("keep")):
                continue
            if not free:
                raise B.BuildError("no free game club to take %s's place" % tid)
            g["swap"] = free.pop(0)
            busy.add(g["swap"])
            swapped += 1
    print("GigaPack Argentine places swapped", swapped, flush=True)
    mark("game clubs + place swaps")

    # Giga's ids for these two leagues collide with our Primera C groups; plan() gives
    # them fresh ids from the free pool, so both pyramids can stand next to ours.
    # Regulation 115 was Belgium's top flight in FL26; in FL27 it is the type-9 shell,
    # and the league itself is 155 ("Regular season", Jupiler Pro League).
    for L in merged["leagues"]:
        if L["name"] == "Challenger Pro League":
            L["above"] = 155
        elif L["name"] in ("Nationale 1 VV", "Nationale 1 ACFF"):
            L["above"] = "Challenger Pro League"
        elif L["name"] == "Ligue 3":
            L["cup_join"] = None
        if (
            L["name"] == "Tercera División A"
            and L.get("above") == "Segunda División Profesional"
            and any(x["name"] == "Segunda Division Chile" for x in merged["leagues"])
        ):
            L["above"] = "Segunda Division Chile"

    add_world_coverage(merged, base)
    add_new_zealand_pyramid(merged)
    enforce_giga_real_pyramids(merged)
    enforce_portugal_pyramid(merged)
    fix_german_regionalligas(merged)
    build_five_level_pyramids(merged)
    BZ.apply(merged, ours_plan, base, log=print)
    add_concacaf_cups(merged, base)
    add_ofc_pro_league(merged)
    mark("coverage/pyramids/cups")

    # The FL27 academy pack is built by the plan, not shipped with ids: bring it
    # in after the coverage pass so its youth leagues do not ask for senior
    # national cups, and before plan()/fit() so it gets ids and 30-place squads.
    AP.apply(merged, base, log=print)

    # the academy pack pins two of its leagues on cids 25 and 26 and on their slots, which are
    # the game's own: a league of ours never sits on a native cid or slot, so those two are let
    # to plan() like the rest of them
    def _num(v):
        if isinstance(v, str) and v.strip().isdigit():
            return int(v.strip())
        return v if isinstance(v, int) else None

    moved = 0
    for L in merged["leagues"]:
        cid, slot = _num(L.get("cid")), _num(L.get("slot"))
        if cid is not None and cid < 256:
            L.pop("cid", None)
            moved += 1
        if slot is not None and slot < 362:
            L.pop("slot", None)
    if moved:
        print("native cids given up by our leagues:", moved, flush=True)
    mark("academy pack")
    RE.inject(merged, base, log=print)
    mark("OFC expansion")

    trimmed = fit_player_changes(merged, 40)
    print("player changes trimmed to 40 places", trimmed, flush=True)
    mark("fit player changes")

    recipe_path = os.path.join(OUT, "combined-recipe.json")
    write_json(merged, recipe_path)
    print(
        "recipe",
        stats,
        "leagues",
        len(merged["leagues"]),
        "pins",
        len(merged.get("newlife_ids") or {}),
        flush=True,
    )
    mark("write combined recipe")

    CG.annotate(merged)
    pl = B.plan(merged, base, prev=prev_plan)
    mark("plan")
    import giga_visuals

    logos = pl.get("confederation_logos") or {}
    logos.update(giga_visuals.prepare_confederation_logos(OUT, log=print))
    pl["confederation_logos"] = logos
    pl["folder_emblems"] = SF.jobs()
    BZ.tiers(pl)
    restore_giga_home_cups(pl, giga_plan)
    set_cwc_access(pl, base)
    print(
        "cups in plan",
        len(pl.get("ccups") or []),
        len(pl.get("home_cups") or []),
        len(pl.get("game_supers") or []),
        flush=True,
    )
    mark("tiers/cups")
    assert len({L["name"].strip().lower() for L in pl["leagues"]}) == len(pl["leagues"])
    plan_path = os.path.join(OUT, "leaguebuilder-plan.json")
    write_json(pl, plan_path)
    mark("write plan")
    import giga_visuals

    giga_visuals.make_map(
        plan_path, os.path.join(OUT, giga_visuals.MAP_FILE), log=print
    )
    rids = [L["rid"] for L in pl["leagues"]]
    cids = [L["cid"] for L in pl["leagues"]]
    slots = [L["slot"] for L in pl["leagues"]]
    print(
        "plan",
        len(pl["leagues"]),
        "rids",
        min(rids),
        max(rids),
        "cids",
        min(cids),
        max(cids),
        "slots",
        min(slots),
        max(slots),
        flush=True,
    )
    crest_sources.update(map_giga_crests(pl, giga_plan, stats, log=print))
    print(
        "crest sources",
        len(crest_sources),
        "crest mapping",
        stats["crests"],
        flush=True,
    )
    mark("visual map + crests")

    global g_crest_sources
    g_crest_sources = crest_sources
    if args.plan_only:
        return

    # Staging build; the game copy is only read for its caps/modules.
    assert HOME_CWC_CID in B.AVOID_CIDS, (
        "the home Club World Cup's competition id is not reserved"
    )
    log = []

    def build_log(*parts):
        log.append(" ".join(str(p) for p in parts))

    # A finished build leaves modules/fl26world.txt in the staging tree. On the next build
    # B.build() would read it, take the world for live there and call switch_on(staging),
    # which has no sider.ini. It is written again at the end of this build.
    stale_world = os.path.join(modules, "fl26world.txt")
    if os.path.isfile(stale_world):
        os.remove(stale_world)
    B.build(pl, base, staging, True, log=build_log)
    mark("B.build")
    for line in log:
        if "time:" in line:
            print(line, flush=True)
    world = os.path.join(staging, "SiderAddons", "livecpk", WORLD)
    add_home_cwc(world)
    wire_home_cwc(world, pl)
    wire_icc(world, pl)
    W.wire(os.path.join(world, "fl26world.txt"))
    LF.apply(pl, os.path.join(world, "fl26world.txt"), log=print, base=base)
    print("build done", len(log), "log lines", flush=True)
    add_missing_nations(staging, base)
    normalize_national_squads(staging, base)
    NG.apply(staging, base, log=print)
    XC.apply(pl, world, base, log=print)
    import fix_national_teams as FNT

    FNT.install_flags(world, log=print)
    FNT.install_names(world, base=base, log=print)
    import national_extra as NE

    NE.apply(staging, base, log=print)
    RE.finish(staging, log=print)
    import fix_team_abbr as FTA

    FTA.normalise(os.path.join(world, "common", "etc", "pesdb", "Team.bin"), log=print)
    mark("post-build: world lines + nations")
    import pad_players as PP

    PP.apply(os.path.join(world, "common", "etc", "pesdb"), log=print)
    restamp_player_count(world)
    import carabao_world_lines as CW

    CW.wire(os.path.join(world, "fl26world.txt"))

    import senior_national_pools as SNP

    SNP.apply(world)
    import selection_emblems as SE

    SE.apply(world)

    shutil.copy2(
        os.path.join(world, "fl26world.txt"),
        os.path.join(modules, "fl26world.txt"),
    )
    print("modules/fl26world.txt synced with the live world", flush=True)

    # the game's own competitions are never touched: the world is checked against the game's
    # tables before anything is copied to the game, and the build stops here if one changed
    import native_guard as NG2

    _baseline = os.path.join(ROOT, "out", "native-base.json")
    if os.path.isfile(_baseline):
        import json as _json

        with open(_baseline, encoding="utf-8") as f:
            _native = _json.load(f)
        _res = NG2.guard(world, _native)
        if _res["problems"]:
            for _p in _res["problems"][:20]:
                print(
                    "  native guard: cid %s %s: %s -> %s"
                    % (_p["cid"], _p["what"], _p.get("was", ""), _p.get("now", "")),
                    flush=True,
                )
            raise SystemExit(
                "native guard: %d problem(s) with the game's competitions -- nothing installed"
                % len(_res["problems"])
            )
        print(
            "native guard: names and club membership match for %d native competitions"
            % _res["competitions"],
            flush=True,
        )

    wide_lua = {
        "fl26comptab.wide.lua": "fl26comptab.lua",
        "fl26editlist.wide.lua": "fl26editlist.lua",
        "fl26catlist.wide.lua": "fl26catlist.lua",
        "fl26slots250.wide.fl27.lua": "fl26slots250.lua",
        "fl26rank.lua": "fl26rank.lua",
        "fl26confgroups.lua": "fl26confgroups.lua",
    }
    for src, dst in wide_lua.items():
        p = os.path.join(ROOT, "sider", "experimental", src)
        if os.path.isfile(p):
            shutil.copy2(p, os.path.join(modules, dst))
            print("wide module", dst, flush=True)
    conf_dll = os.path.join(HERE, "native", "fl26confgroups.dll")
    if os.path.isfile(conf_dll):
        shutil.copy2(conf_dll, os.path.join(modules, "fl26confgroups.dll"))
        print("wide module fl26confgroups.dll", flush=True)
    lang_src = os.environ.get("FL26_LANG_FILE") or os.path.join(
        ROOT, "sider", "fl26lang.txt"
    )
    if os.path.isfile(lang_src):
        shutil.copy2(lang_src, os.path.join(modules, "fl26lang.txt"))
    copy_giga_crests(
        os.path.join(staging, "SiderAddons", "livecpk", WORLD), crest_sources
    )
    copy_argentina_assets(world, log=print)
    import author_assets

    author_assets.carry(world, log=print)
    mark("modules + assets")


giga_only = {}
g_crest_sources = {}  # last plan's {our team id: Giga team id}, for a resumed build


def map_giga_crests(pl, giga_plan, stats, log=print):
    """Reuse GigaPack's crest templates: {our team id: Giga team id}."""
    ours = {L["name"]: L for L in pl.get("leagues") or []}
    gigas = {L["name"]: L for L in giga_plan.get("leagues") or []}
    mapped = {}
    for giga_name, our_name in VARIANTS.items():
        giga = gigas.get(giga_name)
        if giga is None:
            continue
        if our_name:
            names = [our_name]
        elif norm(giga_name) == "brasileirao serie d":
            key = "brasileirao serie d"
            names = [n for n in ours if norm(n).startswith(key + " ")]
        else:
            names = [n for n in ours if n == giga_name or n.startswith(giga_name + " ")]
        for name in names:
            club = ours.get(name)
            if club is not None:
                mapped.update(club_crests(club, giga, club, giga, stats))
    for name in ARG_GIGA_KEEP.values():
        giga = gigas.get(name)
        if giga is not None:
            mapped.update(club_crests(giga, giga, giga, giga, stats, replace_all=True))
    log("GigaPack crest templates mapped: %d" % len(mapped))
    return mapped


def copy_giga_crests(world_dir, sources):
    """Use GigaPack's crest templates for the clubs our world already owns."""
    import zipfile

    zip_path = os.environ.get("FL26_GIGA_ZIP") or r"D:\GigaPack-1.0.zip"
    prefix = "SiderAddons/livecpk/_FL26Megapack/common/render/symbol/flag/"
    suffix = ("_r.png", "_r_l.png", "_r_ll.png")
    wanted = {}
    for ours, theirs in sources.items():
        for s in suffix:
            wanted[prefix + "e_%06d%s" % (theirs, s)] = "e_%06d%s" % (ours, s)
    flag_dir = os.path.join(world_dir, "common", "render", "symbol", "flag")
    os.makedirs(flag_dir, exist_ok=True)
    copied = 0
    with zipfile.ZipFile(zip_path) as z:
        names = set(z.namelist())
        for src, dst in wanted.items():
            if src not in names:
                continue
            with z.open(src) as f:
                data = f.read()
            with open(os.path.join(flag_dir, dst), "wb") as f:
                f.write(data)
            copied += 1
    print("crest templates copied", copied, "of", len(wanted), flush=True)


def club_crests(cplan, gplan, cleague, gleague, stats, replace_all=False):
    """{our team id: Giga team id} for clubs whose names match or roster was replaced."""
    out = {}
    if not cplan or not gplan:
        return out
    cnames = cleague.get("club_names") or []
    gnames = gleague.get("club_names") or []
    ctids = cplan.get("teams") or []
    gtids = gplan.get("teams") or []
    for i, cn in enumerate(cnames):
        if i >= len(ctids) or not isinstance(ctids[i], int):
            continue
        if replace_all:
            src = gtids[i] if i < len(gtids) else None
        else:
            src = None
            for j, gn in enumerate(gnames):
                if j < len(gtids) and club_match(cn, gn):
                    src = gtids[j]
                    break
        if isinstance(src, int):
            out[ctids[i]] = src
            stats["crests"] += 1
    stats["clubs"] += len(cnames)
    return out


if __name__ == "__main__":
    if "--profile" in sys.argv:
        sys.argv.remove("--profile")
        import cProfile
        import pstats

        profile = cProfile.Profile()
        profile.enable()
        try:
            main()
        finally:
            profile.disable()
            out = os.path.join(OUT, "build-profile.out")
            profile.dump_stats(out)
            print("[profile] " + out, flush=True)
            pstats.Stats(profile).sort_stats("cumulative").print_stats(40)
    else:
        main()
