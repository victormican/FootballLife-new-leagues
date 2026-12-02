"""Regroup the flat selection rows into rows of at most 48 teams.

    python regroup_selection_rows.py --world <world> [--apply]

The flat layout made one competition per nation (102 + 14 + 42).  That is slow to
load and a country row then lists one club.  This collects those teams and writes
them back as grouped rows: Classic Clubs 48+48+4, Classic Nations 34+34+34, Brands
40, No-FIFA 14, CONIFA 42.  Every row stays under the 48-entry list limit.
"""

import argparse
import os
import re
import shutil
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M
import pesdb

M.CID_WIDE = True
C, R, E = M.COMP, M.REG, M.ENT
REGION = 222
FLAT = range(2700, 2862)
GROUPS = {12: 12, 7: 7, 8: 8}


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


def zero(comp, regs, ents, cid):
    for o, rec in entries_of(ents, cid):
        ents[o : o + E] = struct.pack("<III", 0xFFFFFFFF, rec["rowid"], 0)
    for o in range(0, len(regs), R):
        if M.reg_cid(regs, o) == cid:
            regs[o : o + R] = bytes(R)
    for o in range(0, len(comp), C):
        if M.comp_cid(comp, o) == cid:
            comp[o : o + C] = bytes(C)
            break


def set_tier0(regs, cid):
    for o in range(0, len(regs), R):
        if M.reg_cid(regs, o) == cid:
            v = int.from_bytes(regs[o + M.R_TIER : o + M.R_TIER + 4], "little")
            v = (v & ~(M.TIER_MASK << M.TIER_SHIFT)) | (0 << M.TIER_SHIFT)
            regs[o + M.R_TIER : o + M.R_TIER + 4] = v.to_bytes(4, "little")
            return


def conf_pairs(conf, key):
    m = re.search(r"\b%s=([^ ]*)" % key, conf)
    return (
        [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", m.group(1))]
        if m
        else []
    )


def conf_set(conf, key, pairs):
    m = re.search(r"\b%s=([^ ]*)" % key, conf)
    val = ",".join("%d:%d" % p for p in sorted(pairs))
    if not m:
        return conf + " " + key + "=" + val
    return conf[: m.start(1)] + val + conf[m.end(1) :]


def line_cid(line):
    m = re.search(r"\bcid=(\d+)", line)
    return int(m.group(1)) if m else None


def make_line(rid, cid, slot, tier, name, clubs):
    return (
        "league %d cid=%d region=%d country=208 conf=0 slot=%d tier=%d promote=0 demote=0 "
        "clubs=%d legs=1 kickoff=166 name=%s"
        % (rid, cid, REGION, slot, tier, clubs, name)
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    db = os.path.join(args.world, "common", "etc", "pesdb")
    wf = os.path.join(args.world, "fl26world.txt")
    ch, comp = load(db, "Competition")
    rh, regs = load(db, "CompetitionRegulation")
    eh, ents = load(db, "CompetitionEntry")
    text = open(wf, encoding="utf-8-sig", newline="").read().replace("\r\n", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    teams = pesdb.team_rows(load(db, "Team")[1])
    buckets = {"clubs": [], "nations": [], "brands": [], "nofifa": [], "conifa": []}
    for cid in FLAT:
        ids = [rec["team"] for _o, rec in entries_of(ents, cid)]
        if not ids:
            continue
        if cid <= 2702:
            buckets["clubs"] += ids
        elif cid <= 2804:
            buckets["nations"] += ids
        elif cid == 2805:
            buckets["brands"] += ids
        elif cid <= 2819:
            buckets["nofifa"] += ids
        else:
            buckets["conifa"] += ids
    print("collected", {k: len(v) for k, v in buckets.items()})
    for key, want in (
        ("clubs", 100),
        ("nations", 102),
        ("brands", 40),
        ("nofifa", 14),
        ("conifa", 42),
    ):
        if len(buckets[key]) != want:
            raise SystemExit(
                "%s: %d teams, expected %d" % (key, len(buckets[key]), want)
            )
    # remove the flat rows and their world lines
    removed_slots = set()
    for cid in FLAT:
        zero(comp, regs, ents, cid)
    keep = []
    for line in lines:
        if line.startswith("league ") and line_cid(line) in FLAT:
            m = re.search(r"\bslot=(\d+)", line)
            if m:
                removed_slots.add(int(m.group(1)))
            continue
        keep.append(line)
    lines = keep
    conf_i = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[conf_i]
    slots = [(s, g) for s, g in conf_pairs(conf, "slots") if s not in removed_slots]
    countries = [
        (s, c) for s, c in conf_pairs(conf, "countries") if s not in removed_slots
    ]
    used = set()
    for line in lines:
        m = re.search(r"\bslot=(\d+)", line)
        if m:
            used.add(int(m.group(1)))
    used |= {s for s, _g in slots}
    free = [s for s in range(1842, 2048) if s not in used]
    cid = 2900
    rid = 63000
    used_cid = {M.comp_cid(comp, o) for o in range(0, len(comp), C)}
    used_rid = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), R)
    }
    idx = 0
    new_rows = []

    def add(group, name, ids):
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
        M.add_league(
            comp,
            regs,
            ents,
            c,
            r,
            M.enc_region(REGION),
            name,
            "FL_RG%d" % c,
            ids,
            quiet=True,
            tier=1,
        )
        set_tier0(regs, c)
        lines.append(make_line(r, c, s, 0, name, len(ids)))
        new_rows.append((group, s))
        return s

    def chunks(ids, n):
        return [ids[i : i + n] for i in range(0, len(ids), n)]

    for k, chunk in enumerate(chunks(buckets["clubs"], 48), 1):
        add(12, "Classic Clubs %d/%d" % (k, (len(buckets["clubs"]) + 47) // 48), chunk)
    for k, chunk in enumerate(chunks(buckets["nations"], 34), 1):
        add(12, "Selecciones %d/%d" % (k, (len(buckets["nations"]) + 33) // 34), chunk)
    add(12, "Brands", buckets["brands"])
    add(7, "No-FIFA", buckets["nofifa"])
    add(8, "CONIFA", buckets["conifa"])
    slots += [(s, g) for g, s in new_rows]
    conf = conf_set(conf, "slots", slots)
    conf = conf_set(conf, "countries", countries)
    lines[conf_i] = conf
    print("new rows", len(new_rows), "free left", len(free) - idx)
    for g, s in new_rows:
        print("  group", g, "slot", s)
    if not args.apply:
        print("dry run: nothing written")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(args.world), "regroup-" + stamp)
    os.makedirs(backup, exist_ok=True)
    for name in ("Competition", "CompetitionRegulation", "CompetitionEntry"):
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
    print("written; backup", backup)


if __name__ == "__main__":
    main()
