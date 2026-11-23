r"""python tools/mkworld_conmebol.py > out/world-conmebol.json

Recipe for the reconstructed CONMEBOL world: Uruguay, Bolivia, Colombia, Brazil
and Ecuador with their pyramids, plus the Argentine divisions GigaPack does not
ship. Club names come from verifiable sources collected by fetch_state_clubs.py,
fetch_serie_d_2026.py, fetch_argentina_2027.py and fetch_bolivia_2026.py.

This is a reconstruction, not a copy of the Brazilian Expansion's BIN tables:
the issue #167 attachment contains code and a recipe delta but not the nine
external BIN tables its runtime needs. A and B are deliberately not created here
because GigaPack already ships them. The same applies to Colombia's Liga BetPlay
(shipped cid 122) and to Argentina's top three divisions (shipped cids 22,
218/219 and 220): they are referenced as `above`, never recreated.

Argentina follows the two branches published for 2027 by Ligas Argentinas:
Metropolitana (Primera B, Primera C, Promocional Amateur) and Federal
(Federal A, the new Torneo Argentino del Interior, Regional Federal Amateur).
The sixth federal tier's 1,109 Ligas Regionales clubs stay in the verifiable
catalog (tools/data/argentina_2027.json): the FL27 caps set allows at most 22
player records per new club, which is not enough squads for another 1,109 teams.
The catalog is not presented as a playable implementation.

Bolivia follows the 2026 FBF/Wikipedia pyramid: 16-club División Profesional,
a 24-club national Copa Simón Bolívar phase in six groups of four, and a
departmental phase of 69 effective qualifiers from the nine associations.
Since 2027 the directly relegated Primera club enters from the first phase.

With FL27 the builder accepts 4..32 clubs per league. Wide tiers (Colombia
Primera C, Ecuador Segunda Categoria, Brazil Serie D, Bolivia's two Simon
Bolivar phases, Argentine Regional Federal Amateur) are group sets: several
leagues under one `above`, each with a subset of the clubs.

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
ARG = os.path.join(DATA, "argentina_2027.json")
BOL = os.path.join(DATA, "bolivia_2026.json")
WORLD = "_FL27ConmebolTest"

# The 2027 source reuses a few short names for different clubs in different
# provinces; the site's own slug carries the location that tells them apart.
ARG_ALIASES = {
    "argentino-marcos-juarez": "Argentino Marcos Juarez",
    "comunicaciones-concordia": "Comunicaciones Concordia",
    "deportivo-lujan-resistencia": "Deportivo Lujan Resistencia",
    "deportivo-roca-rawson": "Deportivo Roca Rawson",
    "estrella-del-sur-san-vicente": "Estrella del Sur San Vicente",
    "union-villa-krause": "Union Villa Krause",
}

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


def chunked(items, size=32):
    return [items[i : i + size] for i in range(0, len(items), size)]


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

    def arg_clubs(rows):
        """Argentina 2027 clubs, disambiguated by the source's slug on collisions."""
        out = []
        for row in rows:
            nm = ARG_ALIASES.get(row["slug"], short(row["name"]))
            k = key(nm)
            if not nm:
                continue
            if k in used:
                alt = "%s %s" % (nm[:22], row["slug"].rsplit("-", 1)[-1][:8].title())
                if key(alt) not in used:
                    nm, k = alt, key(alt)
            if k in used:
                continue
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

    # ---- Bolivia (Profesional 16, Simon Bolivar national 24, departmental 69) -------------------
    # FBF + Wikipedia 2026: nine associations qualify eight clubs each (72 declared, 69 effective
    # after three withdrawals). Those 69 play the departmental phase; 24 advance to the national
    # phase in six groups of four, then octavos onwards. The champion goes up. FBF circular 21/2026
    # adds that from 2027 the directly relegated Primera club enters from the first phase: the
    # builder's one-for-one exchange between Profesional and the national phase models that path.
    bol = load(BOL)
    profesional = names(bol["profesional"]["teams"])
    L.append(
        league(
            "Division Profesional",
            "Bolivia",
            16,
            cup="Copa Bolivia",
            club_names=profesional,
        )
    )
    # The 24 qualifiers really play six groups of four, then octavos. The builder needs a
    # two-way exchange at every link (a parent cannot send all its clubs down), so the six
    # groups plus the knockout are collapsed into three 8-club national leagues: four real
    # group qualifiers plus four promoted departments each, sending two up to the 16-club
    # Primera. Six promotions a year is higher than reality; it is the closest topology the
    # builder can express, and the exact 69-club departmental phase is kept below.
    for i in range(3):
        L.append(
            league(
                "Copa Simon Bolivar Nacional %s" % chr(65 + i),
                "Bolivia",
                8,
                legs=2,
                above="Division Profesional",
                exchange=2 if i == 0 else 0,
                club_names=["Clasificado %s%d" % (chr(65 + i), n + 1) for n in range(4)]
                + ["Promovido %s%d" % (chr(65 + i), n + 1) for n in range(4)],
            )
        )
    # Each association keeps its own group with its real 2026 size (7 or 8). Two climb to
    # the national phase: 9 x 2 = 18, shared evenly as six promoted clubs per national group.
    for i, assoc in enumerate(bol["simon_bolivar"]["associations"]):
        parent = "Copa Simon Bolivar Nacional %s" % chr(65 + i // 3)
        L.append(
            league(
                "Copa Simon Bolivar %s" % assoc["name"].split("(")[0].strip(),
                "Bolivia",
                len(assoc["teams"]),
                legs=2,
                above=parent,
                exchange=2,
                club_names=names(assoc["teams"]),
            )
        )

    # ---- Colombia (shipped Primera A, Primera B 16, Especial 30, Primera C 221 in 27 groups) -----
    # GigaPack already ships Liga BetPlay DIMAYOR (cid 122, regulation 119) with its 20 clubs and
    # its own cup; creating a second top division is a duplicate, so Primera B hangs directly off
    # the shipped regulation. Primera B, Especial and the 27 Primera C groups are not shipped.
    L.append(
        league(
            "Primera B",
            "Colombia",
            16,
            above=168,  # shipped Liga BetPlay DIMAYOR I (type 4; the full table is type 5)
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

    # ---- Argentina 2027, both branches ----------------------------------------------------------
    # Ligas Argentinas' 2027 dataset publishes the pyramid in two branches. GigaPack already ships
    # the shared top division (cid 22), both Primera Nacional zones (218/219) and the
    # Metropolitana's Primera B (220); those are referenced by regulation, never duplicated. The
    # season has not been played, so the source repeats the 2026 roster until the AFA confirms it.
    #
    # Metropolitana: Primera B -> Primera C -> Promocional Amateur.
    # Federal: Primera Nacional -> Federal A -> Torneo Argentino del Interior (new 4th tier) ->
    # Regional Federal Amateur. The 1,109 clubs of the sixth tier (Ligas Regionales) are kept in
    # tools/data/argentina_2027.json as a catalog: 22 player records per new club is the cap's
    # floor and there is no room for 1,109 more squads in the FL27 caps set.
    arg = load(ARG)
    arg_div = {d["name"]: d["teams"] for d in arg["divisions"]}

    primera_c = arg_clubs(arg_div["Primera C"])
    L.append(
        league(
            "Primera C Argentina",
            "Argentina",
            len(primera_c),
            legs=1,  # 29 clubs x 2 legs = 58 rounds, over the engine's 54-round limit
            above=335,
            exchange=2,
            club_names=primera_c,
        )
    )
    promocional = arg_clubs(arg_div["Torneo Promocional Amateur"])
    L.append(
        league(
            "Promocional Amateur",
            "Argentina",
            len(promocional),
            above="Primera C Argentina",
            exchange=2,
            club_names=promocional,
        )
    )

    federal_a = arg_clubs(arg_div["Torneo Federal A"])
    for i, chunk in enumerate(chunked(federal_a, 17)):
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
    interior = arg_clubs(arg_div["Torneo Argentino del Interior"])
    L.append(
        league(
            "Torneo Argentino del Interior",
            "Argentina",
            len(interior),
            above="Torneo Federal A Zona A",
            exchange=4,  # the four 2027 members are Federal A's relegated clubs
            club_names=interior,
        )
    )
    regional = arg_clubs(arg_div["Regional Federal Amateur"])
    for i, chunk in enumerate(chunked(regional, 28)):
        L.append(
            league(
                "Regional Federal Amateur %s" % chr(65 + i),
                "Argentina",
                len(chunk),
                legs=1,
                above="Torneo Argentino del Interior",
                exchange=1 if i == 0 else 0,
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
