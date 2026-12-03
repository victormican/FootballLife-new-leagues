"""Split the Classic Clubs row (cid 2900) into subdivisions of 30 per row.

    python tools/split_classic_clubs_30.py --world <world> [--apply] [--size 30]

Classic Teams lists a row per competition and caps entries per row; a single 100-club row hides
clubs.  The 100 requested clubs are re-sorted into `Classic Clubs 1/n`..`n/n`, each <= size,
group 12.  Original row's entries are moved; the original competition is emptied.  Backup first.
"""

import argparse
import collections
import re
import shutil
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mkleague as M
import pesdb

M.CID_WIDE = True
GROUP = 12


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--size", type=int, default=30)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    wf = world / "fl26world.txt"
    text = wf.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    heads = {
        n: (db / (n + ".bin")).read_bytes()[:3]
        for n in ("Competition", "CompetitionRegulation", "CompetitionEntry")
    }
    comp = bytearray(pesdb.wesys_unpack((db / "Competition.bin").read_bytes()))
    regs = bytearray(
        pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    )
    ents = bytearray(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes()))

    # find group-12 slots
    conf = next(l for l in lines if l.startswith("confgroups "))
    slots = {}
    for m in re.finditer(r"\b(\w+)=(\S+)", conf):
        if m.group(1) == "slots":
            for p in m.group(2).split(","):
                a, b = p.split(":", 1)
                slots[int(a)] = int(b)
    src_cid = 2900
    src_slot = next(
        s
        for s, g in slots.items()
        if slots[s] == GROUP
        and any(
            l.startswith("league ")
            and re.search(r"\bcid=%d\b" % src_cid, l)
            and re.search(r"\bslot=%d\b" % s, l)
            for l in lines
        )
    )
    teams = []
    for o in range(0, len(ents), M.ENT):
        row = pesdb.entry_rows(ents[o : o + M.ENT])[0]
        if row["team"] not in (0, 0xFFFFFFFF) and row["comp"] == src_cid:
            teams.append(row["team"])
    print("source", src_cid, "slot", src_slot, "teams", len(teams))
    if not teams:
        raise SystemExit("no teams in Classic Clubs")

    used_slots = {int(m[1]) for l in lines for m in re.finditer(r"\bslot=(\d+)", l)}
    used_slots |= {s for s in slots}
    cid_next = max(M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)) + 1
    rid_next = (
        max(
            int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
            for o in range(0, len(regs), M.REG)
        )
        + 1
    )
    slots_free = [s for s in range(1842, 2048) if s not in used_slots]

    n = (len(teams) + args.size - 1) // args.size
    print("split into", n, "subdivisions of <=%d" % args.size)

    if not args.apply:
        print("dry run")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("classic30-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for name in heads:
        shutil.copy2(db / (name + ".bin"), backup / (name + ".bin"))
    shutil.copy2(wf, backup / "fl26world.txt")

    # empty original competition (rows kept as inert placeholders like elsewhere in the world)
    for o in range(0, len(ents), M.ENT):
        row = pesdb.entry_rows(ents[o : o + M.ENT])[0]
        if row["comp"] == src_cid:
            ents[o : o + M.ENT] = pesdb.entry_pack(0xFFFFFFFF, row["rowid"], src_cid, 0)

    conf_i = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    new_slots = []
    for k in range(n):
        chunk = teams[k * args.size : (k + 1) * args.size]
        cid, rid = cid_next, rid_next
        cid_next += 1
        rid_next += 1
        slot = slots_free[k - 1] if k > 0 else src_slot
        name = "Classic Clubs %d/%d" % (k + 1, n)
        M.add_league(
            comp,
            regs,
            ents,
            cid,
            rid,
            M.enc_region(1),
            name,
            "FL_CC%d" % k,
            chunk,
            quiet=True,
            tier=1,
        )
        for o in range(0, len(regs), M.REG):
            if M.reg_cid(regs, o) == cid:
                M.set_tier(regs[o : o + M.REG], 1)
                break
        if k > 0:
            lines.append(
                "league %d cid=%d region=222 country=0 conf=0 slot=%d tier=0 promote=0 "
                "demote=0 clubs=%d legs=1 kickoff=166 name=%s"
                % (rid, cid, slot, len(chunk), name)
            )
            new_slots.append((slot, GROUP))
            used_slots.add(slot)
        # k==0 reuses src_slot; its league line needs updating name/clubs
        else:
            for i, l in enumerate(lines):
                if l.startswith("league ") and re.search(r"\bcid=%d\b" % src_cid, l):
                    lines[i] = re.sub(r"\bcid=\d+\b", "cid=%d" % cid, l)
                    lines[i] = re.sub(
                        r"\bclubs=\d+\b", "clubs=%d" % len(chunk), lines[i]
                    )
                    lines[i] = re.sub(r"\bname=.*$", "name=" + name, lines[i])
                    break

    if new_slots:
        m = re.search(r"\bslots=([^ ]*)", lines[conf_i])
        pairs = [p for p in m.group(1).split(",") if p] + [
            "%d:%d" % (s, g) for s, g in new_slots
        ]
        lines[conf_i] = (
            lines[conf_i][: m.start(1)] + ",".join(pairs) + lines[conf_i][m.end(1) :]
        )

    # rename regulation of source competition is moot; original rows are inert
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
