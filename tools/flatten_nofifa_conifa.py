"""One Select Team row per No-FIFA and CONIFA selection.

    python tools/flatten_nofifa_conifa.py --world <world> [--apply]

Groups 7 and 8 held a big row (`No-FIFA`, `CONIFA`) with every team inside, next to the
single-team rows.  Each team of the big row gets a one-team competition of its own (its
country, flag and name already exist), the big row is removed, and the group lists one row
per selection, as Oceania does.
"""

import argparse
import os
import re
import shutil
import sys
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import mkleague as M
import pesdb

M.CID_WIDE = True
REC, T_ID, T_NAME, T_CTY = 1532, 0x08, 0x170, 0x46
BIG = {2907: 7, 2908: 8}
REGION = 222
SLOT_FLOOR = 362


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    lines = (world / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
    comp = bytearray(pesdb.wesys_unpack((db / "Competition.bin").read_bytes()))
    regs = bytearray(
        pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    )
    ents = bytearray(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes()))
    teams = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    info = {}
    for o in range(0, len(teams), REC):
        tid = int.from_bytes(teams[o + T_ID : o + T_ID + 4], "little")
        info[tid] = (
            teams[o + T_NAME : o + T_NAME + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace"),
            (int.from_bytes(teams[o + T_CTY : o + T_CTY + 2], "little") >> 2) & 0x1FF,
        )
    rows = pesdb.entry_rows(ents)
    conf_i = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[conf_i]

    def pairs(key):
        m = re.search(r"\b%s=(\S+)" % key, conf)
        return (
            [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", m.group(1))]
            if m
            else []
        )

    slots = pairs("slots")
    countries = pairs("countries")
    used_slots = {s for s, _ in slots}
    for l in lines:
        m = re.search(r"\bslot=(\d+)", l)
        if l.startswith("league ") and m:
            used_slots.add(int(m.group(1)))
    used_cids = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    used_regs = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), M.REG)
    }
    free_slots = [s for s in range(SLOT_FLOOR, 2048) if s not in used_slots]
    cid = 3100
    rid = 30000
    made = []
    for big, group in BIG.items():
        ids = [r["team"] for r in rows if r["comp"] == big and r["team"] != 0xFFFFFFFF]
        for tid in ids:
            nm, fid = info[tid]
            while cid in used_cids:
                cid += 1
            while rid in used_regs:
                rid += 1
            slot = free_slots.pop(0)
            M.add_league(
                comp,
                regs,
                ents,
                cid,
                rid,
                M.enc_region(REGION),
                nm,
                "FL_NF%d" % len(made),
                [tid],
                tier=1,
                quiet=True,
            )
            made.append((slot, group, fid, cid, rid, nm))
            used_cids.add(cid)
            used_regs.add(rid)
            cid += 1
            rid += 1
    print("new rows:", len(made), "| free slots left:", len(free_slots))
    for m in made[:6]:
        print("   group %d slot %d country %d %s" % (m[1], m[0], m[2], m[5]))
    if not args.apply:
        print("dry run: no file written")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("nofifa-conifa-" + stamp)
    backup.mkdir()
    for f in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / f, backup / f)
    shutil.copy2(world / "fl26world.txt", backup / "fl26world.txt")
    # the big rows go: their line, their slot and their three records
    big_slots = set()
    for big in BIG:
        for l in lines:
            if l.startswith("league ") and re.search(r"\bcid=%d\b" % big, l):
                m = re.search(r"\bslot=(\d+)", l)
                if m:
                    big_slots.add(int(m.group(1)))
    lines = [
        l
        for l in lines
        if not (
            l.startswith("league ")
            and any(re.search(r"\bcid=%d\b" % b, l) for b in BIG)
        )
    ]
    slots = [(s, g) for s, g in slots if s not in big_slots]
    countries = [(s, c) for s, c in countries if s not in big_slots]
    for big in BIG:
        for o in range(0, len(comp), M.COMP):
            if M.comp_cid(comp, o) == big:
                comp[o : o + M.COMP] = bytes(M.COMP)
                break
        for o in range(0, len(regs), M.REG):
            if M.reg_cid(regs, o) == big:
                regs[o : o + M.REG] = bytes(M.REG)
                break
        for o in range(0, len(ents), M.ENT):
            r = pesdb.entry_rows(ents[o : o + M.ENT])[0]
            if r["comp"] == big:
                ents[o : o + M.ENT] = pesdb.entry_pack(0xFFFFFFFF, r["rowid"], big, 0)
    conf = conf
    for key, value in (
        ("slots", slots + [(m[0], m[1]) for m in made]),
        ("countries", countries + [(m[0], m[2]) for m in made]),
    ):
        value = ",".join("%d:%d" % p for p in sorted(value))
        m = re.search(r"\b%s=(\S+)" % key, conf)
        conf = conf[: m.start(1)] + value + conf[m.end(1) :]
    lines[conf_i] = conf
    names = {}
    ni = next(i for i, l in enumerate(lines) if l.startswith("confnames "))
    for p in lines[ni].split(" ", 1)[1].split("|"):
        if ":" in p:
            k, v = p.split(":", 1)
            if k.strip().isdigit():
                names[int(k)] = v
    for m in made:
        names.setdefault(m[2], m[5] + "/" + m[5])
    lines[ni] = "confnames " + "|".join("%d:%s" % (k, names[k]) for k in sorted(names))
    for m in made:
        lines.append(
            "league %d cid=%d region=%d country=%d conf=0 slot=%d tier=0 promote=0 "
            "demote=0 clubs=1 legs=1 kickoff=166 name=%s"
            % (m[4], m[3], REGION, m[2], m[0], m[5])
        )
    ending = (
        "\r\n"
        if "\r\n" in (world / "fl26world.txt").read_bytes().decode("utf-8-sig")
        else "\n"
    )
    (world / "fl26world.txt").write_text(ending.join(lines) + ending, encoding="utf-8")
    (db / "Competition.bin").write_bytes(
        pesdb.wesys_pack(bytes(comp), (db / "Competition.bin").read_bytes()[:3])
    )
    (db / "CompetitionRegulation.bin").write_bytes(
        pesdb.wesys_pack(
            bytes(regs), (db / "CompetitionRegulation.bin").read_bytes()[:3]
        )
    )
    (db / "CompetitionEntry.bin").write_bytes(
        pesdb.wesys_pack(bytes(ents), (db / "CompetitionEntry.bin").read_bytes()[:3])
    )
    print("written; backup", backup)


if __name__ == "__main__":
    main()
