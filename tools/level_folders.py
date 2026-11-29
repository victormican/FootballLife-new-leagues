"""Build the nested `Level` folders of every divided league of the world.

The Select Team tree (fl26confgroups.dll) reads two world-file lines:

    confsub slots=<slot>:<folder>,...
    confsubnames <folder>:<parent>:<cid>:<name>|...

A folder is a row inside its parent country (parent 0) or inside another folder.
This module derives that tree from the plan's `gsets`: for every promotion set
the host division becomes a folder and each of its groups/zones becomes a child
folder.  Leagues already filed by a country rule (Argentina's 14 folders, for
instance) keep their folder; only unassigned slots are added.

Every country additionally gets a `LEVEL n` folder per division: the game's
own top divisions have no line in the world file, but their Select Team slots
are known (NATIVE_SLOTS), so they are filed in the same tree as our leagues.

NFOLD in the DLL is 1024, so ids 1..1023 are available.  Names are capped at 47
characters by the DLL and cannot contain '|'.
"""

import os
import re

import state_flags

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

# Select Team slots of the game's own leagues, read from `confgroups countries=`
# of the built world (Country.bin ids, not names: the game calls the USA "Usa").
# The old map had 8=Portugal and 84=Belgium; the game puts France on 8 and
# Belgium on 88, which is why a country's folder showed another country's name.
NATIVE_SLOTS = {
    7: (204, 1),  # England
    50: (204, 2),
    11: (236, 1),  # Spain
    51: (236, 2),
    8: (208, 1),  # France
    52: (208, 2),
    9: (215, 1),  # Italy
    53: (215, 2),
    10: (224, 1),  # Netherlands
    12: (228, 1),  # Portugal
    13: (146, 1),  # Brazil Série A
    122: (146, 2),  # Brazil Série B
    14: (144, 1),  # Argentina
    15: (147, 1),  # Chile Liga de Primera
    16: (210, 1),  # Germany
    17: (135, 1),  # MLS (First/Second Round 166/167)
    88: (197, 1),  # Belgium
    96: (190, 1),  # Turkey
    99: (148, 1),  # Liga BetPlay DIMAYOR I/II (168/169)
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
    """Merge the plan's divided leagues and every country's LEVEL folders into the world file."""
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

    host_folder_of, group_folder_of, groups_by_host = {}, {}, {}
    lows_by_host = {}
    for gset in pl.get("gsets") or []:
        for rid, _exchange, above in gset.get("lows") or []:
            lows_by_host.setdefault(above, []).append(rid)

    for gset in pl.get("gsets") or []:
        hosts = {}
        for rid, _n in gset.get("ups") or []:
            H = by_rid.get(rid)
            if not H:
                continue
            groups_by_host.setdefault(rid, [])
            lows = [by_rid[x] for x in lows_by_host.get(rid, []) if x in by_rid]
            htier = H.get("tier")
            # A division that is a single league stays on its LEVEL: only a host
            # folder when its own tier is actually split into zones/groups.
            if not any(L.get("tier") == htier for L in lows):
                continue
            slot = H.get("slot", 123)
            hosts[rid] = folder(H.get("name"), 0, H.get("cid"), slot)
            host_folder_of[rid] = hosts[rid]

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
                lows = [by_rid[x] for x in lows_by_host.get(above, []) if x in by_rid]
                if any(x.get("tier") == H.get("tier") for x in lows):
                    parent = folder(H.get("name"), 0, H.get("cid"), H.get("slot", 123))
                    host_folder_of[above] = parent
            label = L.get("group_label") or L.get("name")
            group_folder_of[rid] = folder(
                label,
                parent,
                L.get("cid") or (by_rid.get(above) or {}).get("cid"),
                slot,
            )
            groups_by_host.setdefault(above, []).append(rid)

    if base:
        import leaguebuilder as B

        fid_of = dict(B.country_ids(base))
    else:
        fid_of = {}
    name_of = {f: n for n, f in fid_of.items()}

    levels = {}

    def level_folder(fid, tier):
        """The country's LEVEL n folder, created on the first division that needs it."""
        if not 1 <= tier <= LEVEL_MAX or not fid:
            return 0
        key = (fid, tier)
        if key not in levels:
            levels[key] = folder("LEVEL %d" % tier, 0, fid, -1)
        return levels[key]

    for slot, (fid, tier) in sorted(NATIVE_SLOTS.items()):
        level = level_folder(fid, tier)
        if level:
            subs[slot] = level

    def children_of(f):
        return [x for x, (p, _c, _n) in folds.items() if p == f]

    # Every league of every country, not only the eight European focus countries:
    # a single league goes straight to its LEVEL (the LEVEL row is the league and
    # opens its teams); only a tier split into zones/groups gets child folders.
    for L in pl.get("leagues") or []:
        if L.get("state_level"):
            continue  # the Brazil pass below gives each state its own subtree
        c = L.get("country")
        country = c if isinstance(c, str) else name_of.get(c)
        fid = c if isinstance(c, int) else fid_of.get(country)
        if fid is None:
            continue
        try:
            tier = int(L.get("tier"))
        except (TypeError, ValueError):
            continue
        slot = L.get("slot")
        if slot is None or not 0 <= slot < 1024:
            continue
        level = level_folder(fid, tier)
        if not level:
            continue
        f = subs.get(slot, 0)
        if not f:
            subs[slot] = level
            continue
        parent, cid, nm = folds.get(f, (0, 0, ""))
        if nm.startswith("LEVEL "):
            continue
        if f == group_folder_of.get(L.get("rid")):
            continue  # grouped leagues are re-filed under their own division below
        if nm == str(L.get("name") or "") and not children_of(f):
            # The LEVEL itself is the league row; the wrapper is dropped at the
            # end unless a zone pass adopts it as a group host.
            subs[slot] = level
            for s, sf in list(subs.items()):
                if sf == f:
                    subs[s] = level
            continue
        folds[f] = (level, cid, nm)

    def league_tier(L):
        try:
            return int(L.get("tier") or 0)
        except (TypeError, ValueError):
            return 0

    def league_fid(L):
        c = L.get("country")
        return c if isinstance(c, int) else fid_of.get(c)

    # A group set that feeds a *higher* division (Especial 3 -> Primera C 4,
    # Serie C 3 -> Serie D 4) needs its own host folder at the deeper LEVEL:
    # the feeding division stays where it belongs and the groups hang off the
    # real division's folder, not off the promotion source.
    for host_rid, group_rids in groups_by_host.items():
        if not group_rids:
            continue
        groups = [by_rid[r] for r in group_rids if r in by_rid]
        if not groups:
            continue
        first = groups[0]
        gtier = league_tier(first)
        host = by_rid.get(host_rid)
        if not host:
            continue  # a virtual promotion root: zones already sit on their LEVEL
        if league_tier(host) == gtier:
            continue
        gfid = league_fid(first) or fid_of.get("Brazil", 146)
        glevel = level_folder(gfid, gtier)
        if not glevel:
            continue
        names = [str(G.get("name") or "") for G in groups]
        prefix = os.path.commonprefix(names) if names else ""
        prefix = re.sub(r"[\s\d]+$", "", prefix).strip()
        if not prefix:
            prefix = str(host.get("name") or "").strip()
        if prefix in names:
            # "Primera C" + "Primera C Zona B" are the zones themselves: they
            # hang straight off the LEVEL, with no duplicate host above them.
            for G in groups:
                f = group_folder_of.get(G["rid"])
                if f and f in folds:
                    folds[f] = (glevel, folds[f][1], folds[f][2])
            continue
        ghost = folder(prefix, glevel, gfid, -1)
        if not ghost:
            continue
        for G in groups:
            f = group_folder_of.get(G["rid"])
            if f and f in folds:
                folds[f] = (ghost, folds[f][1], folds[f][2])

    by_key.clear()
    by_key.update(((parent, name, cid), f) for f, (parent, cid, name) in folds.items())

    # Brazil: Serie D is the fourth level and the state pyramids are the fifth.
    # The generic passes above file some of these slots under their promotion
    # host (Serie C); re-file them explicitly so the tree matches the real
    # pyramid without deleting any folder that was already there.
    brazil_fid = fid_of.get("Brazil", 146)
    state_levels = {}

    d_root = level_folder(brazil_fid, 4)
    d_host = folder("Brasileirao Serie D", d_root, brazil_fid, -1)
    d_groups = 0
    for L in pl.get("leagues") or []:
        c = L.get("country")
        country = c if isinstance(c, str) else name_of.get(c)
        if country != "Brazil" or not str(L.get("name", "")).startswith(
            "Brasileirao Serie D"
        ):
            continue
        slot = L.get("slot")
        if slot is None or not 0 <= slot < 1024:
            continue
        subs[slot] = folder(
            L.get("group_label") or L.get("name"), d_host, L.get("cid"), slot
        )
        d_groups += 1

    s_root = level_folder(brazil_fid, 5)
    state_rows = {}
    for L in pl.get("leagues") or []:
        if not L.get("state_level"):
            continue
        name = re.sub(r"\s+A[234]$", "", str(L.get("name") or "").strip())
        label = name[len("Campeonato ") :] if name.startswith("Campeonato ") else name
        state_rows.setdefault(label, []).append(L)

    # A previous build filed the state leagues under "Campeonatos Estaduais" and
    # gave every one a "División n" folder.  Drop that tree before writing the
    # new one, or stale wrappers stay visible in Select Team.
    state_slots = {
        L.get("slot")
        for rows in state_rows.values()
        for L in rows
        if L.get("slot") is not None and 0 <= L["slot"] < 1024
    }
    stale = set()
    old_level5 = {
        f for f, (_p, c, n) in folds.items() if n == "LEVEL 5" and c == brazil_fid
    }
    roots = [
        f
        for f, (p, _c, n) in folds.items()
        if n == "Campeonatos Estaduais"
        or (n.startswith("Campeonato ") and p in old_level5)
    ]
    for root in roots:
        stack = [root]
        while stack:
            x = stack.pop()
            if x in stale:
                continue
            stale.add(x)
            stack.extend(c for c, (pp, _cc, _nn) in folds.items() if pp == x)
    for f in stale:
        del folds[f]
    for s, f in list(subs.items()):
        if f in stale or s in state_slots:
            subs.pop(s, None)
    by_key.clear()
    by_key.update(((p, n, c), f) for f, (p, c, n) in folds.items())

    s_host = folder("Estatales", s_root, state_flags.BRAZIL_CID, -1)
    s_divisions = 0
    for label, rows in sorted(state_rows.items()):
        uf = state_flags.uf_of_label(label)
        cid = state_flags.STATE_CID.get(uf, 0)
        div_levels = [int(L.get("state_level") or 1) for L in rows]
        state_folder = 0
        if len(rows) > 1:
            state_folder = folder("Campeonato %s" % label, s_host, cid, -1)
        for L, level in sorted(zip(rows, div_levels), key=lambda row: row[1]):
            slot = L.get("slot")
            if slot is None or not 0 <= slot < 1024:
                continue
            if state_folder:
                division = "%s División %d" % (label, level)
                subs[slot] = folder(division, state_folder, cid, slot)
            else:
                # One division only: the league itself is shown inside
                # "Estatales", without an extra championship/division folder.
                subs[slot] = s_host
            s_divisions += 1
        state_levels[label] = max(div_levels, default=1)
    log(
        "brazil folders: Serie D %d groups under LEVEL 4; %d state divisions in "
        "%d states under LEVEL 5; Estatales flag %d, %d state flags"
        % (
            d_groups,
            s_divisions,
            len(state_levels),
            state_flags.BRAZIL_CID,
            len(state_flags.STATE_CID),
        )
    )

    # A leaf folder no slot points to is a stale wrapper: the league now hangs
    # straight off its LEVEL.  Containers and parents of zones are kept.
    containers = {
        "Regionais",
        "Estatales",
        "Brasileirao Serie D",
        "Brasileirao Serie C",
        "Primera C",
        "Primera C (Argentina)",
        "Primera C Especial",
    }
    referenced = set(subs.values())
    dropped = 0
    for f, (p, _c, n) in list(folds.items()):
        if p or n.startswith("LEVEL ") or n in containers:
            continue
        if f in referenced or children_of(f):
            continue
        del folds[f]
        dropped += 1

    # Nothing may stay loose at a country's root: a division belongs to a LEVEL.
    # Parallel divisions of one level are labelled 3.1, 3.2, 3.3 ... so they read
    # as one tier with several leagues instead of unrelated top-level folders.
    by_name, by_cid = {}, {}
    for L in pl.get("leagues") or []:
        by_name.setdefault(str(L.get("name") or ""), L)
        if L.get("cid") is not None:
            by_cid.setdefault(L.get("cid"), L)
    orphans = []
    for f, (p, c, n) in list(folds.items()):
        if p or n.startswith("LEVEL ") or n in containers:
            continue
        L = by_name.get(n) or by_cid.get(c)
        if not L:
            continue
        fc = L.get("country")
        fid = fc if isinstance(fc, int) else fid_of.get(fc)
        try:
            tier = int(L.get("tier"))
        except (TypeError, ValueError):
            continue
        level = level_folder(fid, tier)
        if not level:
            continue
        folds[f] = (level, c, n)
        orphans.append((f, fid, tier))
    parallel = {}
    for f, fid, tier in orphans:
        parallel.setdefault((fid, tier), []).append(f)
    labelled = 0
    for (fid, tier), fs in parallel.items():
        if len(fs) < 2:
            continue
        for i, f in enumerate(sorted(fs), 1):
            p, c, n = folds[f]
            folds[f] = (p, c, ("%d.%d %s" % (tier, i, n))[:NAME_MAX])
            labelled += 1
    if orphans:
        log(
            "root folders: %d filed under LEVEL (%d parallel divisions labelled n.k, "
            "%d stale wrappers dropped)" % (len(orphans), labelled, dropped)
        )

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
