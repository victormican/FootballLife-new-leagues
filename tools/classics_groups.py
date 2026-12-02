"""Three grouping slots for the classic teams: Classic Clubs, Classic Nations, Brands.

    python classics_groups.py --world <world root> --report out/classics-final.json

A slot is a Select Team row.  Each of the three levels is one competition with all its teams
as entries, on a slot of its own: the row is the folder, and opening it lists its teams.  The
three slots go in group 12 of fl26confgroups ("Classics"); no calendar, no fixtures.
"""

import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M
import pesdb

M.CID_WIDE = True
REGION = 222
GROUP = 12
TIER = {"Classic Clubs": 1, "Classic Nations": 2, "Brands": 3}
C, R = M.COMP, M.REG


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
    made = json.load(open(args.report, encoding="utf-8"))["made"]

    ch, comp = load(db, "Competition")
    rh, regs = load(db, "CompetitionRegulation")
    eh, ents = load(db, "CompetitionEntry")
    lines = open(wf, encoding="utf-8").read().splitlines()

    # the game's own Classic Teams (pool 1, ids below the layer's first) belong in Brands
    raw = pesdb.wesys_unpack(open(os.path.join(db, "Team.bin"), "rb").read())
    native = []
    for o in range(0, len(raw), 1532):
        tid = int.from_bytes(raw[o + 8 : o + 12], "little")
        if tid < 81534 and (raw[o + 0x4F] >> 4) & 0x0F == 1:
            native.append(tid)

    by = {"Classic Clubs": [], "Classic Nations": [], "Brands": list(native)}
    for m in made:
        by[m["level"]].append(m["id"])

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
    conf = lines[conf_i]
    m = re.search(r"\bslots=([^ ]*)", conf)
    used_slot |= {int(a) for a, _ in re.findall(r"(\d+):(\d+)", m.group(1))}
    free = [s for s in range(362, 2048) if s not in used_slot]

    cid, rid, k = 2400, 60000, 0
    pairs = []
    for level in ("Classic Clubs", "Classic Nations", "Brands"):
        while cid in used_cid:
            cid += 1
        while rid in used_rid:
            rid += 1
        s = free[k]
        k += 1
        M.add_league(
            comp,
            regs,
            ents,
            cid,
            rid,
            M.enc_region(REGION),
            level,
            "FL_CX%d" % cid,
            by[level],
            quiet=True,
            tier=TIER[level],
        )
        lines.append(
            "league %d cid=%d region=%d country=208 conf=0 slot=%d tier=%d promote=0 demote=0 "
            "clubs=%d legs=1 kickoff=166 name=%s"
            % (rid, cid, REGION, s, TIER[level], len(by[level]), level)
        )
        pairs.append((s, GROUP))
        used_cid.add(cid)
        used_rid.add(rid)
        cid += 1
        rid += 1

    mm = re.search(r"\bslots=([^ ]*)", conf)
    old = [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", mm.group(1))]
    drop = {a for a, _ in pairs}
    keep = [(a, b) for a, b in old if a not in drop]
    conf = (
        conf[: mm.start(1)]
        + ",".join("%d:%d" % p for p in sorted(keep + pairs))
        + conf[mm.end(1) :]
    )
    lines[conf_i] = conf

    open(wf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    for name, hdr, blob in (
        ("Competition", ch, comp),
        ("CompetitionRegulation", rh, regs),
        ("CompetitionEntry", eh, ents),
    ):
        open(os.path.join(db, name + ".bin"), "wb").write(
            pesdb.wesys_pack(bytes(blob), hdr)
        )
    print(
        "classics groups: 3 rows (%d/%d/%d), slots %s, group %d"
        % (
            len(by["Classic Clubs"]),
            len(by["Classic Nations"]),
            len(by["Brands"]),
            ",".join(str(s) for s, _ in pairs),
            GROUP,
        ),
        flush=True,
    )
    print("native classics in Brands:", native, flush=True)


if __name__ == "__main__":
    main()
