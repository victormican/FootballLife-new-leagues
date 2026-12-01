"""Give the game's own competitions back to a world, without touching its teams or players.

The world's build gave every extra Select Team team (youth and regional nations) a one-team
competition of its own, each on a slot, and emptied the native competition those slots belong
to.  This puts the game's 94 competitions back, byte for byte from the game's tables, removes
the 893 one-team competitions' entries (a competition with no entry holds no slot, so the
game's own club lists come back) and writes the three tables out for a livecpk layer, so the
world's own files stay as they are.  The world file goes out cleaned, without the 893 lines.

    python native_restore.py --world <world pesdb> --base <game pesdb> --out <layer pesdb>
                             --world-file <fl26world.txt> --world-file-out <new file>
                             [--classics-folders] [--dry-run]
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb

JUNK = re.compile(r"^league \d+ cid=\d+ region=222 .*tier=0 .*clubs=1 legs=1 ")
CID_FOLDERS = (
    ("Classic Clubs", 100),
    ("Classic Nations", 100),
    ("Brands", 50),
)


def read_table(db, name):
    with open(os.path.join(db, name + ".bin"), "rb") as f:
        data = f.read()
    return data[:3], bytearray(pesdb.wesys_unpack(data))


def write_table(db, name, hdr, raw):
    os.makedirs(db, exist_ok=True)
    with open(os.path.join(db, name + ".bin"), "wb") as f:
        f.write(pesdb.wesys_pack(bytes(raw), hdr))


def comp_id(row):
    return row[5] | row[7] << 8


def reg_comp(row):
    return row[8] | row[0x910] << 8


def reg_id(row):
    return int.from_bytes(row[2:4], "little")


def ent_comp(row):
    return row[8] | row[11] << 8


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--world-file", required=True)
    ap.add_argument("--world-file-out", required=True)
    ap.add_argument("--classics-folders", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    ch, comps = read_table(args.world, "Competition")
    rh, regs = read_table(args.world, "CompetitionRegulation")
    eh, ents = read_table(args.world, "CompetitionEntry")
    _, bcomps = read_table(args.base, "Competition")
    _, bregs = read_table(args.base, "CompetitionRegulation")
    _, bents = read_table(args.base, "CompetitionEntry")
    C, R, N = 36, 2352, 12
    print(
        "world: %d competitions, %d regulations, %d entries"
        % (len(comps) // C, len(regs) // R, len(ents) // N),
        flush=True,
    )

    native = {}
    for o in range(0, len(bcomps), C):
        row = bytes(bcomps[o : o + C])
        cid = comp_id(row)
        native[cid] = row
    native_regs = {}
    for o in range(0, len(bregs), R):
        row = bytes(bregs[o : o + R])
        native_regs.setdefault(reg_comp(row), []).append(row)
    native_ents = {}
    for o in range(0, len(bents), N):
        row = bytes(bents[o : o + N])
        native_ents.setdefault(ent_comp(row), []).append(row)

    lines = (
        open(args.world_file, encoding="utf-8", errors="replace").read().splitlines()
    )
    junk_lines = [l for l in lines if JUNK.search(l)]
    junk_cids = {int(re.search(r"cid=(\d+)", l).group(1)) for l in junk_lines}
    junk_rids = {int(l.split()[1]) for l in junk_lines}
    print(
        "one-team competitions: %d lines, %d cids" % (len(junk_lines), len(junk_cids)),
        flush=True,
    )

    # competitions: the game's own row where a native cid is now something else
    out_comps = bytearray(comps)
    row_of = {}
    for i in range(len(out_comps) // C):
        row_of[comp_id(out_comps[i * C : i * C + C])] = i
    replaced = 0
    for cid, row in native.items():
        i = row_of.get(cid)
        if i is None:
            print("  native cid %d has no row in the world; skipped" % cid, flush=True)
            continue
        if bytes(out_comps[i * C : i * C + C]) != row:
            out_comps[i * C : i * C + C] = row
            replaced += 1
    print("native competition rows restored: %d" % replaced, flush=True)

    # regulations and entries: the one-team ones go, the game's come back
    keep_regs, gone = [], 0
    for o in range(0, len(regs), R):
        row = bytes(regs[o : o + R])
        if reg_comp(row) in junk_cids and reg_comp(row) not in native:
            gone += 1
            continue
        if reg_comp(row) in native and reg_id(row) not in {
            reg_id(r) for r in native_regs[reg_comp(row)]
        }:
            gone += 1
            continue
        keep_regs.append(row)
    have_reg = {(reg_comp(r), reg_id(r)) for r in keep_regs}
    added_regs = 0
    for cid, rows in native_regs.items():
        for r in rows:
            if (cid, reg_id(r)) not in have_reg:
                keep_regs.append(r)
                have_reg.add((cid, reg_id(r)))
                added_regs += 1
    print(
        "regulations: -%d, +%d -> %d" % (gone, added_regs, len(keep_regs)), flush=True
    )

    keep_ents, gone_e = [], 0
    for o in range(0, len(ents), N):
        row = bytes(ents[o : o + N])
        if ent_comp(row) in junk_cids or ent_comp(row) in native:
            gone_e += 1
            continue
        keep_ents.append(row)
    added_e = 0
    for cid, rows in native_ents.items():
        for r in rows:
            keep_ents.append(r)
            added_e += 1
    print("entries: -%d, +%d -> %d" % (gone_e, added_e, len(keep_ents)), flush=True)

    out_lines = [l for l in lines if not JUNK.search(l)]
    print("world file: %d lines -> %d" % (len(lines), len(out_lines)), flush=True)

    if args.dry_run:
        return
    write_table(args.out, "Competition", ch, out_comps)
    write_table(args.out, "CompetitionRegulation", rh, b"".join(keep_regs))
    write_table(args.out, "CompetitionEntry", eh, b"".join(keep_ents))
    with open(args.world_file_out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out_lines) + "\n")
    print("wrote %s and %s" % (args.out, args.world_file_out), flush=True)


if __name__ == "__main__":
    main()
