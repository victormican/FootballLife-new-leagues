"""Youth intercontinental cups: UEFA Youth League, Copa Libertadores Sub-20, Intercontinental Sub-20.

Entrants are the champions (position 1) of the European U19 club leagues (UEFA) and of the
CONMEBOL U20/U19 club leagues, discovered from the plan itself. Single-leg knockout tcups
(adaptacao: no group stage; a preliminary round trims the field to the next power of two).
The Intercontinental is one match between both champions. Runs as a country_rules module
("youthcups", last) or standalone on a built world via out/apply_youthcups.py.
"""

import datetime
import os
import re

import leaguebuilder as B
import andeskit as K
from andeskit import T, Wn
import pesdb

CODE = "FL_YTH_"
CONMEBOL = {2: "UEFA", 3: "AFC", 4: "CONMEBOL", 5: "CAF", 6: "CONCACAF", 7: "OFC"}


def _dminus(final_mmdd, days):
    m, d = final_mmdd.split("-")
    dt = datetime.date(2026, int(m), int(d)) - datetime.timedelta(days=days)
    return "%02d-%02d" % (dt.month, dt.day)


def bracket(entrants, prelim_name, final_date, step_days):
    """(rounds, names, ties, final_tie_index) for a single-leg knockout. entries: T(...) sources in seed order."""
    n = len(entrants)
    size = 1
    while size * 2 <= n:
        size *= 2
    prelim = n - size
    byes = n - 2 * prelim
    ties, rounds, names = [], [], []
    if prelim:
        rounds.append(
            (1, 0, _dminus(final_date, step_days * (int(size).bit_length())), None)
        )
        names.append(prelim_name)
        pool = entrants[byes:]
        for i in range(prelim):
            ties.append((0, pool[i], pool[-1 - i]))
    slots = list(entrants[:byes]) + [Wn(i) for i in range(prelim)]
    round_names = {
        2: ["Final"],
        4: ["Semifinales", "Final"],
        8: ["Cuartos de final", "Semifinales", "Final"],
        16: ["Octavos de final", "Cuartos de final", "Semifinales", "Final"],
        32: [
            "Dieciseisavos",
            "Octavos de final",
            "Cuartos de final",
            "Semifinales",
            "Final",
        ],
        64: [
            "Treintaidosavos",
            "Dieciseisavos",
            "Octavos de final",
            "Cuartos de final",
            "Semifinales",
            "Final",
        ],
    }
    names32 = round_names.get(size, ["Final"])
    r = 1 if prelim else 0
    br = 0
    while len(slots) > 1:
        total_rounds = len(names32)
        rounds.append(
            (1, 0, _dminus(final_date, step_days * (total_rounds - 1 - br)), None)
        )
        names.append(names32[br])
        new_slots = []
        for i in range(0, len(slots), 2):
            ties.append((r, slots[i], slots[i + 1]))
            new_slots.append(Wn(len(ties) - 1))
        slots = new_slots
        r += 1
        br += 1
    return rounds, names, ties, len(ties) - 1


def conf_sets(root):
    uefa, conmebol = set(), set()
    path = os.path.join(root, B.MARK)
    if os.path.exists(path):
        for L in open(path, encoding="utf-8", errors="replace"):
            if L.startswith("league "):
                mc = re.search(r"\bcountry=(\d+)", L)
                mf = re.search(r"\bconf=(\d+)", L)
                if mc and mf:
                    if mf.group(1) == "2":
                        uefa.add(int(mc.group(1)))
                    elif mf.group(1) == "4":
                        conmebol.add(int(mc.group(1)))
    return uefa, conmebol or {144, 145, 146, 147, 148, 149, 150, 151, 152, 153}


def apply(pl, root, base, log=print):
    kit = K.Kit(pl, root, base, log, CODE)
    by = kit.by
    uefa_ids, conmebol_ids = conf_sets(root)

    def youth_leagues(want_ids):
        out = []
        for name, L in by.items():
            if re.search(r"Sub-17|U17", name):
                continue
            if not re.search(r"U19|Sub-19|U20|Sub-20|Juvenil A", name):
                continue
            if L["country"] in want_ids:
                out.append(name)
        return out

    uefa = youth_leagues(uefa_ids)
    conmebol = youth_leagues(conmebol_ids)
    if len(uefa) < 8 or len(conmebol) < 4:
        log(
            "youthcups: not enough youth leagues (UEFA %d, CONMEBOL %d): skipped"
            % (len(uefa), len(conmebol))
        )
        return
    yl_rounds, yl_names, yl_ties, yl_final = bracket(
        [T(lg, 1) for lg in uefa], "Play-off preliminar", "05-12", 21
    )
    lib_rounds, lib_names, lib_ties, lib_final = bracket(
        [T(lg, 1) for lg in conmebol], "Play-off preliminar", "03-19", 14
    )
    cups = [
        dict(
            code="YL",
            name="UEFA Youth League",
            host=uefa[0],
            et=False,
            pens=True,
            tier=1,
            fill="09-01",
            rounds=yl_rounds,
            names=yl_names,
            ties=yl_ties,
        ),
        dict(
            code="LIBU20",
            name="Copa Libertadores Sub-20",
            host=conmebol[0],
            et=False,
            pens=True,
            tier=1,
            fill="02-01",
            rounds=lib_rounds,
            names=lib_names,
            ties=lib_ties,
        ),
        dict(
            code="INTU20",
            name="Intercontinental Sub-20",
            host=uefa[0],
            et=False,
            pens=True,
            tier=1,
            fill="08-01",
            rounds=[(1, 0, "08-18", None)],
            names=["Final"],
            ties=[(0, Wn(yl_final, "YL"), Wn(lib_final, "LIBU20"))],
        ),
    ]
    kit.add_cups(cups)
    kit.write_tables()
    kit.cup_lines()
    path = os.path.join(root, B.MARK)
    old = open(path, encoding="utf-8").read().splitlines()
    seen = set(old)
    add = [l for l in kit.lines if l not in seen]
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(chr(10).join(old + add) + chr(10))
    log(
        "youthcups: UEFA Youth League (%d champions), Libertadores Sub-20 (%d), Intercontinental Sub-20; %d line(s)"
        % (len(uefa), len(conmebol), len(add))
    )
