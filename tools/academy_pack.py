"""Add the Global Youth Academy Expansion .fl26pack to the combined recipe.

The pack carries 50 youth leagues (U17/U19), 852 clubs, their squads, crests,
kits and 280 Kit Server folders.  It is made for FL27 / Mod Studio 0.4.1, so its
player ids are assigned at build time: unpack it and merge its recipe into the
combined recipe before leaguebuilder.plan() runs.

The pack spells countries as in its own UI ("Usa", "South Africa"); the recipe
wants the ids of Country.bin.  The store keeps the unpacked 3.87 GiB on D:, the
same drive as the pack and the staging world, never in %TEMP%.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lbpackage as PK
import leaguebuilder as B

PACK = (
    os.environ.get("FL26_ACADEMY_PACK")
    or r"D:\Global-Youth-Academy-Expansion-1.1 league pack.fl26pack"
)
STORE = os.environ.get("FL26_ACADEMY_STORE") or r"D:\opencode-world-build\academy-pack"

# A recipe names a country by the name in Country.bin, not by its id; the
# pack spells a few of them its own way.  Keeping the name (not the id) also
# lets plan() pick the right flag and region.
COUNTRY_ALIAS = {
    "Usa": "Usa",
    "United States": "Usa",
    "USA": "Usa",
}

# The world already has 29 of FL27's 32 split leagues.  The pack adds two
# Scottish splits and eight Apertura/Clausura competitions; that would pass the
# limit and clash with the senior Apertura/calendar of Egypt, Canada, Uruguay
# and Mexico.  Keep their clubs, squads, crests and cups, but play those youth
# leagues as ordinary double round robins.  Morocco's two stay Apertura.
PLAIN_LEAGUES = (
    "CAS U17 Elite League",
    "CAS U19 Elite League",
    "Egyptian U17 Premier League",
    "Egyptian U19 Premier League",
    "Canadian U17 Premier League",
    "Canadian U19 Premier League",
    "Campeonato Uruguayo Juvenil A Sub-17",
    "Campeonato Uruguayo Juvenil A Sub-19",
)


def _fit_leagues(piece):
    plain = set(PLAIN_LEAGUES)
    for L in piece.get("leagues", []):
        if L["name"] in plain:
            L.pop("split", None)
            L.pop("apertura", None)
            L["legs"] = 2
        if L["name"] == "Liga MX U19":
            L.pop("season", None)


def enabled():
    return bool(PACK) and PACK.lower() not in ("0", "none", "off")


def _load(base):
    man = PK.manifest(PACK)
    folder = os.path.join(STORE, PK.tag_of(man))
    recipe = os.path.join(folder, "recipe.json")
    cached = None
    if os.path.isfile(recipe):
        try:
            cached = json.load(open(recipe, encoding="utf-8"))
            old = json.load(
                open(os.path.join(folder, "manifest.json"), encoding="utf-8")
            )
        except (OSError, ValueError):
            cached = None
        else:
            if old.get("name") != man.get("name") or old.get("version") != man.get(
                "version"
            ):
                cached = None
    if cached is None:
        man, cached, folder = PK.unpack(PACK, STORE)
    _fit_leagues(cached)
    ids = dict(B.country_ids(B.base_dir(base)))
    for L in cached.get("leagues", []):
        name = str(L.get("country") or "").strip()
        name = COUNTRY_ALIAS.get(name, name)
        if name not in ids:
            raise PK.Error("%s: no country id for %s" % (man.get("name"), name))
        L["country"] = name
    return man, cached, folder


def apply(recipe, base, log=print):
    """merge the pack into `recipe` (changed in place); returns its pack tag"""
    if not enabled():
        return None
    man, piece, folder = _load(base)
    tag = PK.add(recipe, man, piece, folder)
    log(
        "academy pack: %d leagues, %d clubs, %d player changes, %d kit folders"
        % (
            len(piece.get("leagues") or []),
            int(man.get("clubs") or 0),
            int(man.get("player_changes") or 0),
            int(man.get("kits") or 0),
        )
    )
    return tag
