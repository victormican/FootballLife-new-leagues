"""Split one group row (or several) into subdivisions of `size`, like Classic Clubs 1/n.

    python tools/split_row_30.py --world <world> --label "Classic Country" --cid 2903,2904,2905 [--apply]

Collects the teams of the given competitions (in order), empties those rows, and recreates
`<label> k/n` rows in the same group (12), each <= size.  Backup first.
"""

import argparse
import collections
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mkleague as M
import pesdb

M.CID_WIDE = True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument(
        "--cid", required=True, help="comma list of competition ids to merge+split"
    )
    ap.add_argument("--size", type=int, default=30)
    ap.add_argument("--group", type=int, default=12)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    wf = world / "fl26world.txt"
    text = wf.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    src = [int(x) for x in args.cid.split(",") if x.strip()]
    heads = {
        n: (db / (n + ".bin")).read_bytes()[:3]
        for n in ("Competition", "CompetitionRegulation", "CompetitionEntry")
    }
    comp = bytearray(pesdb.wesys_unpack((db / "Competition.bin").read_bytes()))
    regs = bytearray(
        pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    )
    ents = bytearray(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes()))

    conf = next(l for l in lines if l.startswith("confgroups "))
    slots = {}
    m = re.search(r"\bslots=([^ ]*)", conf)
    for p in m.group(1).split(","):
        a, b = p.split(":", 1)
        slots[int(a)] = int(b)
    # collect teams in source order
    teams = []
    for cid in src:
        for o in range(0, len(ents), M.ENT):
            row = pesdb.entry_rows(ents[o : o + M.ENT])[0]
            if row["comp"] == cid and row["team"] not in (0, 0xFFFFFFFF):
                teams.append((o, row))
    teams.sort(key=lambda x: (x[1]["comp"], x[1]["team"], x[0]))
    ids = [r["team"] for _o, r in teams]
    print("sources", src, "teams", len(ids))
    n = (len(ids) + args.size - 1) // args.size
    print("split into", n, "of <=%d" % args.size)

    used_slots = {int(mm[1]) for l in lines for mm in re.finditer(r"\bslot=(\d+)", l)}
    used_slots |= set(slots)
    cid_next = max(M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)) + 1
    rid_next = (
        max(
            int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
            for o in range(0, len(regs), M.REG)
        )
        + 1
    )
    free = [s for s in range(1842, 2048) if s not in used_slots]

    if not args.apply:
        print("dry run")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("split30-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for name in heads:
        shutil.copy2(db / (name + ".bin"), backup / (name + ".bin"))
    shutil.copy2(wf, backup / "fl26world.txt")

    for cid in src:
        for o in range(0, len(ents), M.ENT):
            row = pesdb.entry_rows(ents[o : o + M.ENT])[0]
            if row["comp"] == cid:
                ents[o : o + M.ENT] = pesdb.entry_pack(0xFFFFFFFF, row["rowid"], cid, 0)

    # remove original league lines for sources
    lines = [
        l
        for l in lines
        if not (
            l.startswith("league ")
            and any(re.search(r"\bcid=%d\b" % c, l) for c in src)
        )
    ]
    conf_i = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[conf_i]
    # drop source slots from confgroups
    m = re.search(r"\bslots=([^ ]*)", conf)
    pairs = [
        p
        for p in m.group(1).split(",")
        if p
        and int(p.split(":")[0])
        not in {
            s
            for s in slots
            if slots[s] == args.group
            and any(
                l.startswith("league ")
                and re.search(r"\bcid=%d\b" % src[0], l)
                and re.search(r"\bslot=%d\b" % s, l)
                for l in []
            )
        }
    ]
    # simpler: recompute conf slots for removed cids' slots
    src_slots_actual = {
        int(mm.group(1))
        for l in text.splitlines()
        if l.startswith("league ") and any(re.search(r"\bcid=%d\b" % c, l) for c in src)
        for mm in [re.search(r"\bslot=(\d+)", l)]
        if mm
    }
    pairs = [
        p
        for p in m.group(1).split(",")
        if p and int(p.split(":")[0]) not in src_slots_actual
    ]
    lines[conf_i] = conf[: m.start(1)] + ",".join(pairs) + conf[m.end(1) :]

    new_slots = []
    used_slots |= src_slots_actual
    for k in range(n):
        chunk = ids[k * args.size : (k + 1) * args.size]
        cid, rid = cid_next, rid_next
        cid_next += 1
        rid_next += 1
        slot = next(s for s in range(1842, 2048) if s not in used_slots)
        used_slots.add(slot)
        name = "%s %d/%d" % (args.label, k + 1, n)
        M.add_league(
            comp,
            regs,
            ents,
            cid,
            rid,
            M.enc_region(1),
            name,
            "FL_SP%d" % k,
            chunk,
            quiet=True,
            tier=1,
        )
        for o in range(0, len(regs), M.REG):
            if M.reg_cid(regs, o) == cid:
                rec = bytearray(regs[o : o + M.REG])
                M.set_tier(rec, 1)
                regs[o : o + M.REG] = rec
                break
        lines.append(
            "league %d cid=%d region=222 country=0 conf=0 slot=%d tier=0 promote=0 "
            "demote=0 clubs=%d legs=1 kickoff=166 name=%s"
            % (rid, cid, slot, len(chunk), name)
        )
        new_slots.append((slot, args.group))

    m = re.search(r"\bslots=([^ ]*)", lines[conf_i])
    pairs = [p for p in m.group(1).split(",") if p] + [
        "%d:%d" % (s, g) for s, g in new_slots
    ]
    lines[conf_i] = (
        lines[conf_i][: m.start(1)] + ",".join(pairs) + lines[conf_i][m.end(1) :]
    )

    for name, blob in (
        ("Competition", comp),
        ("CompetitionRegulation", regs),
        ("CompetitionEntry", ents),
    ):
        (db / (name + ".bin")).write_bytes(pesdb.wesys_pack(bytes(blob), heads[name]))
    wf.write_text(ending.join(lines) + ending, encoding="utf-8")
    print("written; backup", backup)


if __name__ == "__main__":
    main()
