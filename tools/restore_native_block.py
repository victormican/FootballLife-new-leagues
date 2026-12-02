"""Restore the game's native block (competitions 1..255) from a GigaPack reference.

    python restore_native_block.py --world <world> --base <reference pesdb> [--apply]

Dry run by default.  It copies the reference Competition and CompetitionRegulation
rows, maps every reference entry to the current Team.bin by name and replaces the
entries of the native competitions (1 and 24 are repurposed on purpose and stay).
The native slots/countries from the reference world are merged too.
"""

import argparse, collections, json, os, re, shutil, struct, sys, time, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M, pesdb

M.CID_WIDE = True
C, R, E = M.COMP, M.REG, M.ENT
KEEP = {1, 24}
REF_WORLD = os.path.join(HERE, "..", "out", "native-fix", "fl26world.txt")


def norm(s):
    s = (
        unicodedata.normalize("NFKD", str(s or ""))
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return "".join(c for c in s if c.isalnum())


ALIASES = {
    norm("Iran"): norm("IR Iran"),
    norm("Czech Republic"): norm("Czechia"),
    norm("Turkey"): norm("Türkiye"),
    norm("United States"): norm("USA"),
    norm("South Korea"): norm("Korea Republic"),
    norm("Congo DR"): norm("DR Congo"),
    norm("China"): norm("China PR"),
    norm("North Korea"): norm("Korea DPR"),
    norm("Ireland"): norm("Republic of Ireland"),
}


def load(db, n):
    d = open(os.path.join(db, n + ".bin"), "rb").read()
    return d[:3], bytearray(pesdb.wesys_unpack(d))


def write(db, n, h, b):
    open(os.path.join(db, n + ".bin"), "wb").write(pesdb.wesys_pack(bytes(b), h))


def names(raw):
    return {
        struct.unpack_from("<I", raw, o + 8)[0]: raw[o + 0x170 : o + 0x170 + 0x46]
        .split(b"\0")[0]
        .decode("utf-8", "replace")
        for o in range(0, len(raw), 1532)
    }


def pairs(conf, k):
    m = re.search(r"\b%s=([^ ]*)" % k, conf)
    return (
        [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", m.group(1))]
        if m
        else []
    )


def setp(conf, k, ps):
    m = re.search(r"\b%s=([^ ]*)" % k, conf)
    v = ",".join("%d:%d" % p for p in sorted(set(ps)))
    if not m:
        return conf + " " + k + "=" + v
    return conf[: m.start(1)] + v + conf[m.end(1) :]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    db, base = os.path.join(a.world, "common", "etc", "pesdb"), a.base
    ch, comp = load(db, "Competition")
    rh, regs = load(db, "CompetitionRegulation")
    eh, ents = load(db, "CompetitionEntry")
    th, team = load(db, "Team")
    bch, bcomp = load(base, "Competition")
    brh, bregs = load(base, "CompetitionRegulation")
    beh, bents = load(base, "CompetitionEntry")
    bth, bteam = load(base, "Team")
    cur_names, base_names = names(team), names(bteam)
    by_name = collections.defaultdict(list)
    for tid, nm in cur_names.items():
        by_name[norm(nm)].append(tid)
    # reference comps 1..255
    ref_comps = {}
    for o in range(0, len(bcomp), C):
        cid = M.comp_cid(bcomp, o)
        if 1 <= cid <= 255 and cid not in KEEP:
            ref_comps[cid] = bcomp[o : o + C]
    ref_regs = collections.defaultdict(list)
    for o in range(0, len(bregs), R):
        cid = M.reg_cid(bregs, o)
        if cid in ref_comps:
            ref_regs[cid].append(bytes(bregs[o : o + R]))
    ref_ents = collections.defaultdict(list)
    for e in pesdb.entry_rows(bents):
        if e["comp"] in ref_comps:
            ref_ents[e["comp"]].append(e)
    # map entries
    mapped, unmapped = {}, collections.Counter()
    for comp_id, rows in ref_ents.items():
        out = []
        for e in rows:
            nm = base_names.get(e["team"], "")
            key = norm(nm)
            key = ALIASES.get(key, key)
            hits = by_name.get(key, [])
            tid = (
                e["team"]
                if e["team"] in cur_names and norm(cur_names[e["team"]]) == key
                else None
            )
            if tid is None:
                tid = hits[0] if len(hits) == 1 else None
            if tid is None:
                unmapped[nm] += 1
                continue
            out.append((tid, e["slot"]))
        mapped[comp_id] = out
    print(
        "reference comps 1..255:",
        len(ref_comps),
        "entries:",
        sum(len(v) for v in ref_ents.values()),
    )
    print(
        "mapped entries:",
        sum(len(v) for v in mapped.values()),
        "unmapped:",
        sum(unmapped.values()),
    )
    print("unmapped sample:", unmapped.most_common(15))
    # reg id collisions
    cur_reg_ids = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little"): M.reg_cid(regs, o)
        for o in range(0, len(regs), R)
    }
    collisions = 0
    for comp_id, rows in ref_regs.items():
        for row in rows:
            rid = int.from_bytes(row[M.R_ID : M.R_ID + 2], "little")
            if rid in cur_reg_ids and cur_reg_ids[rid] != comp_id:
                collisions += 1
    print("reg id collisions:", collisions)
    if not a.apply:
        print("dry run: nothing written")
        return
    # backup
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(a.world), "native-block-" + stamp)
    os.makedirs(backup, exist_ok=True)
    for n in ("Competition", "CompetitionRegulation", "CompetitionEntry"):
        shutil.copy2(os.path.join(db, n + ".bin"), os.path.join(backup, n + ".bin"))
    wf = os.path.join(a.world, "fl26world.txt")
    shutil.copy2(wf, os.path.join(backup, "fl26world.txt"))
    # comps: replace existing row or append
    comp_by_id = {M.comp_cid(comp, o): o for o in range(0, len(comp), C)}
    for cid, row in ref_comps.items():
        if cid in comp_by_id:
            comp[comp_by_id[cid] : comp_by_id[cid] + C] = row
        else:
            comp += row
    # regs: remove current regs of the restored comps, append reference rows
    keep_regs = bytearray()
    for o in range(0, len(regs), R):
        cid = M.reg_cid(regs, o)
        if cid in ref_comps:
            continue
        keep_regs += regs[o : o + R]
    regs = keep_regs
    next_rid = (
        max(
            int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
            for o in range(0, len(regs), R)
        )
        + 1
    )
    reg_by_rid = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), R)
    }
    for comp_id, rows in ref_regs.items():
        for row in rows:
            rid = int.from_bytes(row[M.R_ID : M.R_ID + 2], "little")
            if rid in reg_by_rid:
                while next_rid in reg_by_rid:
                    next_rid += 1
                row = bytearray(row)
                row[M.R_ID : M.R_ID + 2] = next_rid.to_bytes(2, "little")
                rid = next_rid
                next_rid += 1
            regs += row
            reg_by_rid.add(rid)
    # entries: keep current for KEEP and our comps, replace the restored ones
    new_ents = bytearray()
    max_eid = max(struct.unpack_from("<I", ents, o)[0] for o in range(0, len(ents), E))
    for o in range(0, len(ents), E):
        rec = pesdb.entry_rows(ents[o : o + E])[0]
        if rec["comp"] in ref_comps:
            continue
        new_ents += ents[o : o + E]
    for comp_id, rows in mapped.items():
        for order, (tid, slot) in enumerate(sorted(rows, key=lambda x: x[1]), 1):
            max_eid += 1
            new_ents += pesdb.entry_pack(tid, max_eid, comp_id, order)
    ents = new_ents
    # world slots/countries for native slots
    ref_lines = open(REF_WORLD, encoding="utf-8", errors="replace").read().splitlines()
    ref_conf = next((l for l in ref_lines if l.startswith("confgroups ")), "")
    cur_text = open(wf, encoding="utf-8-sig", newline="").read().replace("\r\n", "\n")
    lines = cur_text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[ci]
    ref_slots = [(s, g) for s, g in pairs(ref_conf, "slots") if s < 362]
    ref_countries = [(s, c) for s, c in pairs(ref_conf, "countries") if s < 362]
    slots = [(s, g) for s, g in pairs(conf, "slots") if s >= 362] + ref_slots
    countries = [
        (s, c) for s, c in pairs(conf, "countries") if s >= 362
    ] + ref_countries
    conf = setp(conf, "slots", slots)
    conf = setp(conf, "countries", countries)
    lines[ci] = conf
    write(db, "Competition", ch, comp)
    write(db, "CompetitionRegulation", rh, regs)
    write(db, "CompetitionEntry", eh, ents)
    open(wf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    shutil.copy2(
        wf,
        os.path.join(
            os.path.dirname(os.path.dirname(a.world)), "modules", "fl26world.txt"
        ),
    )
    print("written", backup)


if __name__ == "__main__":
    main()
