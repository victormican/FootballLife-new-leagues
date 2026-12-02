"""Split Monaco and Wallis and Futuna out of the 14-team No-FIFA row.

python split_nofifa_two.py --world <world> [--apply]
"""

import argparse, os, re, shutil, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M, pesdb

M.CID_WIDE = True
C, R, E = M.COMP, M.REG, M.ENT
SOURCE = 2907
MOVE = {6132: ("Mónaco", 250), 80586: ("Wallis y Futuna", 248)}
NEW_IDS = {6132: (466, 250), 80586: (467, 248)}


def load(db, n):
    d = open(os.path.join(db, n + ".bin"), "rb").read()
    return d[:3], bytearray(pesdb.wesys_unpack(d))


def write(db, n, h, b):
    open(os.path.join(db, n + ".bin"), "wb").write(pesdb.wesys_pack(bytes(b), h))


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
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    world, db = a.world, os.path.join(a.world, "common", "etc", "pesdb")
    wf = os.path.join(world, "fl26world.txt")
    th, team = load(db, "Team")
    ch, comp = load(db, "Competition")
    rh, regs = load(db, "CompetitionRegulation")
    eh, ents = load(db, "CompetitionEntry")
    text = open(wf, encoding="utf-8-sig", newline="").read().replace("\r\n", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[ci]
    slots = pairs(conf, "slots")
    countries = pairs(conf, "countries")
    cm = next((i for i, l in enumerate(lines) if l.startswith("confnames ")), None)
    have = {}
    if cm is not None:
        for part in lines[cm][len("confnames ") :].split("|"):
            if ":" in part:
                k, v = part.split(":", 1)
                if k.strip().isdigit():
                    have[int(k)] = v
    used_slots = {s for s, _g in slots}
    for l in lines:
        m = re.search(r"\bslot=(\d+)", l)
        if m:
            used_slots.add(int(m.group(1)))
    free = [s for s in range(1900, 2048) if s not in used_slots][:2]
    cid = 3000
    while any(M.comp_cid(comp, o) == cid for o in range(0, len(comp), C)):
        cid += 1
    rid = 64000
    while any(
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == rid
        for o in range(0, len(regs), R)
    ):
        rid += 1
    # remove the two entries from the 14-team row
    kept = bytearray()
    for o in range(0, len(ents), E):
        rec = pesdb.entry_rows(ents[o : o + E])[0]
        if rec["comp"] == SOURCE and rec["team"] in MOVE:
            continue
        kept += ents[o : o + E]
    ents = kept
    # the row now has 12
    for o in range(0, len(regs), R):
        if M.reg_cid(regs, o) == SOURCE:
            v = regs[o + M.R_TEAMS]
            regs[o + M.R_TEAMS] = (v & 0xC0) | 12
            break
    for i, l in enumerate(lines):
        if l.startswith("league ") and re.search(r"\bcid=2907\b", l):
            lines[i] = re.sub(r"\bclubs=14\b", "clubs=12", l)
            break
    # create the two one-team rows
    for tid, (name, real) in MOVE.items():
        new_country, _ = NEW_IDS[tid]
        M.add_league(
            comp,
            regs,
            ents,
            cid,
            rid,
            M.enc_region(222),
            name,
            "FL_NF%d" % cid,
            [tid],
            quiet=True,
            tier=1,
        )
        for o in range(0, len(regs), R):
            if M.reg_cid(regs, o) == cid:
                v = int.from_bytes(regs[o + M.R_TIER : o + M.R_TIER + 4], "little")
                v = v & ~(M.TIER_MASK << M.TIER_SHIFT)
                regs[o + M.R_TIER : o + M.R_TIER + 4] = v.to_bytes(4, "little")
                break
        slot = free.pop(0)
        lines.append(
            "league %d cid=%d region=222 country=%d conf=0 slot=%d tier=0 promote=0 demote=0 "
            "clubs=1 legs=1 kickoff=166 name=%s" % (rid, cid, new_country, slot, name)
        )
        slots.append((slot, 7))
        countries.append((slot, new_country))
        have[new_country] = "%s/%s" % (name, name)
        # team name in Spanish
        for o in range(0, len(team), 1532):
            if struct.unpack_from("<I", team, o + 8)[0] == tid:
                b = name.encode("utf-8")[:0x45]
                team[o + 0x170 : o + 0x170 + 0x46] = b + bytes(0x46 - len(b))
                break
        cid += 1
        rid += 1
    conf = setp(conf, "slots", slots)
    conf = setp(conf, "countries", countries)
    lines[ci] = conf
    if cm is not None:
        lines[cm] = "confnames " + "|".join(
            "%d:%s" % (k, have[k]) for k in sorted(have)
        )
    print("new rows", [(n, s) for n, s in zip(MOVE.values(), free)])
    if not a.apply:
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(world), "nofifa-split-" + stamp)
    os.makedirs(backup, exist_ok=True)
    for n in ("Team", "Competition", "CompetitionRegulation", "CompetitionEntry"):
        shutil.copy2(os.path.join(db, n + ".bin"), os.path.join(backup, n + ".bin"))
    shutil.copy2(wf, os.path.join(backup, "fl26world.txt"))
    flagdir = os.path.join(world, "common", "render", "symbol", "flag")
    for tid, (name, real) in MOVE.items():
        new_country = NEW_IDS[tid][0]
        for suf in ("", "_l", "_ll"):
            src = os.path.join(flagdir, "flag_%03d%s.png" % (real, suf))
            if os.path.exists(src):
                shutil.copy2(
                    src, os.path.join(flagdir, "flag_%03d%s.png" % (new_country, suf))
                )
    write(db, "Team", th, team)
    write(db, "Competition", ch, comp)
    write(db, "CompetitionRegulation", rh, regs)
    write(db, "CompetitionEntry", eh, ents)
    open(wf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    shutil.copy2(
        wf,
        os.path.join(
            os.path.dirname(os.path.dirname(world)), "modules", "fl26world.txt"
        ),
    )
    print("written", backup)


if __name__ == "__main__":
    main()
