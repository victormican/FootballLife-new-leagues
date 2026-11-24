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

Bolivia follows the Wikipedia league system: 16-club División Profesional,
the 37-38 club Copa Simón Bolívar (three best of each Primera A plus the nine
Torneo Interprovincial winners and the Primera relegations), nine departmental
Primera A leagues and their Primera B. The 2026 edition's 24-club national
phase in six groups of four is recorded in tools/data/bolivia_2026.json. Since
2027 the directly relegated Primera club enters from the first phase.

With FL27 the builder accepts 4..32 clubs per league. Wide tiers (Colombia
Primera C, Ecuador Segunda Categoria, Brazil Serie D, Bolivia's Simon Bolivar
and Primera A phases, Argentine Regional Federal Amateur) are group sets:
several leagues under one `above`, each with a subset of the clubs.

Primera C Especial is the 30-club, one-leg all-play-all with 15 descents
(`exchange=15`). The 15 clubs coming up are decided by
tools/native/colombia_primera_c_engine.h: all eight octavistas except the worst
of the eight losers. The knockout and the `xline` config are added to the built
world file separately; this recipe only produces the builder's leagues and cups.
"""

import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
PC_DATA = os.path.join(DATA, "primera_c_2026.json")
BR_STATES = os.path.join(DATA, "brazil_state_clubs.json")
BR_D = os.path.join(DATA, "serie_d_2026.json")
BR_C = os.path.join(DATA, "serie_c_2026.json")
ARG = os.path.join(DATA, "argentina_2027.json")
BOL = os.path.join(DATA, "bolivia_2026.json")
CHL = os.path.join(DATA, "chile_2026.json")
PRY = os.path.join(DATA, "paraguay_2026.json")
VEN = os.path.join(DATA, "venezuela_2026.json")
PER = os.path.join(DATA, "peru_2026.json")
MEX = os.path.join(DATA, "mexico_2026.json")
USA = os.path.join(DATA, "usa_2026.json")
EUR = os.path.join(DATA, "europe_2026.json")
EUR_GAME = os.path.join(DATA, "europe_game_names.json")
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

    def na_names(raw, tag):
        """North American club names; a short tag disambiguates names shared by two leagues."""
        out = []
        for value in raw:
            nm = short(value)
            if not nm:
                continue
            k = key(nm)
            if k in used:
                nm = ("%s %s" % (nm[:25], tag))[:30]
                k = key(nm)
                if k in used:
                    continue
            used.add(k)
            out.append(nm)
        return out

    eur = load(EUR)
    eur_game = load(EUR_GAME)

    def eur_names(cid, source):
        """NewLife Europe clubs that are neither shipped nor already in this recipe."""
        out = []
        owned = set(eur_game.get(str(cid)) or ())
        for value in eur.get(str(cid), {}).get(source) or ():
            nm = short(value)
            k = key(nm)
            if not nm or k in owned or k in used:
                continue
            used.add(k)
            out.append(nm)
        return out

    def add_eur(cid, country, source, name, above, **kw):
        clubs = eur_names(cid, source)
        if len(clubs) < 4:
            return
        L.append(
            league(
                name,
                country,
                len(clubs),
                above=above,
                club_names=clubs,
                **kw,
            )
        )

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

    # ---- Bolivia (Profesional 16, Copa Simon Bolivar 38, Primera A x9, Primera B x9) ------------
    # Wikipedia's four-level system. The Copa's 38 clubs exceed the engine's 32-club cap, so they
    # are split into two 19-club groups sharing one exchange with the Primera. The nine Primera A
    # leagues use the sizes published for each department; the names verified in the 2026 Copa
    # participant list are kept and the remainder are numbered placeholders. The Torneo Nacional
    # Interprovincial supplies the nine departmental winners that enter the Copa's first phase.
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
    cn = bol["copa_nacional"]
    kop = names(["Clasificado Copa %02d" % (n + 1) for n in range(cn["clubs"])])
    for i, chunk in enumerate(chunked(kop, cn["per_group"])):
        L.append(
            league(
                "Copa Simon Bolivar %s" % chr(65 + i),
                "Bolivia",
                len(chunk),
                legs=2,
                above="Division Profesional",
                exchange=2 if i == 0 else 0,
                club_names=chunk,
            )
        )
    inter = names(bol["interprovincial"]["teams"])
    L.append(
        league(
            "Torneo Nacional Interprovincial",
            "Bolivia",
            len(inter),
            legs=2,
            above="Copa Simon Bolivar A",
            exchange=0,
            club_names=inter,
        )
    )
    for i, assoc in enumerate(bol["associations"]):
        dept = assoc["name"]
        a = names(assoc["primera_a"])
        a += names(
            [
                "Primera A %s %02d" % (dept, n + 1)
                for n in range(max(0, assoc["primera_a_size"] - len(a)))
            ]
        )
        a_name = "Primera A %s" % dept
        L.append(
            league(
                a_name,
                "Bolivia",
                len(a),
                legs=2,
                above="Copa Simon Bolivar A",
                exchange=3 if i == 0 else 0,
                club_names=a,
            )
        )
        b = names(assoc["provincial"][1:])
        b += names(
            [
                "Primera B %s %02d" % (dept, n + 1)
                for n in range(max(0, assoc["primera_b_size"] - len(b)))
            ]
        )
        L.append(
            league(
                "Primera B %s" % dept,
                "Bolivia",
                len(b),
                legs=2,
                above=a_name,
                exchange=2,
                club_names=b,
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
    # create a second pair. Serie C keeps the builder's external reference to GigaPack's B and
    # now uses the twenty real 2026 participants instead of numbered placeholders.
    # The 96 Serie D clubs are the real 2026 participants from Wikipedia. The 27 state top
    # flights use club names from each federation's Wikipedia category; they are a verifiable
    # reconstruction of the field, not the issue #167 roster tables (which were not published).
    serie_c = names(load(BR_C)["clubs"])
    L.append(
        league(
            "Brasileirao Serie C",
            "Brazil",
            len(serie_c),
            legs=1,
            above=163,
            exchange=4,
            club_names=serie_c,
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

    # ---- Chile ----------------------------------------------------------------------------------
    # GigaPack already ships the top flight (CHILE_D1_LEAGUE, cid 23 / rid 67 / region 18) and its
    # cup (cid 56); the recipe hangs the rest of the pyramid off rid 67 and never recreates it.
    # Clubs: NewLife 1.6b4 South-America (country 147); Tercera B's two 14-club zones: 2026 ANFA
    # tables published by Wikipedia. Tercera B is a genuine two-group set under Tercera A.
    chl = load(CHL)["leagues"]
    chl_b = names(chl["primera_b"])
    L.append(
        league(
            "Primera B Chile",
            "Chile",
            len(chl_b),
            above=67,
            exchange=2,
            club_names=chl_b,
        )
    )
    chl_2 = names(chl["segunda"])
    L.append(
        league(
            "Segunda Division Chile",
            "Chile",
            len(chl_2),
            above="Primera B Chile",
            exchange=2,
            club_names=chl_2,
        )
    )
    chl_3a = names(chl["tercera_a"])
    L.append(
        league(
            "Tercera A Chile",
            "Chile",
            len(chl_3a),
            above="Segunda Division Chile",
            exchange=2,
            club_names=chl_3a,
        )
    )
    chl_3bn = names(chl["tercera_b_norte"])
    L.append(
        league(
            "Tercera B Chile Norte",
            "Chile",
            len(chl_3bn),
            above="Tercera A Chile",
            exchange=2,
            club_names=chl_3bn,
        )
    )
    chl_3bs = names(chl["tercera_b_sur"])
    L.append(
        league(
            "Tercera B Chile Sur",
            "Chile",
            len(chl_3bs),
            above="Tercera A Chile",
            exchange=0,
            club_names=chl_3bs,
        )
    )

    # ---- Paraguay --------------------------------------------------------------------------------
    # No Paraguayan competition is in the game's base tables. NewLife 1.6b4 (country 150) supplies
    # the first six divisions; the 14-club Primera B Nacional follows Wikipedia's 2026 participant
    # list, where NewLife only carries five placeholders. The two B divisions share the two
    # promotions to Intermedia as one group set.
    pry = load(PRY)["leagues"]
    pry_1 = names(pry["primera"])
    L.append(
        league(
            "Primera Division Paraguay",
            "Paraguay",
            len(pry_1),
            cup="Copa Paraguay",
            club_names=pry_1,
        )
    )
    pry_2 = names(pry["intermedia"])
    L.append(
        league(
            "Division Intermedia",
            "Paraguay",
            len(pry_2),
            above="Primera Division Paraguay",
            exchange=2,
            club_names=pry_2,
        )
    )
    pry_bm = names(pry["primera_b_metropolitana"])
    L.append(
        league(
            "Primera B Metropolitana Paraguay",
            "Paraguay",
            len(pry_bm),
            above="Division Intermedia",
            exchange=1,
            club_names=pry_bm,
        )
    )
    pry_bn = names(pry["primera_b_nacional"])
    L.append(
        league(
            "Primera B Nacional Paraguay",
            "Paraguay",
            len(pry_bn),
            above="Division Intermedia",
            exchange=1,
            club_names=pry_bn,
        )
    )
    pry_c = names(pry["primera_c"])
    L.append(
        league(
            "Primera C Paraguay",
            "Paraguay",
            len(pry_c),
            above="Primera B Metropolitana",
            exchange=2,
            club_names=pry_c,
        )
    )
    pry_u = names(pry["interior_ufi"])
    L.append(
        league(
            "Interior UFI",
            "Paraguay",
            len(pry_u),
            above="Primera B Nacional Paraguay",
            exchange=2,
            club_names=pry_u,
        )
    )

    # ---- Venezuela -------------------------------------------------------------------------------
    # No Venezuelan competition is shipped either. FUTVE and FUTVE 2 come from NewLife 1.6b4
    # (country 153), the third tier from the 19 verified participants of Wikipedia's 2026 table.
    ven = load(VEN)["leagues"]
    ven_1 = names(ven["premier"])
    L.append(
        league(
            "Liga FUTVE",
            "Venezuela",
            len(ven_1),
            cup="Copa Venezuela",
            club_names=ven_1,
        )
    )
    ven_2 = names(ven["segunda"])
    L.append(
        league(
            "Liga FUTVE 2",
            "Venezuela",
            len(ven_2),
            above="Liga FUTVE",
            exchange=2,
            club_names=ven_2,
        )
    )
    ven_3 = names(ven["tercera"])
    L.append(
        league(
            "Liga FUTVE 3",
            "Venezuela",
            len(ven_3),
            above="Liga FUTVE 2",
            exchange=2,
            club_names=ven_3,
        )
    )

    # ---- Peru (Liga 1 18, Liga 2 18, Liga 3 36, Copa Perú 64) -----------------------------------
    # Wikipedia's 2026 pyramid. NewLife 1.6b4 supplies 96 real Peruvian names; the remaining
    # places use numbered placeholders. Liga 3 and the Copa Perú national stage exceed the
    # engine's 32-club cap, so each runs as two sibling groups sharing one promotion link.
    per = load(PER)["leagues"]
    per_1 = names(per["liga1"])
    L.append(
        league(
            "Liga 1 Peru",
            "Peru",
            len(per_1),
            cup="Copa Peru",
            club_names=per_1,
        )
    )
    per_2 = names(per["liga2"])
    per_2 += names(["Liga 2 Peru %02d" % (n + 1) for n in range(18 - len(per_2))])
    L.append(
        league(
            "Liga 2 Peru",
            "Peru",
            len(per_2),
            above="Liga 1 Peru",
            exchange=2,
            club_names=per_2,
        )
    )
    per_3 = names(per["liga3"])
    per_3 += names(["Liga 3 Peru %02d" % (n + 1) for n in range(36 - len(per_3))])
    for i, chunk in enumerate(chunked(per_3, 18)):
        L.append(
            league(
                "Liga 3 Peru %s" % chr(65 + i),
                "Peru",
                len(chunk),
                above="Liga 2 Peru",
                exchange=2 if i == 0 else 0,
                club_names=chunk,
            )
        )
    copa = names(per["copa_peru"])
    copa += names(["Copa Peru %02d" % (n + 1) for n in range(64 - len(copa))])
    for i, chunk in enumerate(chunked(copa, 32)):
        L.append(
            league(
                "Copa Peru %s" % chr(65 + i),
                "Peru",
                len(chunk),
                legs=1,
                above="Liga 3 Peru A",
                exchange=4 if i == 0 else 0,
                club_names=chunk,
            )
        )

    # ---- Mexico (Liga MX, Expansion, Premier A/B) ------------------------------------------------
    # The game ships no Mexican division (its top-division table has no country 124), so the whole
    # pyramid is new. Liga MX keeps the Apertura/Clausura format with an eight-team Liguilla; the
    # other links are simulated promotions because the real Expansion -> Liga MX promotion is
    # suspended. Liga TDP's 247 clubs would exceed the club and player caps, so the fourth level
    # stops at the 48 real clubs of Liga Premier's Serie A and Serie B.
    mex = load(MEX)["leagues"]
    mx1 = na_names(mex["liga_mx"], "MX1")
    L.append(
        league(
            "Liga MX",
            "Mexico",
            len(mx1),
            apertura={"playoff": 8},
            club_names=mx1,
        )
    )
    mx2 = na_names(mex["expansion"], "MX2")
    L.append(
        league(
            "Liga de Expansion MX",
            "Mexico",
            len(mx2),
            above="Liga MX",
            exchange=2,
            club_names=mx2,
        )
    )
    for label, source in (("Serie A", "premier_a"), ("Serie B", "premier_b")):
        clubs = na_names(mex[source], "PMX")
        L.append(
            league(
                "Liga Premier %s" % label,
                "Mexico",
                len(clubs),
                above="Liga de Expansion MX"
                if label == "Serie A"
                else "Liga Premier Serie A",
                exchange=2,
                club_names=clubs,
            )
        )

    # ---- USA (MLS already shipped: USL Championship below it, then four more levels) ------------
    # MLS is competition 166/167 in the base game: it is referenced as `above`, never recreated.
    # The 2026 USL Championship, MLS Next Pro and USL League One fields come from Wikipedia; the
    # lower amateur tiers come from NewLife's USA clubs. NewLife lists only one or two clubs in a
    # few NPSL/USSL divisions, so those are padded with numbered places to keep every league
    # playable (the builder's minimum is four clubs outside a regional pyramid).
    usa = load(USA)["leagues"]
    usl = na_names(usa["usl_championship"], "USLC")
    L.append(
        league(
            "USL Championship",
            "Usa",
            len(usl),
            above=166,
            exchange=2,
            club_names=usl,
        )
    )
    mnp = na_names(usa["mls_next_pro"], "MNP")
    L.append(
        league(
            "MLS Next Pro",
            "Usa",
            len(mnp),
            legs=1,
            above="USL Championship",
            exchange=2,
            club_names=mnp,
        )
    )
    usl1 = na_names(usa["usl_league_one"], "USL1")
    L.append(
        league(
            "USL League One",
            "Usa",
            len(usl1),
            above="MLS Next Pro",
            exchange=2,
            club_names=usl1,
        )
    )
    upsl_a = na_names(usa["upsl_a"], "UPSA")
    L.append(
        league(
            "United Premier Soccer League A",
            "Usa",
            len(upsl_a),
            above="USL League One",
            exchange=2,
            club_names=upsl_a,
        )
    )
    upsl_b = na_names(usa["upsl_b"], "UPSB")
    L.append(
        league(
            "United Premier Soccer League B",
            "Usa",
            len(upsl_b),
            above="USL League One",
            exchange=2,
            club_names=upsl_b,
        )
    )
    for region in ("East", "South", "West"):
        clubs = na_names(usa["npsl"][region], "NPSL")
        L.append(
            league(
                "NPSL %s" % region,
                "Usa",
                len(clubs),
                above="United Premier Soccer League B",
                exchange=1 if region == "East" else 0,
                club_names=clubs,
            )
        )
    usslc = na_names(usa["ussl_championship"], "USSL")
    L.append(
        league(
            "USSL Championship",
            "Usa",
            len(usslc),
            above="United Premier Soccer League B",
            exchange=1,
            club_names=usslc,
        )
    )
    for i, (division, source) in enumerate(sorted(usa["ussl_d2"].items())):
        clubs = na_names(source, "UD2")
        L.append(
            league(
                "USSL D2 %s Division" % division,
                "Usa",
                len(clubs),
                above="USSL Championship",
                exchange=1 if i == 0 else 0,
                club_names=clubs,
            )
        )

    # ---- Europe: complete the pyramids below the divisions the game already ships ------------
    # Only NewLife clubs absent from Team.bin are used, so no shipped club is duplicated. Every
    # group with fewer than four available clubs is skipped (the builder's minimum outside a
    # regional chain). The shipped top divisions are referenced by competition id, never remade.
    seen_eur = set()

    def add_eu(cid, country, source, name, above, **kw):
        if name in seen_eur:
            return
        before = len(L)
        add_eur(cid, country, source, name, above, **kw)
        if len(L) > before:
            seen_eur.add(name)

    # England: Premier League (cid 9) and Championship (rid 79) are shipped.
    for src, nm, above in (
        ("Sky Bet League One", "EFL League One", 79),
        ("Sky Bet League Two", "EFL League Two", "EFL League One"),
        ("Enterprise National League", "National League", "EFL League Two"),
        (
            "Enterprise National League North",
            "National League North",
            "National League",
        ),
        (
            "Enterprise National League South",
            "National League South",
            "National League",
        ),
        (
            "English Isthmian League Premier Division",
            "Isthmian League Premier",
            "National League South",
        ),
        (
            "English Southern League Premier Central",
            "Southern League Premier Central",
            "National League North",
        ),
        (
            "English Southern League Premier South",
            "Southern League Premier South",
            "National League South",
        ),
        (
            "English Northern Premier League Premier Division",
            "Northern Premier League Premier",
            "National League North",
        ),
    ):
        add_eu(204, "England", src, nm, above)

    # France: Ligue 1 (cid 12) and Ligue 2 (rid 81) are shipped.
    add_eu(208, "France", "French National", "Championnat National", 81)
    for letter in "ABC":
        add_eu(
            208,
            "France",
            "French National 2 - %s" % letter,
            "National 2 %s" % letter,
            "Championnat National",
        )
    n2 = [x for x in "ABC" if "National 2 %s" % x in seen_eur]
    n3 = []
    for letter in "ABCDEFGH":
        name = "National 3 %s" % letter
        add_eu(
            208,
            "France",
            "French National 3 - Group %s" % letter,
            name,
            "National 2 %s" % n2[len(n3) % len(n2)] if n2 else "Championnat National",
            exchange=1,
        )
        if name in seen_eur:
            n3.append(letter)
    for i, src in enumerate(sorted(eur["208"])):
        if not src.startswith("French Regional 1 - "):
            continue
        label = src.replace("French Regional 1 - ", "")
        label = re.sub(r"\s*-?\s*Group\s*([A-Z])$", r" \1", label, flags=re.I)
        add_eu(
            208,
            "France",
            src,
            "Regional 1 %s" % label,
            "National 3 %s" % n3[i % len(n3)] if n3 else "Championnat National",
            exchange=1,
        )

    # Germany: only the Bundesliga (rid 50) is shipped.
    add_eu(210, "Germany", "Bundesliga 2", "2. Bundesliga", 50)
    add_eu(210, "Germany", "3. Liga", "3. Liga", "2. Bundesliga")
    for src in sorted(eur["210"]):
        if src.startswith("German Regional Division "):
            region = src[len("German Regional Division ") :]
            add_eu(210, "Germany", src, "Regionalliga %s" % region, "3. Liga")
    de_above = {
        "Baden-Württemberg": "Regionalliga Southwest",
        "Bavaria North": "Regionalliga Bavaria",
        "Bavaria South": "Regionalliga Bavaria",
        "Hamburg": "Regionalliga North",
        "Hessia": "Regionalliga West",
        "Lower Rhine": "Regionalliga West",
        "Lower Saxony": "Regionalliga North",
        "Middle Rhine": "Regionalliga West",
        "North East - North": "Regionalliga Northeast",
        "North East - South": "Regionalliga Northeast",
        "Rhineland-Palatinate/Saar": "Regionalliga Southwest",
        "Schleswig-Holstein": "Regionalliga North",
        "Westphalia": "Regionalliga West",
    }
    de_counts = collections.Counter()
    for src in sorted(eur["210"]):
        if not src.startswith("German Div. "):
            continue
        region = src[len("German Div. ") :]
        name = "Oberliga %s" % region
        add_eu(210, "Germany", src, name, de_above.get(region, "3. Liga"), exchange=1)
        if name in seen_eur:
            de_counts[de_above.get(region, "3. Liga")] += 1
    for x in L:
        if x["name"] in de_counts:
            x["relegate"] = de_counts[x["name"]]

    # Italy: Serie A (10) and Serie B (69) are shipped.
    it_above = {
        "A": "A",
        "B": "B",
        "C": "B",
        "D": "C",
        "E": "C",
        "F": "C",
        "G": "C",
        "H": "C",
        "I": "C",
    }
    for letter in "ABC":
        add_eu(
            215,
            "Italy",
            "Italian Serie C/%s" % letter,
            "Serie C %s" % letter,
            82,
        )
    for letter in "ABCDEFGHI":
        add_eu(
            215,
            "Italy",
            "Italian Serie D Grp. %s" % letter,
            "Serie D %s" % letter,
            "Serie C %s" % it_above[letter],
        )
    it_prima = {
        "Campania": "Serie D H",
        "Molise": "Serie D B",
        "Sicilia": "Serie D I",
    }
    for src in sorted(eur["215"]):
        if not src.startswith("Italian Prima Categoria "):
            continue
        label = src[len("Italian Prima Categoria ") :]
        label = re.sub(r"\s*Grp\.\s*", " ", label, flags=re.I)
        region = label.split()[0]
        add_eu(
            215,
            "Italy",
            src,
            "Prima Categoria %s" % label,
            it_prima.get(region, "Serie D A"),
            exchange=1,
        )

    # Portugal: only the Primeira Liga (rid 22) is shipped.
    add_eu(228, "Portugal", "Portuguese Second League", "Liga Portugal 2", 22)
    for letter in "ABCD":
        add_eu(
            228,
            "Portugal",
            "Portugal Championship - Group %s" % letter,
            "Campeonato de Portugal %s" % letter,
            "Liga Portugal 2",
        )
    for region in ("North", "South"):
        add_eu(
            228,
            "Portugal",
            "Portuguese Third Division - %s" % region,
            "Liga 3 %s" % region,
            "Campeonato de Portugal A",
        )

    # Spain: LaLiga (cid 11) and LaLiga 2 (rid 80) are shipped.
    for letter in "AB":
        add_eu(
            236,
            "Spain",
            "Spanish Federation First Division %s" % letter,
            "Primera Federacion %s" % letter,
            80,
        )
    for n in range(1, 6):
        add_eu(
            236,
            "Spain",
            "Spanish Federation Second Group %d" % n,
            "Segunda Federacion %d" % n,
            "Primera Federacion A",
        )
    es_counts = collections.Counter()
    for n in range(1, 19):
        name = "Tercera Federacion %d" % n
        parent = "Segunda Federacion %d" % min(5, (n - 1) // 4 + 1)
        add_eu(
            236,
            "Spain",
            "Spanish Federation Third Group %d" % n,
            name,
            parent,
            exchange=1,
        )
        if name in seen_eur:
            es_counts[parent] += 1
    for x in L:
        if x["name"] in es_counts:
            x["relegate"] = es_counts[x["name"]]
    tercera = [n for n in range(1, 19) if "Tercera Federacion %d" % n in seen_eur]
    for i, src in enumerate(sorted(eur["236"])):
        if not src.startswith("Spanish ") or len(eur["236"][src]) < 8:
            continue
        if any(
            x in src
            for x in (
                "Federation",
                "Regional Division",
                "U19",
                "First Division",
                "Second Division",
            )
        ):
            continue
        label = src[len("Spanish ") :]
        label = re.sub(r"\s*Gr\.\s*", " ", label, flags=re.I)
        parent = (
            "Tercera Federacion %d" % tercera[i % len(tercera)]
            if tercera
            else "Segunda Federacion 1"
        )
        add_eu(
            236,
            "Spain",
            src,
            "Preferente %s" % label,
            parent,
            exchange=1,
        )

    # A set of groups sends up the sum of its `exchange`; when the groups share out between
    # several leagues above them the builder needs to know how many each of those sends down.
    def balance(prefix):
        counts = collections.Counter(
            x["above"] for x in L if x["name"].startswith(prefix)
        )
        for x in L:
            if x["name"] in counts:
                x["relegate"] = counts[x["name"]]

    for p in (
        "National 3 ",
        "Regional 1 ",
        "Oberliga ",
        "Prima Categoria ",
        "Tercera Federacion ",
        "Preferente ",
    ):
        balance(p)

    return {"world": WORLD, "leagues": L}


if __name__ == "__main__":
    json.dump(recipe(), sys.stdout, ensure_ascii=False, indent=1)
