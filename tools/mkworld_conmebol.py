r"""python tools/mkworld_conmebol.py > out/world-conmebol.json

Generate the test world's recipe: Uruguay, Bolivia, Colombia, Brazil and Ecuador with their
full pyramids and cups, using placeholder club names. The structure follows the research in
docs/developers/fork/south-america-world.md (Wikipedia 2026 editions, oldids recorded there).

With FL27 the builder accepts 4..32 clubs per league. The wide third tiers (Colombia Primera C,
Ecuador Segunda Categoria, Brazil Serie D, Bolivia Simon Bolivar) are group sets: several leagues
under one `above`, each with a subset of the clubs.

Primera C Especial is the 30-club, one-leg all-play-all with 15 descents (`exchange=15`). The 15
clubs coming up are decided by `tools/native/colombia_primera_c_engine.h`: all eight octavistas
except the worst of the eight losers. The knockout and the `xline` config are added to the built
world file separately; this recipe only produces the builder's leagues and cups.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PC_DATA = os.path.join(HERE, "data", "primera_c_2026.json")
WORLD = "_FL27ConmebolTest"


def league(name, country, clubs, legs=2, **kw):
    d = {"name": name, "country": country, "clubs": clubs, "legs": legs}
    d.update(kw)
    return d


def numbered(prefix, n):
    return ["%s %02d" % (prefix, i + 1) for i in range(n)]


def recipe():
    L = []

    # ---- Uruguay (Liga AUF 16, Segunda 14, Divisional C 28, Divisional D 20) -------------------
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
            20,
            above="Primera Divisional C",
            exchange=2,
            club_names=numbered("Divisional D", 20),
        )
    )

    # ---- Bolivia (Profesional 16, Simon Bolivar 69 -> 8 groups, Asociaciones 16) ---------------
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
    # infobox declares 219 participants after the early withdrawals). The engine uses the real
    # club count of each group to decide how many qualify (2..5), so sizes must not be rounded.
    with open(PC_DATA, encoding="utf-8") as f:
        pc = json.load(f)
    for g in pc["groups"]:
        i = g["group"]
        names = g["teams"]
        L.append(
            league(
                "Primera C %02d" % i,
                "Colombia",
                len(names),
                above="Primera C Especial",
                exchange=1 if i <= 15 else 0,
                club_names=names,
            )
        )

    # ---- Brazil (Serie A 20, B 20, C 24, D 96 in 16 groups) -----------------------------------
    L.append(
        league(
            "Brasileirao Serie A",
            "Brazil",
            20,
            season="calendar",
            cup="Copa do Brasil",
            club_names=numbered("Serie A", 20),
        )
    )
    L.append(
        league(
            "Brasileirao Serie B",
            "Brazil",
            20,
            above="Brasileirao Serie A",
            exchange=4,
            club_names=numbered("Serie B", 20),
        )
    )
    L.append(
        league(
            "Brasileirao Serie C",
            "Brazil",
            24,
            legs=1,
            above="Brasileirao Serie B",
            exchange=4,
            club_names=numbered("Serie C", 24),
        )
    )
    for i in range(16):
        L.append(
            league(
                "Brasileirao Serie D %02d" % (i + 1),
                "Brazil",
                6,
                above="Brasileirao Serie C",
                exchange=0 if i else 4,
                club_names=numbered("Serie D %02d" % (i + 1), 6),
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
