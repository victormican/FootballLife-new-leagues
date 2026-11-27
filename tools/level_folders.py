"""Build the nested `Level` folders of every divided league of the world.

The Select Team tree (fl26confgroups.dll) reads two world-file lines:

    confsub slots=<slot>:<folder>,...
    confsubnames <folder>:<parent>:<cid>:<name>|...

A folder is a row inside its parent country (parent 0) or inside another folder.
This module derives that tree from the plan's `gsets`: for every promotion set
the host division becomes a folder and each of its groups/zones becomes a child
folder.  Leagues already filed by a country rule (Argentina's 14 folders, for
instance) keep their folder; only unassigned slots are added.

European leagues additionally get a `LEVEL n` folder per division: the game's
own top divisions have no line in the world file, but their Select Team slots
are known, so they are filed in the same tree as our leagues.

NFOLD in the DLL is 1024, so ids 1..1023 are available.  Names are capped at 47
characters by the DLL and cannot contain '|'.
"""

import os
import re

MAX_FOLDERS = 1023
NAME_MAX = 47
LEVEL_MAX = 20
UEFA = 2
FOCUS = {
    "England",
    "Spain",
    "Belgium",
    "Netherlands",
    "Portugal",
    "France",
    "Turkey",
    "Italy",
}

NATIVE_SLOTS = {
    7: ("England", 1),
    50: ("England", 2),
    11: ("Spain", 1),
    51: ("Spain", 2),
    84: ("Belgium", 1),
    10: ("Netherlands", 1),
    8: ("Portugal", 1),
}


def _parse(lines):
    subs, folds = {}, []
    for line in lines:
        m = re.match(r"^confsub slots=(.*)$", line)
        if m:
            for part in m.group(1).split(","):
                if ":" not in part:
                    continue
                a, b = part.split(":", 1)
                try:
                    subs[int(a)] = int(b)
                except ValueError:
                    pass
        m = re.match(r"^confsubnames (.*)$", line)
        if m:
            for part in m.group(1).split("|"):
                bits = part.split(":", 3)
                if len(bits) != 4:
                    continue
                try:
                    folds.append((int(bits[0]), int(bits[1]), int(bits[2]), bits[3]))
                except ValueError:
                    pass
    return subs, {f[0]: (f[1], f[2], f[3]) for f in folds}


def apply(pl, world_file, log=print, base=None):
    """Merge the plan's divided leagues and the European LEVEL folders into the world file."""
    with open(world_file, "r", encoding="utf-8-sig", newline="") as f:
        ending = "\r\n" if "\r\n" in f.read(4096) else "\n"
        f.seek(0)
        lines = f.read().splitlines()

    subs, folds = _parse(lines)
    by_key = {(p, n, c): f for f, (p, c, n) in folds.items()}
    by_rid = {L["rid"]: L for L in pl.get("leagues") or []}
    next_id = max(folds, default=0) + 1
    added, reused = 0, 0

    def folder(name, parent, cid, slot):
        """Return a folder id, creating it when neither the slot nor the name exists."""
        nonlocal next_id, added, reused
        if slot in subs and subs[slot] > 0:
            reused += 1
            return subs[slot]
        if next_id > MAX_FOLDERS:
            return 0
        name = re.sub(r"[|\r\n]", "/", str(name or "")).strip()[:NAME_MAX]
        if not name:
            return 0
        key = (parent, name, int(cid or 0))
        if key in by_key:
            f = by_key[key]
            if slot is not None and slot >= 0:
                subs[slot] = f
            reused += 1
            return f
        f = next_id
        next_id += 1
        folds[f] = (parent, int(cid or 0), name)
        by_key[key] = f
        if slot is not None and slot >= 0:
            subs[slot] = f
        added += 1
        return f

    for gset in pl.get("gsets") or []:
        hosts = {}
        for rid, _n in gset.get("ups") or []:
            H = by_rid.get(rid)
            if not H:
                continue
            slot = H.get("slot", 123)
            hosts[rid] = folder(H.get("name"), 0, H.get("cid"), slot)

        for rid, _exchange, above in gset.get("lows") or []:
            L = by_rid.get(rid)
            if not L:
                continue
            slot = L.get("slot", 123)
            if slot is None or slot == 123 or slot >= 1024:
                continue
            parent = hosts.get(above, 0)
            if not parent and above in by_rid:
                H = by_rid[above]
                parent = folder(H.get("name"), 0, H.get("cid"), H.get("slot", 123))
            label = L.get("group_label") or L.get("name")
            folder(
                label,
                parent,
                L.get("cid") or (by_rid.get(above) or {}).get("cid"),
                slot,
            )

    if base:
        import leaguebuilder as B

        uefa = {
            n
            for n, code in B.country_confederations(base).items()
            if code == UEFA and n in FOCUS
        }
        fid_of = dict(B.country_ids(base))
    else:
        uefa = set(FOCUS)
        fid_of = {}
    name_of = {f: n for n, f in fid_of.items()}

    levels = {}
    for slot, (country, tier) in sorted(NATIVE_SLOTS.items()):
        if country not in uefa or not 1 <= tier <= LEVEL_MAX:
            continue
        key = (country, tier)
        if key not in levels:
            levels[key] = folder("LEVEL %d" % tier, 0, fid_of.get(country, 0), -1)
        subs[slot] = levels[key]

    for L in pl.get("leagues") or []:
        c = L.get("country")
        country = c if isinstance(c, str) else name_of.get(c)
        if country not in uefa:
            continue
        tier = L.get("tier")
        try:
            tier = int(tier)
        except (TypeError, ValueError):
            continue
        if not 1 <= tier <= LEVEL_MAX:
            continue
        key = (country, tier)
        if key not in levels:
            levels[key] = folder("LEVEL %d" % tier, 0, fid_of.get(country, 0), -1)
        slot = L.get("slot")
        if slot is None or not 0 <= slot < 1024:
            continue
        f = subs.get(slot, 0)
        if f:
            parent, cid, nm = folds.get(f, (0, 0, ""))
            if not nm.startswith("LEVEL "):
                folds[f] = (levels[key], cid, nm)
        else:
            subs[slot] = levels[key]

    kept = [
        l
        for l in lines
        if not l.startswith("confsub ") and not l.startswith("confsubnames ")
    ]
    subs_line = "confsub slots=" + ",".join(
        "%d:%d" % (s, f) for s, f in sorted(subs.items()) if f > 0
    )
    names_line = "confsubnames " + "|".join(
        "%d:%d:%d:%s" % (f, p, c, n) for f, (p, c, n) in sorted(folds.items())
    )
    kept.extend((subs_line, names_line))
    with open(world_file, "w", encoding="utf-8", newline="") as f:
        f.write(ending.join(kept) + ending)
    log(
        "level folders: %d added, %d reused, %d total (max id %d, %d LEVEL folders)"
        % (added, reused, len(folds), max(folds, default=0), len(levels))
    )
    return added, reused
