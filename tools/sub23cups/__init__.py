"""Olympic Sub-23 path: continental qualifiers + Olympic tournament.

    python out/apply_sub23cups.py --staging <root with SiderAddons/livecpk/_FL26SouthAmerica>

Entrants are the Sub-23 national teams in the built world (after conifa_expand restored
them), by confederation from the world file's conf= assignment: UEFA (2), AFC (3),
CONMEBOL (4), CAF (5), CONCACAF (6), OFC (7). Continental cups are single-leg knockouts
with a third-place match where the third slot exists; the Olympic tournament (16) takes
champion + runner-up + third from CONMEBOL/AFC/CAF/UEFA, champion + runner-up + third
from CONCACAF (adaptacao: the real CONCACAF slot is one), and the OFC champion.
Real editions/dates referenced by the user: AFC Saudi Arabia 2026, CONMEBOL Ecuador 2027,
CAF Egypt 2027; the play here is annual for a playable season.
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import leaguebuilder as B
import andeskit as K
from andeskit import Wn, Ls
import pesdb
import playeredit as E
from conifa_expand import age_of, norm
from youthcups import bracket

CODE = "FL_O23_"
CONFED = {2: "UEFA", 3: "AFC", 4: "CONMEBOL", 5: "CAF", 6: "CONCACAF", 7: "OFC"}


def conf_sets(root):
    out = {c: set() for c in CONFED}
    path = os.path.join(root, B.MARK)
    for L in open(path, encoding="utf-8", errors="replace"):
        if L.startswith("league "):
            mc = re.search(r"\bcountry=(\d+)", L)
            mf = re.search(r"\bconf=(\d+)", L)
            if mc and mf and int(mf.group(1)) in out:
                out[int(mf.group(1))].add(int(mc.group(1)))
    return out


def with_third(entrants, prelim_name, final_date, step):
    """bracket() plus a third-place tie between the semifinal losers (same round as the final)."""
    rounds, names, ties, fin = bracket(entrants, prelim_name, final_date, step)
    semi = [i for i, (rd, _a, _b) in enumerate(ties) if rd == len(rounds) - 2]
    if len(semi) != 2:
        return rounds, names, ties, fin, None
    third = len(ties)
    ties.append((len(rounds) - 1, Ls(semi[0]), Ls(semi[1])))
    return rounds, names, ties, fin, third


def apply(pl, root, base, log=print):
    kit = K.Kit(pl, root, base, log, CODE)
    by = kit.by
    confs = conf_sets(root)
    team = pesdb.wesys_unpack(
        open(os.path.join(root, "common/etc/pesdb/Team.bin"), "rb").read()
    )
    entrants = {name: [] for name in CONFED.values()}
    for o in range(0, len(team), E.T_REC):
        if not (team[o + 0x53] & 0x80):
            continue
        nm = (
            team[o + 0x170 : o + 0x170 + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
        if not nm or age_of(nm) != 23:
            continue
        tid = int.from_bytes(team[o + 0x08 : o + 0x0C], "little")
        fid = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
        for code, cname in CONFED.items():
            if fid in confs.get(code, set()):
                entrants[cname].append((tid, nm))
                break
    for c in entrants:
        entrants[c].sort(key=lambda x: norm(x[1]))
    log(
        "sub23cups: Sub-23 teams by confederation: %s"
        % {k: len(v) for k, v in entrants.items()}
    )

    def fx(tid):
        return ("fx", tid)

    def host_for(want_conf=None, hints=()):
        for h in hints:
            if h in by:
                return h
        if want_conf is not None:
            ids = confs.get(want_conf, set())
            for name, L in by.items():
                if L["country"] in ids and re.search(r"Sub-23|U23", name):
                    return name
        return "Premier League U19" if "Premier League U19" in by else next(iter(by))

    specs = [
        # code, name, confederation code, final date, step days, with third-place tie
        ("UEF23", "Campeonato Europeo Sub-23", 2, "05-20", 14, True),
        ("AFC23", "Campeonato Asiático Sub-23", 3, "02-28", 14, True),
        ("PRE23", "Preolímpico Sudamericano Sub-23", 4, "06-20", 14, True),
        ("CAF23", "Copa Africana de Naciones Sub-23", 5, "11-08", 14, True),
        ("CON23", "Campeonato Sub-23 de CONCACAF", 6, "03-15", 14, True),
        ("OFC23", "Torneo Preolímpico Sub-23 de Oceanía", 7, "03-22", 14, False),
    ]
    cups = []
    slots = {}  # (confederation, kind) -> source for the Olympic bracket; kind: champ/runner/third
    for code, name, confcode, final_date, step, third in specs:
        cname = CONFED[confcode]
        lst = entrants.get(cname) or []
        if len(lst) < 4:
            log("sub23cups: %s only %d Sub-23 teams, skipped" % (name, len(lst)))
            continue
        rounds, names, ties, fin, third_idx = (
            with_third(
                [fx(t) for t, _n in lst], "Play-off preliminar", final_date, step
            )
            if third
            else (
                bracket(
                    [fx(t) for t, _n in lst], "Play-off preliminar", final_date, step
                )
                + (None,)
            )
        )
        cups.append(
            dict(
                code=code,
                name=name,
                host=host_for(confcode),
                et=False,
                pens=True,
                tier=1,
                fill="01-15",
                rounds=rounds,
                names=names,
                ties=ties,
            )
        )
        slots[(cname, "champ")] = Wn(fin, code)
        slots[(cname, "runner")] = Ls(fin, code)
        if third_idx is not None:
            slots[(cname, "third")] = Wn(third_idx, code)

    olympic = []
    for cname in ("UEFA", "CONMEBOL", "AFC", "CAF", "CONCACAF"):
        for kind in ("champ", "runner", "third"):
            if (cname, kind) in slots:
                olympic.append(slots[(cname, kind)])
    if ("OFC", "champ") in slots:
        olympic.append(slots[("OFC", "champ")])
    if len(olympic) < 8:
        log(
            "sub23cups: only %d Olympic qualifiers, Olympic tournament skipped"
            % len(olympic)
        )
    else:
        # seed order for a 16-team bracket (champions seeded 1-6, runners-up next, thirds last):
        # current order is champ/runner/third per confederation; interleave for a fair bracket
        if len(olympic) == 16:
            seeded = (
                [olympic[i] for i in (0, 3, 6, 9, 12, 15)]
                + [olympic[i] for i in (1, 4, 7, 10, 13)]
                + [olympic[i] for i in (2, 5, 8, 11, 14)]
            )
            order16 = [1, 16, 8, 9, 5, 12, 4, 13, 3, 14, 6, 11, 7, 10, 2, 15]
            olympic = [seeded[i - 1] for i in order16]
        o_rounds, o_names, o_ties, _o_fin = bracket(
            olympic, "Play-off preliminar", "12-12", 10
        )
        cups.append(
            dict(
                code="OLY23",
                name="Torneo Olímpico Sub-23",
                host=host_for(2),
                et=False,
                pens=True,
                tier=1,
                fill="11-01",
                rounds=o_rounds,
                names=o_names,
                ties=o_ties,
            )
        )
    if not cups:
        log("sub23cups: no cups created")
        return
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
        "sub23cups: %d cup(s) (continentals + Olimpico with %d qualifiers); %d line(s)"
        % (len(cups), len(olympic), len(add))
    )
