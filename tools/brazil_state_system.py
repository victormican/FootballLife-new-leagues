r"""Rebuild the Brazilian state league system as the fifth level, below Serie D.

    import brazil_state_system as BZ
    BZ.apply(merged, cur_plan, base)

Every state top flight keeps its team ids.  Its 2026 participants come from the
Wikipedia lists collected by fetch_state_divisions.py; a club that already plays
in Serie A-D (or in any other built Brazilian league) is never created again.
The lower divisions (A2, A3, A4) are added only where the state really has them,
with at least four clubs after removing duplicates (the game minimum).
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mkworld_conmebol import STATE_NAMES, short

HERE = os.path.dirname(os.path.abspath(__file__))
DIVISIONS = os.path.join(HERE, "data", "brazil_state_divisions.json")
STATE_CLUBS = os.path.join(HERE, "data", "brazil_state_clubs.json")
LEVELS = ("A2", "A3", "A4")
MIN_LOWER_CLUBS = 4


def key(name):
    return re.sub(r"[^a-z0-9]", "", str(name or "").lower())


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def owned(plan):
    """{normalised name: (team id, league name)} of our built Brazilian clubs."""
    out = {}
    for league in (plan or {}).get("leagues") or []:
        if league.get("country") not in (146, "Brazil"):
            continue
        if league.get("state_level") or str(league.get("name", "")).startswith(
            "Campeonato "
        ):
            continue
        names = league.get("club_names") or []
        ids = league.get("teams") or league.get("club_ids") or []
        for i, name in enumerate(names):
            tid = ids[i] if i < len(ids) else None
            if name and isinstance(tid, int) and key(name) not in out:
                out[key(name)] = (tid, league.get("name"))
    return out


def label_to_uf():
    return {label: uf for uf, label in STATE_NAMES.items()}


def state_name(league_name):
    """'Campeonato Paulista A2' -> 'Paulista'; 'Campeonato Carioca' -> 'Carioca'."""
    name = re.sub(r"\s+A[234]$", "", str(league_name or "").strip())
    return name[len("Campeonato ") :] if name.startswith("Campeonato ") else name


def unique(clubs, taken, league_name, own, log):
    """Real participants; a club of Serie A-D is reused, never created again."""
    out = []
    for value in clubs:
        nm = short(value)
        k = key(nm)
        if not nm or k in taken:
            continue
        owner = own.get(k)
        if owner and owner[1] == league_name:
            out.append((nm, owner[0]))
        elif owner:
            continue
        else:
            out.append((nm, None))
        taken.add(k)
    return out


def apply(merged, cur_plan, base, log=print):
    divisions = load(DIVISIONS) if os.path.isfile(DIVISIONS) else {}
    categories = load(STATE_CLUBS) if os.path.isfile(STATE_CLUBS) else {}
    own = owned(cur_plan)
    taken = set()
    uf_of = label_to_uf()
    by_name = {L["name"]: L for L in merged.get("leagues") or []}
    top = {}
    made = reused = skipped = 0

    # ---- A1: real participants, original team ids kept -----------------------------------------
    for league in merged.get("leagues") or []:
        if league.get("country") not in ("Brazil", 146):
            continue
        name = str(league.get("name") or "")
        if not name.startswith("Campeonato "):
            continue
        label = state_name(name)
        if label not in uf_of:
            continue
        uf = uf_of[label]
        top[uf] = name
        raw = (divisions.get(uf) or {}).get("A1") or []
        if len(raw) < 4:
            raw = categories.get(uf) or league.get("club_names") or []
        rows = unique(raw, taken, name, own, log)[:32]
        if len(rows) < 4:
            log("state A1 %s: too few clubs, kept as it was" % name)
            continue
        league["club_names"] = [nm for nm, _tid in rows]
        league["club_ids"] = [tid if tid else "" for _nm, tid in rows]
        league["clubs"] = len(rows)
        league["above"] = None
        league["tier"] = 5
        league["legs"] = 2 if len(rows) <= 27 else 1
        league["europe"] = []
        league["state_level"] = 1
        reused += sum(1 for _nm, tid in rows if tid)

    # ---- lower divisions: only where the state really has them ---------------------------------
    for uf, label in sorted(STATE_NAMES.items(), key=lambda kv: kv[1]):
        parent = top.get(uf)
        a2 = None
        for level in LEVELS:
            raw = (divisions.get(uf) or {}).get(level) or []
            if len(raw) < MIN_LOWER_CLUBS or not parent:
                continue
            name = "Campeonato %s %s" % (label, level)
            if name in by_name:
                if level == "A2":
                    a2 = name
                parent = name
                continue
            rows = unique(raw, taken, name, own, log)[:32]
            if len(rows) < MIN_LOWER_CLUBS:
                skipped += 1
                continue
            # The runtime rank field has three bits. A4 shares A3's rank and
            # keeps its own Select Team folder under the state's level 5 tree.
            above = a2 if level == "A4" and a2 else parent
            league = {
                "name": name,
                "country": "Brazil",
                "clubs": len(rows),
                "legs": 2 if len(rows) <= 27 else 1,
                "above": above,
                "exchange": 2,
                "club_names": [nm for nm, _tid in rows],
                "club_ids": [tid if tid else "" for _nm, tid in rows],
                "europe": [],
                "state_level": int(level[1]),
            }
            merged["leagues"].append(league)
            by_name[name] = league
            if level == "A2":
                a2 = name
            parent = name
            made += 1

    log(
        "state system: %d A1 kept (%d ids reused), %d real lower divisions added, "
        "%d dropped for duplicates (%d remaining states)"
        % (len(top), reused, made, skipped, len(divisions))
    )
    return made, reused


def tiers(plan):
    """Keep state divisions below Serie D and inside the rank field's range."""
    changed = 0
    for league in (plan or {}).get("leagues") or []:
        if not league.get("state_level"):
            continue
        league["tier"] = min(max(int(league.get("tier") or 5), 5), 7)
        changed += 1
    return changed
