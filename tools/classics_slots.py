"""Slots for the classic teams, grouped in three rows of the Classics group.

    python classics_slots.py --world <world root> --report out/classics-final.json

A slot is a Select Team row: one-club competitions are the rows the game builds, and nothing
else (no calendar, no fixtures).  There are 225 free slots below 2048; the 242 classic teams
fit by pairing the brands two to a row (the row then lists both clubs when it is opened).
The slots go in group 12 of fl26confgroups ("Classics") and in one of three countries of their
own, named Classic Clubs, Classic Nations and Brands: the group shows those three rows.
"""

import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M
import pesdb

M.CID_WIDE = True
REGION = 222
GROUP = 12
COUNTRIES = {"Classic Clubs": 401, "Classic Nations": 402, "Brands": 403}
TIER = {"Classic Clubs": 1, "Classic Nations": 2, "Brands": 3}
C, R, N = M.COMP, M.REG, M.ENT


def load(db, name):
    data = open(os.path.join(db, name + ".bin"), "rb").read()
    return data[:3], bytearray(pesdb.wesys_unpack(data))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()
    world = args.world
    db = os.path.join(world, "common", "etc", "pesdb")
    wf = os.path.join(world, "fl26world.txt")
    rep = json.load(open(args.report, encoding="utf-8"))
    made = rep["made"]

    ch, comp = load(db, "Competition")
    rh, regs = load(db, "CompetitionRegulation")
    eh, ents = load(db, "CompetitionEntry")
    lines = open(wf, encoding="utf-8").read().splitlines()

    used_cid = {M.comp_cid(comp, o) for o in range(0, len(comp), C)}
    used_rid = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), R)
    }
    used_slot = set()
    for line in lines:
        m = re.search(r"\bslot=(\d+)", line)
        if m:
            used_slot.add(int(m.group(1)))
    conf_i = next((i for i, l in enumerate(lines) if l.startswith("confgroups ")), None)
    if conf_i is None:
        raise SystemExit("no confgroups line")
    conf = lines[conf_i]
    m = re.search(r"\bslots=([^ ]*)", conf)
    used_slot |= {int(a) for a, _ in re.findall(r"(\d+):(\d+)", m.group(1))}
    free = [s for s in range(362, 2048) if s not in used_slot]
    if len(free) < 202:
        raise SystemExit("only %d free slots below 2048" % len(free))

    cid = 2400
    rid = 60000
    idx = 0

    def nxt():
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

    by_level = {}
    for m in made:
        by_level.setdefault(m["level"], []).append(m)
    groups = []
    for level in ("Classic Clubs", "Classic Nations", "Brands"):
        teams = by_level.get(level, [])
        if level == "Brands":
            slots_left = len(free) - len(groups)
            print(
                "brands",
                len(teams),
                "slots left",
                slots_left,
                "free",
                len(free),
                "idx",
                idx,
                flush=True,
            )
            if slots_left <= 0:
                raise SystemExit("no free slots for the brands")
            chunk = 2 if len(teams) > slots_left else 1
            for i in range(0, len(teams), chunk):
                groups.append((level, teams[i : i + chunk]))
        else:
            for t in teams:
                groups.append((level, [t]))

    pairs_slots, pairs_ctry = [], []
    for level, teams in groups:
        c, r, s = nxt()
        M.add_league(
            comp,
            regs,
            ents,
            c,
            r,
            M.enc_region(REGION),
            teams[0]["name"],
            "FL_CX%d" % c,
            [t["id"] for t in teams],
            quiet=True,
            tier=TIER[level],
        )
        lines.append(
            "league %d cid=%d region=%d country=%d conf=0 slot=%d tier=%d promote=0 demote=0 "
            "clubs=%d legs=1 kickoff=166 name=%s"
            % (
                r,
                c,
                REGION,
                COUNTRIES[level],
                s,
                TIER[level],
                len(teams),
                teams[0]["name"],
            )
        )
        pairs_slots.append((s, GROUP))
        pairs_ctry.append((s, COUNTRIES[level]))

    def merge(key, pairs):
        nonlocal conf
        mm = re.search(r"\b%s=([^ ]*)" % key, conf)
        if not mm:
            return
        old = [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", mm.group(1))]
        drop = {a for a, _ in pairs}
        keep = [(a, b) for a, b in old if a not in drop]
        val = ",".join("%d:%d" % p for p in sorted(keep + pairs))
        conf = conf[: mm.start(1)] + val + conf[mm.end(1) :]

    merge("slots", pairs_slots)
    merge("countries", pairs_ctry)
    add = ["%d:%s" % (c, nm) for nm, c in COUNTRIES.items()]
    for i, l in enumerate(lines):
        if l.startswith("confnames "):
            have = {int(x) for x in re.findall(r"(?:^|\|)(\d+):", l)}
            more = [x for x in add if int(x.split(":", 1)[0]) not in have]
            if more:
                lines[i] = l + "|" + "|".join(more)
            break
    lines[conf_i] = conf

    open(wf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    for name, hdr, raw in (
        ("Competition", ch, comp),
        ("CompetitionRegulation", rh, regs),
        ("CompetitionEntry", eh, ents),
    ):
        open(os.path.join(db, name + ".bin"), "wb").write(
            pesdb.wesys_pack(bytes(raw), hdr)
        )
    sizes = {}
    for level, teams in groups:
        sizes[level] = sizes.get(level, [0, 0])
        sizes[level][0] += 1
        sizes[level][1] += len(teams)
    print(
        "classics slots: %d rows, %d teams, group %d, slots %d..%d"
        % (
            len(groups),
            len(made),
            GROUP,
            min(p[0] for p in pairs_slots),
            max(p[0] for p in pairs_slots),
        ),
        flush=True,
    )
    print(sizes, flush=True)


if __name__ == "__main__":
    main()
