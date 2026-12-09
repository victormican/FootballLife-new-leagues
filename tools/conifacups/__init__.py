"""CONIFA continental cups and World Cup, with CONIFA selections only.

    python out/apply_conifacups.py --staging <root with SiderAddons/livecpk/_FL26SouthAmerica>

Entrants are the senior national teams in the built world whose fid belongs to the CONIFA
set (national_extra group 8, the new 321-357 block, or the present-in-stable list in
conifa_expand.PRESENT_CL), discovered from the built Team.bin after conifa_expand ran.
Continental cups by continent (Europa, Asia, Africa, Sudamerica, Norteamerica,
Oceania) and the World Cup with every
CONIFA selection. Single-leg knockout tcups (adaptacao: no group stage, annual editions
while the real ones are biennial/quadrennial); a preliminary round trims the field to the
next power of two.
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import leaguebuilder as B
import andeskit as K
import pesdb
import playeredit as E
import national_extra as N
from conifa_expand import PRESENT_CL, CONTINENTS, norm, age_of
from youthcups import bracket

CODE = "FL_CFC_"
CONTINENT_OF_FID = {}

for _fid, (_c, _l) in N.CONTINENT_LEVEL.items():
    CONTINENT_OF_FID[_fid] = _c
for _es, _en, _fid, _g in N.NATIONS:
    if _g == 8:
        CONTINENT_OF_FID.setdefault(_fid, "Europa")
for _n, (_c, _l) in PRESENT_CL.items():
    CONTINENT_OF_FID.setdefault(norm(_n), _c)


def apply(pl, root, base, log=print):
    kit = K.Kit(pl, root, base, log, CODE)
    by = kit.by
    team = pesdb.wesys_unpack(
        open(os.path.join(root, "common/etc/pesdb/Team.bin"), "rb").read()
    )
    entrants = {c: [] for c in CONTINENTS}
    for o in range(0, len(team), E.T_REC):
        if not (team[o + 0x53] & 0x80):
            continue
        nm = (
            team[o + 0x170 : o + 0x170 + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
        if not nm or age_of(nm) is not None:
            continue
        tid = int.from_bytes(team[o + 0x08 : o + 0x0C], "little")
        fid = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
        cont = CONTINENT_OF_FID.get(fid) or CONTINENT_OF_FID.get(norm(nm))
        if cont is None:
            continue
        entrants[cont].append((tid, nm, fid))
    for cont in entrants:
        entrants[cont].sort(key=lambda x: norm(x[1]))
    total = sum(len(v) for v in entrants.values())
    log(
        "conifacups: CONIFA selections by continent: %s (total %d)"
        % ({k: len(v) for k, v in entrants.items() if v}, total)
    )
    if total < 8:
        log("conifacups: too few CONIFA selections, skipped")
        return

    def fx(tid):
        return ("fx", tid)

    def host_for(names):
        for n in names:
            if n in by:
                return n
        return next(iter(by))

    cups = []
    finals = {}
    specs = [
        ("CEUR", "Copa Europa de Fútbol de ConIFA", "Europa", "03-12", 14),
        ("CASI", "Copa Asia de Fútbol de ConIFA", "Asia", "03-19", 14),
        ("CAFR", "Copa África de Fútbol de ConIFA", "Africa", "03-26", 14),
        ("CSAM", "Copa América de Fútbol de ConIFA", "Sudamerica", "04-02", 14),
        ("CNAM", "Copa Norteamérica de Fútbol de ConIFA", "Norteamerica", "04-09", 14),
        ("COCE", "Copa Oceanía de Fútbol de ConIFA", "Oceania", "04-16", 14),
    ]
    host_hints = {
        "Europa": ["Premier League U19", "Eredivisie U19"],
        "Asia": ["J.League U19 Championship"],
        "Africa": ["PSL U19 Development League"],
        "Sudamerica": ["Liga Profesional de Fútbol U19"],
        "Norteamerica": ["MLS NEXT U19 A"],
    }
    for code, name, cont, final_date, step in specs:
        lst = entrants.get(cont) or []
        if len(lst) < 4:
            log("conifacups: %s only %d selections, skipped" % (name, len(lst)))
            continue
        rounds, names, ties, fin = bracket(
            [fx(t) for t, _n, _f in lst], "Play-off preliminar", final_date, step
        )
        cups.append(
            dict(
                code=code,
                name=name,
                host=host_for(host_hints.get(cont, [])),
                et=False,
                pens=True,
                tier=1,
                fill="01-15",
                rounds=rounds,
                names=names,
                ties=ties,
            )
        )
        finals[code] = fin
    all_entrants = [fx(t) for cont in CONTINENTS for t, _n, _f in entrants[cont]]
    w_rounds, w_names, w_ties, w_fin = bracket(
        all_entrants, "Play-off preliminar", "08-16", 10
    )
    cups.append(
        dict(
            code="CMUN",
            name="Copa Mundial de Fútbol de ConIFA",
            host=host_for(host_hints["Europa"]),
            et=False,
            pens=True,
            tier=1,
            fill="06-01",
            rounds=w_rounds,
            names=w_names,
            ties=w_ties,
        )
    )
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
        "conifacups: %d continental cup(s) + Mundial CONIFA (%d selections); %d line(s)"
        % (len(cups) - 1, len(all_entrants), len(add))
    )
