"""Flatten the FL27 selection menus and move the new Classics into their own group.

    python menu_layout_flat.py --world <world> [--apply]

What it does:
  * clears the classic nibble of the 242 teams we created, so they leave the game's
    own Classic Teams pool; the 11 native classics stay there;
  * rebuilds the Classics group: 3 rows of Classic Clubs, one row per Classic Nation
    (102 rows, no country submenus) and one Brands row with the 40 new brands (the 11
    native brands stay in the native pool);
  * splits the 14-team No-FIFA list and the 42-team CONIFA list into one row per
    nation, so both groups are flat lists;
  * removes the country level from Selecciones Sub, so its 853 teams are one list;
  * writes the countries' Spanish names into confnames and renames the youth teams
    to "<country> Sub-15/17/20/23".
"""

import argparse
import collections
import json
import os
import re
import shutil
import struct
import sys
import time
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M
import pesdb

M.CID_WIDE = True
C, R, E = M.COMP, M.REG, M.ENT
REGION = 222
GROUP_CLASSICS = 12
GROUP_NOFIFA = 7
GROUP_CONIFA = 8
GROUP_YOUTH = 10
CLASSIC_CIDS = list(range(2611, 2619))
NOFIFA_CID = 4001
CONIFA_CID = 4002
CONN = ("de", "del", "la", "las", "los", "y", "e", "en", "el", "da", "do", "dos", "das")


def norm(s):
    s = (
        unicodedata.normalize("NFKD", str(s or ""))
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return "".join(c for c in s if c.isalnum())


def title_es(s):
    words = []
    for i, w in enumerate(str(s or "").lower().split()):
        words.append(w if (i and w in CONN) else (w[:1].upper() + w[1:]))
    return " ".join(words)


def load(db, name):
    data = open(os.path.join(db, name + ".bin"), "rb").read()
    return data[:3], bytearray(pesdb.wesys_unpack(data))


def write(db, name, header, raw):
    open(os.path.join(db, name + ".bin"), "wb").write(
        pesdb.wesys_pack(bytes(raw), header)
    )


def entries_of(ents, cid):
    out = []
    for o in range(0, len(ents), E):
        rec = pesdb.entry_rows(ents[o : o + E])[0]
        if rec["comp"] == cid:
            out.append((o, rec))
    out.sort(key=lambda x: x[1]["slot"])
    return out


def zero_entries(ents, cid):
    for o, rec in entries_of(ents, cid):
        ents[o : o + E] = struct.pack("<III", 0xFFFFFFFF, rec["rowid"], 0)


def zero_regs(regs, cid):
    for o in range(0, len(regs), R):
        if M.reg_cid(regs, o) == cid:
            regs[o : o + R] = bytes(R)


def zero_comp(comp, cid):
    for o in range(0, len(comp), C):
        if M.comp_cid(comp, o) == cid:
            comp[o : o + C] = bytes(C)
            return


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


def make_line(rid, cid, slot, group_country, tier, name, clubs):
    return (
        "league %d cid=%d region=%d country=%d conf=0 slot=%d tier=%d promote=0 demote=0 "
        "clubs=%d legs=1 kickoff=166 name=%s"
        % (rid, cid, REGION, group_country, slot, tier, clubs, name)
    )


def country_names(db):
    """flag id -> (Spanish, English) from Country.bin."""
    raw = pesdb.wesys_unpack(open(os.path.join(db, "Country.bin"), "rb").read())
    out = {}
    for o in range(0, len(raw), 1420):
        row = raw[o : o + 1420]
        flag = (int.from_bytes(row[:4], "little") >> 10) & 0x1FF
        cols = [
            pesdb.cstr(row[148 + k * 70 : 148 + (k + 1) * 70]).strip()
            for k in range(18)
        ]
        es = title_es(cols[0]) if cols[0] else ""
        en = cols[2] if len(cols) > 2 and cols[2] else ""
        if es or en:
            out[flag] = (es or en, en or es)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--report", default="")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    db = os.path.join(args.world, "common", "etc", "pesdb")
    wf = os.path.join(args.world, "fl26world.txt")
    th, team = load(db, "Team")
    ch, comp = load(db, "Competition")
    rh, regs = load(db, "CompetitionRegulation")
    eh, ents = load(db, "CompetitionEntry")
    text = open(wf, encoding="utf-8-sig", newline="").read().replace("\r\n", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    teams = pesdb.team_rows(team)
    names = country_names(db)
    report = {"classic_nibble": 0, "rows": {}, "names": 0, "backs": []}

    # ---- 1. our classic teams leave the native Classic Teams pool -----------------
    made = []
    rep = os.path.join(HERE, "..", "out", "classics-final.json")
    if os.path.exists(rep):
        made = [int(m["id"]) for m in json.load(open(rep, encoding="utf-8"))["made"]]
    if not made:
        made = [t for t in teams if t >= 81534]
    for o in range(0, len(team), 1532):
        tid = struct.unpack_from("<I", team, o + 8)[0]
        if tid in made and (team[o + 0x4F] >> 4) & 0x0F == 1:
            team[o + 0x4F] &= 0x0F
            report["classic_nibble"] += 1
    print("classic teams removed from the native pool:", report["classic_nibble"])

    # ---- 2. collect the current Classics rows, then remove them --------------------
    old_lines = {}
    for line in lines:
        if line.startswith("league "):
            cid = int(re.search(r"\bcid=(\d+)", line).group(1))
            if cid in CLASSIC_CIDS:
                old_lines[cid] = line
    levels = {"Classic Clubs": [], "Classic Nations": [], "Brands": []}
    for cid in CLASSIC_CIDS:
        level = (
            "Classic Clubs"
            if cid <= 2613
            else "Classic Nations"
            if cid <= 2616
            else "Brands"
        )
        for _o, rec in entries_of(ents, cid):
            levels[level].append(rec["team"])
    levels["Brands"] = [
        t
        for t in levels["Brands"]
        if t not in (900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910)
    ]
    print("classics:", {k: len(v) for k, v in levels.items()})
    for cid in CLASSIC_CIDS:
        zero_entries(ents, cid)
        zero_regs(regs, cid)
        zero_comp(comp, cid)
    removed_slots = {1834, 1835, 1836, 1837, 1838, 1839, 1840, 1841}
    lines = [
        l
        for l in lines
        if not (l.startswith("league ") and line_cid(l) in CLASSIC_CIDS)
    ]

    # ---- 3. the 14 No-FIFA and 42 CONIFA lists become one row per nation ---------
    split = {}
    for cid, group in ((NOFIFA_CID, GROUP_NOFIFA), (CONIFA_CID, GROUP_CONIFA)):
        rows = [
            (rec["team"], teams.get(rec["team"], {}).get("name", ""))
            for _o, rec in entries_of(ents, cid)
        ]
        split[group] = rows
        zero_entries(ents, cid)
        zero_regs(regs, cid)
        zero_comp(comp, cid)
        for line in lines:
            if line.startswith("league ") and line_cid(line) == cid:
                m = re.search(r"\bslot=(\d+)", line)
                if m:
                    removed_slots.add(int(m.group(1)))
        lines = [
            l for l in lines if not (l.startswith("league ") and line_cid(l) == cid)
        ]
    print("split lists:", {k: len(v) for k, v in split.items()})

    # ---- 4. the youth group loses its country level and gets Spanish names --------
    conf_i = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[conf_i]
    slots = conf_pairs(conf, "slots")
    countries = conf_pairs(conf, "countries")
    youth_slots = {s for s, g in slots if g == GROUP_YOUTH}
    countries = [(s, c) for s, c in countries if s not in youth_slots]
    renamed = 0
    for i, line in enumerate(lines):
        if not line.startswith("league "):
            continue
        m = re.search(r"\bcid=(\d+)\b.*\bcountry=(\d+)\b.*\bname=(.*)$", line)
        if not m:
            continue
        cid, ctry, old = int(m.group(1)), int(m.group(2)), m.group(3)
        sm = re.search(r"\s+U(15|17|20|23)$", old)
        if not sm:
            continue
        es = names.get(ctry, (old.rsplit(" ", 1)[0], ""))[0]
        new = "%s Sub-%s" % (es, sm.group(1))
        lines[i] = line[: m.start(3)] + new
        for o in range(0, len(regs), R):
            if M.reg_cid(regs, o) == cid:
                M.put_names(regs, o, new)
                break
        for _o, rec in entries_of(ents, cid):
            o = None
            for k in range(0, len(team), 1532):
                if struct.unpack_from("<I", team, k + 8)[0] == rec["team"]:
                    o = k
                    break
            if o is not None:
                b = new.encode("utf-8")[:0x45]
                team[o + 0x170 : o + 0x170 + 0x46] = b + bytes(0x46 - len(b))
        renamed += 1
    report["names"] = renamed
    print("youth rows renamed and flattened:", renamed)

    # ---- 5. add the new rows ------------------------------------------------------
    used = set()
    for line in lines:
        m = re.search(r"\bslot=(\d+)", line)
        if m:
            used.add(int(m.group(1)))
    used |= {s for s, _g in slots}
    free = [s for s in range(1842, 2048) if s not in used]
    cid = 2700
    rid = 62000
    used_cid = {M.comp_cid(comp, o) for o in range(0, len(comp), C)}
    used_rid = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), R)
    }
    idx = 0

    def next_ids():
        nonlocal cid, rid, idx
        while cid in used_cid:
            cid += 1
        while rid in used_rid:
            rid += 1
        s = free[idx]
        idx += 1
        c, r = cid, rid
        used_cid.add(c)
        used_rid.add(r)
        cid += 1
        rid += 1
        return c, r, s

    new_slots = {GROUP_CLASSICS: [], GROUP_NOFIFA: [], GROUP_CONIFA: []}

    def add_row(group, name, team_ids, tier, country=208):
        c, r, s = next_ids()
        M.add_league(
            comp,
            regs,
            ents,
            c,
            r,
            M.enc_region(REGION),
            name,
            "FL_MX%d" % c,
            team_ids,
            quiet=True,
            tier=tier,
        )
        lines.append(make_line(r, c, s, country, tier, name, len(team_ids)))
        new_slots[group].append((s, country))
        return s

    # clubs: keep the three grouping rows
    clubs = levels["Classic Clubs"]
    chunks = [clubs[i : i + 48] for i in range(0, len(clubs), 48)]
    for k, chunk in enumerate(chunks, 1):
        add_row(GROUP_CLASSICS, "Classic Clubs %d/%d" % (k, len(chunks)), chunk, 1)
    # nations: one row each, no submenus
    for tid in levels["Classic Nations"]:
        nm = teams.get(tid, {}).get("name", "Nation").replace(" Classics", "")
        add_row(GROUP_CLASSICS, nm, [tid], 2)
    # brands: the 40 new ones in one row
    add_row(GROUP_CLASSICS, "Brands", levels["Brands"], 3)
    # No-FIFA and CONIFA: one row per nation
    for group, rows in split.items():
        for tid, nm in rows:
            raw = teams.get(tid, {}).get("raw") or b""
            flag = (
                (int.from_bytes(raw[0x46:0x48], "little") >> 2) & 0x1FF if raw else 208
            )
            add_row(group, nm, [tid], 1, flag)

    # ---- 6. confnames in Spanish for the real countries --------------------------
    m = re.search(r"^confnames (.*)$", "\n".join(lines), re.M)
    have = {}
    if m:
        for part in m.group(1).split("|"):
            if ":" in part:
                k, v = part.split(":", 1)
                if k.strip().isdigit():
                    have[int(k)] = v
    for flag, (es, en) in names.items():
        if 1 <= flag <= 255:
            have[flag] = "%s/%s" % (es, en)
    val = "|".join("%d:%s" % (k, have[k]) for k in sorted(have))
    if m:
        lines = [
            l if not l.startswith("confnames ") else "confnames " + val for l in lines
        ]
    else:
        lines.append("confnames " + val)

    # ---- 7. group mappings -------------------------------------------------------
    slots = [(s, g) for s, g in slots if s not in removed_slots]
    slots += [(s, GROUP_CLASSICS) for s, _c in new_slots[GROUP_CLASSICS]]
    slots += [(s, GROUP_NOFIFA) for s, _c in new_slots[GROUP_NOFIFA]]
    slots += [(s, GROUP_CONIFA) for s, _c in new_slots[GROUP_CONIFA]]
    conf = conf_set(conf, "slots", slots)
    countries += [(s, c) for g in (GROUP_NOFIFA, GROUP_CONIFA) for s, c in new_slots[g]]
    countries = [(s, c) for s, c in countries if s not in removed_slots]
    conf = conf_set(conf, "countries", countries)
    lines[conf_i] = conf

    print(
        "new slots: classics",
        len(new_slots[GROUP_CLASSICS]),
        "no-fifa",
        len(new_slots[GROUP_NOFIFA]),
        "conifa",
        len(new_slots[GROUP_CONIFA]),
        "free left",
        len(free) - idx,
    )
    if not args.apply:
        print("dry run: nothing written")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(args.world), "menu-flat-" + stamp)
    os.makedirs(backup, exist_ok=True)
    for name in ("Team", "Competition", "CompetitionRegulation", "CompetitionEntry"):
        shutil.copy2(
            os.path.join(db, name + ".bin"), os.path.join(backup, name + ".bin")
        )
    shutil.copy2(wf, os.path.join(backup, "fl26world.txt"))
    ents = bytearray(
        b"".join(
            ents[o : o + E]
            for o in range(0, len(ents), E)
            if struct.unpack_from("<I", ents, o)[0] != 0xFFFFFFFF
        )
    )
    write(db, "Team", th, team)
    write(db, "Competition", ch, comp)
    write(db, "CompetitionRegulation", rh, regs)
    write(db, "CompetitionEntry", eh, ents)
    open(wf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    shutil.copy2(
        wf,
        os.path.join(
            os.path.dirname(os.path.dirname(args.world)), "modules", "fl26world.txt"
        ),
    )
    report["backup"] = backup
    if args.report:
        json.dump(
            report,
            open(args.report, "w", encoding="utf-8"),
            indent=2,
            ensure_ascii=False,
        )
    print("written; backup", backup)


def line_cid(line):
    m = re.search(r"\bcid=(\d+)", line)
    return int(m.group(1)) if m else None


if __name__ == "__main__":
    main()
