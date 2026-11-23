r"""python tools/mkworld_conmebol.py > out/world-conmebol.json

Recipe for the reconstructed CONMEBOL world: Uruguay, Bolivia, Colombia, Brazil
and Ecuador with their pyramids, plus the Argentine divisions GigaPack does not
ship. Club names come from verifiable Wikipedia pages collected by
fetch_state_clubs.py, fetch_serie_d_2026.py and fetch_argentina_2026.py.

This is a reconstruction, not a copy of the Brazilian Expansion's BIN tables:
the issue #167 attachment contains code and a recipe delta but not the nine
external BIN tables its runtime needs. A and B are deliberately not created here
because GigaPack already ships them.

With FL27 the builder accepts 4..32 clubs per league. The wide third tiers
(Colombia Primera C, Ecuador Segunda Categoria, Brazil Serie D, Bolivia Simon
Bolivar, Argentine Regional Federal Amateur) are group sets: several leagues
under one `above`, each with a subset of the clubs.

Primera C Especial is the 30-club, one-leg all-play-all with 15 descents
(`exchange=15`). The 15 clubs coming up are decided by
tools/native/colombia_primera_c_engine.h: all eight octavistas except the worst
of the eight losers. The knockout and the `xline` config are added to the built
world file separately; this recipe only produces the builder's leagues and cups.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
PC_DATA = os.path.join(DATA, "primera_c_2026.json")
BR_STATES = os.path.join(DATA, "brazil_state_clubs.json")
BR_D = os.path.join(DATA, "serie_d_2026.json")
ARG = os.path.join(DATA, "argentina_2026.json")
WORLD = "_FL27ConmebolTest"

STATE_NAMES = {
    "AC": "Acreano",
    "AL": "Alagoano",
    "AP": "Amapaense",
    "AM": "Amazonense",
    "BA": "Baiano",
    "CE": "Cearense",
    "DF": "Candango",
    "ES": "Capixaba",
    "GO": "Goiano",
    "MA": "Maranhense",
    "MT": "Mato-Grossense",
    "MS": "Sul-Mato-Grossense",
    "MG": "Mineiro",
    "PA": "Paraense",
    "PB": "Paraibano",
    "PR": "Paranaense",
    "PE": "Pernambucano",
    "PI": "Piauiense",
    "RJ": "Carioca",
    "RN": "Potiguar",
    "RO": "Rondoniense",
    "RR": "Roraimense",
    "RS": "Gaucho",
    "SC": "Catarinense",
    "SE": "Sergipano",
    "SP": "Paulista",
    "TO": "Tocantinense",
}

# Opening field sizes published in issue #167's catalog of the 27 state top flights.
STATE_SIZES = {
    "AC": 8,
    "AL": 8,
    "AP": 8,
    "AM": 8,
    "BA": 10,
    "CE": 10,
    "DF": 10,
    "ES": 10,
    "GO": 12,
    "MA": 8,
    "MT": 10,
    "MS": 10,
    "MG": 12,
    "PA": 12,
    "PB": 10,
    "PR": 12,
    "PE": 10,
    "PI": 8,
    "RJ": 12,
    "RN": 8,
    "RO": 8,
    "RR": 8,
    "RS": 12,
    "SC": 10,
    "SE": 10,
    "SP": 16,
    "TO": 8,
}

# Campeonato Roraimense de Futebol de 2026, participant list (Wikipedia).
RR_EXTRA = ["Baré", "Atlético Roraima", "Real-RR", "Rio Negro-RR"]

PREFIXES = (
    "Associação Atlética ",
    "Associação Desportiva ",
    "Associação Cultural e Desportiva ",
    "Club Atlético ",
    "Club Sportivo ",
    "Clube Atlético ",
    "Clube Esportivo ",
    "Clube de Futebol ",
    "Esporte Clube ",
    "Futebol Clube ",
    "Grêmio Esportivo ",
    "Grêmio Atlético ",
    "Sociedade Esportiva ",
    "Sport Club ",
)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def short(name):
    """Display name out of a Wikipedia article title or template label."""
    name = re.sub(r"\s*\([^)]*\)\s*$", "", name.strip())
    name = re.sub(r"\s*\(.*?\)", "", name)
    for prefix in PREFIXES:
        if name.startswith(prefix):
            name = name[len(prefix) :]
            break
    name = re.sub(r"\s+", " ", name).strip(" ,.-")
    return name[:30]


def key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def league(name, country, clubs, legs=2, **kw):
    d = {"name": name, "country": country, "clubs": clubs, "legs": legs}
    d.update(kw)
    return d


def numbered(prefix, n):
    return ["%s %02d" % (prefix, i + 1) for i in range(n)]


def recipe():
    L = []
    used = set()

    def names(raw):
        """Unique, shortened club names; the builder gives each a new team id."""
        out = []
        for value in raw:
            nm = short(value)
            k = key(nm)
            if nm and k not in used:
                used.add(k)
                out.append(nm)
        return out

    # ---- Uruguay (Liga AUF 16, Segunda 14, Divisional C 28, Divisional D 12) -------------------
    # Wikipedia 2026: AUF has Apertura/Clausura + Intermedio and 3 descents by averages; Segunda
    # has 3 promotions (champion, runner-up and a play-off of the next four) and 2 descents; C has
    # 2 ascents to Segunda and explicitly NO descents to D; D has 12 clubs and 2 ascents to C.
    # The builder only models a two-way exchange, so C<->D sends two down as well as two up.
    L.append(
        league(
            "Liga AUF Uruguaya",
            "Uruguay",
            16,
            apertura={"playoff": 8},
            cup="Copa Uruguay",
            club_names=numbered("Liga AUF", 16),
        )
    )
    L.append(
        league(
            "Segunda Division",
            "Uruguay",
            14,
            above="Liga AUF Uruguaya",
            exchange=2,
            club_names=numbered("Segunda", 14),
        )
    )
    L.append(
        league(
            "Primera Divisional C",
            "Uruguay",
            28,
            above="Segunda Division",
            exchange=2,
            club_names=numbered("Divisional C", 28),
        )
    )
    L.append(
        league(
            "Divisional D",
            "Uruguay",
            12,
            above="Primera Divisional C",
            exchange=2,
            club_names=numbered("Divisional D", 12),
        )
    )

    # ---- Bolivia (Profesional 16, Simon Bolivar 69 -> 8 groups, Asociaciones 16) ---------------
    # Wikipedia 2026: 9 departmental associations enter 8 clubs each (72, 69 effective) into the
    # Simón Bolívar preliminary phase; 24 reach the national phase in 6 groups of 4, then octavos
    # onwards; the champion goes up and the runner-up plays the penultimate Profesional club.
    # The builder's two-way exchange cannot express the 72 -> 24 funnel, so the 8x8 lower group
    # set stands in for the departmental phase and one promotion for the whole Simón Bolívar.
    L.append(
        league(
            "Division Profesional",
            "Bolivia",
            16,
            cup="Copa Bolivia",
            club_names=numbered("Profesional", 16),
        )
    )
    for i in range(8):
        L.append(
            league(
                "Copa Simon Bolivar %s" % chr(65 + i),
                "Bolivia",
                8,
                legs=2,
                above="Division Profesional",
                exchange=0 if i else 1,
                club_names=numbered("Simon Bolivar " + chr(65 + i), 8),
            )
        )
    L.append(
        league(
            "Asociaciones Departamentales",
            "Bolivia",
            16,
            above="Copa Simon Bolivar A",
            exchange=4,
            club_names=numbered("Asociacion", 16),
        )
    )

    # ---- Colombia (Primera A 20, Primera B 16, Especial 30, Primera C 221 in 27 groups) --------
    L.append(
        league(
            "Liga BetPlay",
            "Colombia",
            20,
            apertura={"playoff": 8},
            cup="Copa Colombia",
            club_names=numbered("BetPlay", 20),
        )
    )
    L.append(
        league(
            "Primera B",
            "Colombia",
            16,
            apertura={"playoff": 8},
            above="Liga BetPlay",
            exchange=2,
            club_names=numbered("Primera B", 16),
        )
    )
    L.append(
        league(
            "Primera C Especial",
            "Colombia",
            30,
            legs=1,
            above="Primera B",
            exchange=15,
            club_names=numbered("Primera C Especial", 30),
        )
    )
    # The 27 regional groups of the 2026 Primera C, exactly as published by Wikipedia:
    # 16 Centro + 8 Caribe + 3 Santanderes, 5 to 11 clubs each (221 names in the tables; the
    # infobox declares 219 participants after the early withdrawals). Sizes must not be rounded:
    # the engine takes the top two of each group plus the ten best thirds = 64 into the knockout.
    pc = load(PC_DATA)
    for g in pc["groups"]:
        i = g["group"]
        club_list = names(g["teams"])
        L.append(
            league(
                "Primera C %02d" % i,
                "Colombia",
                len(club_list),
                above="Primera C Especial",
                exchange=1 if i <= 15 else 0,
                club_names=club_list,
            )
        )

    # ---- Brazil --------------------------------------------------------------------------------
    # A and B are GigaPack's own competitions (cid 21 and its B partner): this world must not
    # create a second pair. Serie C keeps the builder's external reference to GigaPack's B.
    # The 96 Serie D clubs are the real 2026 participants from Wikipedia. The 27 state top
    # flights use club names from each federation's Wikipedia category; they are a verifiable
    # reconstruction of the field, not the issue #167 roster tables (which were not published).
    L.append(
        league(
            "Brasileirao Serie C",
            "Brazil",
            20,
            legs=1,
            above=163,
            exchange=4,
            club_names=numbered("Serie C", 20),
        )
    )
    serie_d = load(BR_D)
    for g in serie_d:
        club_list = names(t["name"] for t in g["teams"])
        L.append(
            league(
                "Brasileirao Serie D %02d" % g["group"],
                "Brazil",
                len(club_list),
                above="Brasileirao Serie C",
                exchange=1 if g["group"] <= 6 else 0,
                club_names=club_list,
            )
        )
    states = load(BR_STATES)
    d_names = set(key(t["name"]) for g in serie_d for t in g["teams"])
    for uf, label in STATE_NAMES.items():
        raw = list(states.get(uf) or [])
        if uf == "RR":
            raw += RR_EXTRA
        club_list = names(n for n in raw if key(short(n)) not in d_names)
        club_list = club_list[: STATE_SIZES[uf]]
        L.append(
            league(
                "Campeonato %s" % label,
                "Brazil",
                len(club_list),
                club_names=club_list,
            )
        )

    # ---- Argentina -----------------------------------------------------------------------------
    # GigaPack already ships the top division (cid 22), both Primera Nacional zones (218/219)
    # and Primera B Metropolitana (220). Only the divisions below those are new here. The
    # participants are the 2026 edition lists on Spanish Wikipedia; the Regional Federal
    # Amateur's 230 entrants are split into eight group sets because the builder caps a
    # single league at 32 clubs.
    arg = load(ARG)
    federal_a = names(arg["federal_a"]["teams"])
    primera_c = names(arg["primera_c"]["teams"])
    for i, chunk in enumerate((federal_a[:17], federal_a[17:])):
        L.append(
            league(
                "Torneo Federal A Zona %s" % chr(65 + i),
                "Argentina",
                len(chunk),
                above=333,
                exchange=1,
                club_names=chunk,
            )
        )
    L.append(
        league(
            "Primera C Argentina",
            "Argentina",
            len(primera_c),
            above=335,
            exchange=2,
            club_names=primera_c,
        )
    )
    regional = names(arg["regional"]["teams"])
    for i in range(8):
        chunk = regional[i * 29 : (i + 1) * 29]
        if len(chunk) < 4:
            break
        L.append(
            league(
                "Regional Federal Amateur %s" % chr(65 + i),
                "Argentina",
                len(chunk),
                legs=1,
                above="Torneo Federal A Zona A",
                exchange=2 if i == 0 else 0,
                club_names=chunk,
            )
        )

    # ---- Ecuador (Serie A 16, B 12, Segunda Categoria 48 in 8 groups, Copa Ecuador) -----------
    L.append(
        league(
            "LigaPro Serie A",
            "Ecuador",
            16,
            split={"legs": 2, "groups": [6, 4, 6], "group_legs": 2},
            cup="Copa Ecuador",
            club_names=numbered("Serie A", 16),
        )
    )
    L.append(
        league(
            "Serie B",
            "Ecuador",
            12,
            above="LigaPro Serie A",
            exchange=2,
            split={"legs": 2, "groups": [6, 6], "group_legs": 2},
            club_names=numbered("Serie B", 12),
        )
    )
    for i in range(8):
        L.append(
            league(
                "Segunda Categoria %s" % chr(65 + i),
                "Ecuador",
                6,
                above="Serie B",
                exchange=0 if i else 2,
                club_names=numbered("Segunda Cat " + chr(65 + i), 6),
            )
        )

    return {"world": WORLD, "leagues": L}


if __name__ == "__main__":
    json.dump(recipe(), sys.stdout, ensure_ascii=False, indent=1)
