"""Fix the installed FL27 world: merge duplicate competitions, regroup and split oversized rows.

    python fix_world_install.py --world <world> [--apply]

Without --apply it only prints what it would do.  With --apply it writes a timestamped backup
of the tables and fl26world.txt first.

What it fixes
  * Brasileirao Serie D: GigaPack's 20-club competition is removed; its clubs (ids, badges,
    kits, squads) take the places of the same clubs in the 16 groups.
  * Colombia Primera C: the 19-club GigaPack competition is removed; its clubs take their
    places in the 27 groups.
  * Argentina Primera C: GigaPack's 28-club Metropolitana is removed; its clubs take their
    places in the two zones.
  * No-FIFA: the 10 country leagues in the No-FIFA group move to Clubes No-FIFA; the group
    keeps only national teams.
  * Oceania: the one 11-club competition becomes 11 one-team rows, one per nation, each with
    its own flag.
  * Classics: the three rows of 100/102/51 teams are split into rows of at most 48, because a
    regulation's team count is six bits and its club list holds 48; the rest were never read.
"""

import argparse, json, os, re, shutil, struct, sys, time, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M
import pesdb

M.CID_WIDE = True
C, R, E = M.COMP, M.REG, M.ENT
REGION_CLASSICS = 222
GROUP_CLASSICS = 12
GROUP_OCEANIA = 6
GROUP_NOFIFA = 7
GROUP_CLUBS_NOFIFA = 11
OCEANIA_CID = 4000
CLASSICS_CIDS = (2568, 2569, 2570)
CLASSICS_LEVELS = ("Classic Clubs", "Classic Nations", "Brands")
CLASSICS_TIER = {"Classic Clubs": 1, "Classic Nations": 2, "Brands": 3}
MAX_ROW = 48
SERIE_D_CID = 1321
PRIMERA_C_CID = 703
ARGENTINA_C_CID = 1329
SERIE_D_GROUPS = [c for c in range(1013, 1030) if c != 1023]
PRIMERA_C_GROUPS = list(range(986, 1013))
ARGENTINA_GROUPS = [877, 878]

SERIE_D_ALIASES = {
    "abcfutebolclube": "abc",
    "asadearapiraca": "asa",
    "csalagoano": "csa",
    "nacionaldemanaus": "nacionalam",
}
ARGENTINA_ALIASES = {
    "argentino": "argentinoderosario",
    "centralcordoba": "centralcordobar",
    "justojosedeurquiza": "jjurquiza",
    "leandronalem": "lnalem",
}


def norm(s):
    s = (
        unicodedata.normalize("NFKD", str(s or ""))
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return "".join(c for c in s if c.isalnum())


def load(db, name):
    data = open(os.path.join(db, name + ".bin"), "rb").read()
    return data[:3], bytearray(pesdb.wesys_unpack(data))


def write(db, name, header, raw):
    open(os.path.join(db, name + ".bin"), "wb").write(
        pesdb.wesys_pack(bytes(raw), header)
    )


def cid_at(comp, off):
    return M.comp_cid(comp, off)


def comp_offset(comp, cid):
    for off in range(0, len(comp), C):
        if cid_at(comp, off) == cid:
            return off
    return None


def reg_offsets(regs, cid):
    out = []
    for off in range(0, len(regs), R):
        if M.reg_cid(regs, off) == cid:
            out.append(off)
    return out


def entry_offsets(ents, cid):
    out = []
    for off in range(0, len(ents), E):
        if pesdb.entry_rows(ents[off : off + E])[0]["comp"] == cid:
            out.append(off)
    return out


def entries_of(ents, cid):
    out = []
    for off in range(0, len(ents), E):
        e = pesdb.entry_rows(ents[off : off + E])[0]
        if e["comp"] == cid:
            out.append((off, e))
    out.sort(key=lambda x: x[1]["slot"])
    return out


def zero_comp(comp, cid):
    off = comp_offset(comp, cid)
    if off is not None:
        comp[off : off + C] = bytes(C)


def zero_regs(regs, cid):
    for off in reg_offsets(regs, cid):
        regs[off : off + R] = bytes(R)


def zero_entries(ents, cid):
    for off, e in entries_of(ents, cid):
        ents[off : off + E] = struct.pack("<III", 0xFFFFFFFF, e["rowid"], 0)


def set_entry_team(ents, off, team):
    struct.pack_into("<I", ents, off, team)


def free_cids(comp, start):
    used = {cid_at(comp, o) for o in range(0, len(comp), C)}
    out = []
    n = start
    while len(out) < 64:
        if n not in used:
            out.append(n)
        n += 1
    return out


def free_rids(regs, start):
    used = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), R)
    }
    out = []
    n = start
    while len(out) < 64:
        if n not in used:
            out.append(n)
        n += 1
    return out


def world_slots(lines):
    used = set()
    for line in lines:
        m = re.search(r"\bslot=(\d+)", line)
        if m:
            used.add(int(m.group(1)))
    conf = next((l for l in lines if l.startswith("confgroups ")), "")
    m = re.search(r"\bslots=([^ ]*)", conf)
    if m:
        used |= {int(a) for a, _ in re.findall(r"(\d+):(\d+)", m.group(1))}
    return used


def free_slots(lines, start=362):
    used = world_slots(lines)
    return [s for s in range(start, 2048) if s not in used]


def league_lines(lines):
    out = {}
    for line in lines:
        if line.startswith("league "):
            m = re.match(r"league (\d+)", line)
            if m:
                out[int(m.group(1))] = line
    return out


def line_cid(line):
    m = re.search(r"\bcid=(\d+)", line)
    return int(m.group(1)) if m else None


def make_line(rid, cid, region, country, slot, tier, name, clubs):
    return (
        "league %d cid=%d region=%d country=%d conf=0 slot=%d tier=%d promote=0 demote=0 "
        "clubs=%d legs=1 kickoff=166 name=%s"
        % (rid, cid, region, country, slot, tier, clubs, name)
    )


def conf_pairs(conf, key):
    m = re.search(r"\b%s=([^ ]*)" % key, conf)
    if not m:
        return []
    return [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", m.group(1))]


def conf_set(conf, key, pairs):
    m = re.search(r"\b%s=([^ ]*)" % key, conf)
    val = ",".join("%d:%d" % p for p in sorted(pairs))
    if not m:
        return conf + " " + key + "=" + val
    return conf[: m.start(1)] + val + conf[m.end(1) :]


def map_club(name, pool, aliases):
    key = norm(name)
    if key in pool:
        return pool[key]
    alias = aliases.get(key)
    if alias and alias in pool:
        return pool[alias]
    return None


def merge_comp(
    comp, regs, ents, source_cid, target_cids, aliases, teams, report, label
):
    """Put every club of source_cid into its place in target_cids, then remove source_cid."""
    src = [
        (e["team"], teams.get(e["team"], {}).get("name", ""))
        for _, e in entries_of(ents, source_cid)
    ]
    if not src:
        print("  %-24s source %d already merged, skipped" % (label, source_cid))
        return []
    targets = {}
    for cid in target_cids:
        for off, e in entries_of(ents, cid):
            targets.setdefault(
                norm(teams.get(e["team"], {}).get("name", "")), []
            ).append((cid, off, e["team"]))
    # one club per name is the normal case; when two target rows share a name, take the first
    targets = {k: v[0] for k, v in targets.items()}
    pairs, missing = [], []
    used = set()
    for tid, name in src:
        hit = map_club(name, targets, aliases)
        if hit is None or hit[2] in used:
            missing.append((tid, name))
            continue
        cid, off, old = hit
        used.add(old)
        pairs.append((cid, off, old, tid, name))
    if missing:
        raise SystemExit(
            "%s: %d club(s) of %d have no place in the groups: %s"
            % (label, len(missing), len(src), missing[:8])
        )
    for cid, off, old, new, name in pairs:
        set_entry_team(ents, off, new)
    # take the old record out of every other competition, unless the same competition already
    # has the new id (then the old row stays as a second record of the same club)
    old_to_new = {old: new for _cid, _off, old, new, _name in pairs}
    changed = skipped = 0
    for off in range(0, len(ents), E):
        e = pesdb.entry_rows(ents[off : off + E])[0]
        if e["team"] not in old_to_new or e["comp"] == source_cid:
            continue
        new = old_to_new[e["team"]]
        if e["comp"] in target_cids:
            continue
        others = {x["team"] for o2, x in entries_of(ents, e["comp"]) if o2 != off}
        if new in others:
            skipped += 1
            continue
        set_entry_team(ents, off, new)
        changed += 1
    zero_entries(ents, source_cid)
    zero_regs(regs, source_cid)
    zero_comp(comp, source_cid)
    report.append(
        {
            "what": label,
            "source": source_cid,
            "clubs": len(pairs),
            "replaced_elsewhere": changed,
            "left_as_second_record": skipped,
        }
    )
    return pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = args.world
    db = os.path.join(world, "common", "etc", "pesdb")
    wf = os.path.join(world, "fl26world.txt")
    ch, comp = load(db, "Competition")
    rh, regs = load(db, "CompetitionRegulation")
    eh, ents = load(db, "CompetitionEntry")
    ih, teams_raw = load(db, "Team")
    teams = pesdb.team_rows(teams_raw)
    with open(wf, "r", encoding="utf-8-sig", newline="") as f:
        text = f.read()
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    report = {"merge": [], "rows": [], "moved": [], "slots": {}}

    print("== merge ==")
    merge_comp(
        comp,
        regs,
        ents,
        SERIE_D_CID,
        SERIE_D_GROUPS,
        SERIE_D_ALIASES,
        teams,
        report["merge"],
        "Brasileirao Serie D",
    )
    merge_comp(
        comp,
        regs,
        ents,
        PRIMERA_C_CID,
        PRIMERA_C_GROUPS,
        {},
        teams,
        report["merge"],
        "Colombia Primera C",
    )
    merge_comp(
        comp,
        regs,
        ents,
        ARGENTINA_C_CID,
        ARGENTINA_GROUPS,
        ARGENTINA_ALIASES,
        teams,
        report["merge"],
        "Argentina Primera C",
    )
    for m in report["merge"]:
        print(
            "  %-24s source %d: %d clubs placed, %d other entries, %d left as a second record"
            % (
                m["what"],
                m["source"],
                m["clubs"],
                m["replaced_elsewhere"],
                m["left_as_second_record"],
            )
        )

    cid_free = free_cids(comp, 2600)
    rid_free = free_rids(regs, 61000)
    slot_free = free_slots(lines)
    ci = ri = si = 0

    def next_ids():
        nonlocal ci, ri, si
        c, r, s = cid_free[ci], rid_free[ri], slot_free[si]
        ci += 1
        ri += 1
        si += 1
        return c, r, s

    print("== Oceania ==")
    oceania = [
        (e["team"], teams.get(e["team"], {}).get("name", ""))
        for _, e in entries_of(ents, OCEANIA_CID)
    ]
    oceania_rows = []
    for tid, name in oceania:
        t = teams.get(tid, {})
        raw = t.get("raw") or b""
        flag = (int.from_bytes(raw[0x46:0x48], "little") >> 2) & 0x1FF if raw else 0
        c, r, s = next_ids()
        M.add_league(
            comp,
            regs,
            ents,
            c,
            r,
            M.enc_region(253),
            name,
            "FL_OC%d" % c,
            [tid],
            quiet=True,
            tier=1,
        )
        lines.append(make_line(r, c, 253, flag, s, 1, name, 1))
        oceania_rows.append((s, flag, name))
        print("  %-20s team %-6d flag %-4d slot %d cid %d" % (name, tid, flag, s, c))
    zero_entries(ents, OCEANIA_CID)
    zero_regs(regs, OCEANIA_CID)
    zero_comp(comp, OCEANIA_CID)
    report["rows"].append(
        {"what": "Oceania", "rows": len(oceania_rows), "source": OCEANIA_CID}
    )

    print("== Classics ==")
    classics_rows = []
    for cid, level in zip(CLASSICS_CIDS, CLASSICS_LEVELS):
        ids = [e["team"] for _, e in entries_of(ents, cid)]
        if not ids:
            raise SystemExit("Classics: competition %d has no entries" % cid)
        chunks = [ids[i : i + MAX_ROW] for i in range(0, len(ids), MAX_ROW)]
        for k, chunk in enumerate(chunks, 1):
            name = "%s %d/%d" % (level, k, len(chunks))
            c, r, s = next_ids()
            M.add_league(
                comp,
                regs,
                ents,
                c,
                r,
                M.enc_region(REGION_CLASSICS),
                name,
                "FL_CX%d" % c,
                chunk,
                quiet=True,
                tier=CLASSICS_TIER[level],
            )
            lines.append(
                make_line(
                    r,
                    c,
                    REGION_CLASSICS,
                    208,
                    s,
                    CLASSICS_TIER[level],
                    name,
                    len(chunk),
                )
            )
            classics_rows.append((s, name, len(chunk)))
            print("  %-24s slot %d cid %d %d clubs" % (name, s, c, len(chunk)))
        zero_entries(ents, cid)
        zero_regs(regs, cid)
        zero_comp(comp, cid)
    report["rows"].append({"what": "Classics", "rows": len(classics_rows)})

    print("== No-FIFA ==")
    nofifa_leagues = {907, 908, 909, 910, 911, 912, 913, 914, 915, 916}
    moved = 0
    for line in lines:
        if not line.startswith("league "):
            continue
        m = re.search(r"\bslot=(\d+)", line)
        if not m or int(m.group(1)) not in nofifa_leagues:
            continue
        moved += 1
        print(
            "  %-40s slot %s" % (re.search(r"\bname=(.*)$", line).group(1), m.group(1))
        )
    report["moved"].append(
        {"from": GROUP_NOFIFA, "to": GROUP_CLUBS_NOFIFA, "leagues": moved}
    )

    print("== world file ==")
    remove_cids = {
        SERIE_D_CID,
        PRIMERA_C_CID,
        ARGENTINA_C_CID,
        OCEANIA_CID,
        *CLASSICS_CIDS,
    }
    removed_slots = set()
    for l in lines:
        if l.startswith("league ") and line_cid(l) in remove_cids:
            m = re.search(r"\bslot=(\d+)", l)
            if m:
                removed_slots.add(int(m.group(1)))
    removed_slots |= {1820, 1821, 1822, 1890}
    lines = [
        l for l in lines if not (l.startswith("league ") and line_cid(l) in remove_cids)
    ]
    conf_i = next((i for i, l in enumerate(lines) if l.startswith("confgroups ")), None)
    if conf_i is None:
        raise SystemExit("no confgroups line")
    conf = lines[conf_i]
    slots = [(s, g) for s, g in conf_pairs(conf, "slots") if s not in removed_slots]
    slots += [(s, GROUP_CLASSICS) for s, _n, _c in classics_rows]
    slots += [(s, GROUP_OCEANIA) for s, _f, _n in oceania_rows]
    slots = [(s, GROUP_CLUBS_NOFIFA if s in nofifa_leagues else g) for s, g in slots]
    conf = conf_set(conf, "slots", slots)
    countries = [
        (s, c) for s, c in conf_pairs(conf, "countries") if s not in removed_slots
    ]
    countries += [(s, f) for s, f, _n in oceania_rows]
    conf = conf_set(conf, "countries", countries)
    lines[conf_i] = conf
    if not args.apply:
        print(
            "dry run: would write %d competitions, %d rows, %d moved; slots %s"
            % (
                len(classics_rows) + len(oceania_rows),
                len(report["rows"]),
                moved,
                [s for s, _ in slots if s >= 1820][:20],
            )
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(world), "fix-world-" + stamp)
    os.makedirs(backup, exist_ok=True)
    for name in (
        "Competition",
        "CompetitionRegulation",
        "CompetitionEntry",
        "Team",
        "PlayerAssignment",
    ):
        src = os.path.join(db, name + ".bin")
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(backup, name + ".bin"))
    shutil.copy2(wf, os.path.join(backup, "fl26world.txt"))
    ents = bytearray(
        b"".join(
            ents[o : o + E]
            for o in range(0, len(ents), E)
            if struct.unpack_from("<I", ents, o)[0] != 0xFFFFFFFF
        )
    )
    write(db, "Competition", ch, comp)
    write(db, "CompetitionRegulation", rh, regs)
    write(db, "CompetitionEntry", eh, ents)
    open(wf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    report["backup"] = backup
    report_path = os.path.join(HERE, "..", "out", "fix-world-report.json")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    json.dump(
        report, open(report_path, "w", encoding="utf-8"), indent=2, ensure_ascii=False
    )
    print("written; backup", backup)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
