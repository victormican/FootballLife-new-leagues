"""Lock the game's own competitions to the game's tables, after every world build.

    python native_lock.py --world <world root or its pesdb> --base out/conmebol-base

The world may rebuild a league in place (same cid and slot) and move a club of the game's to
one of its own competitions.  This puts the game's Competition row, every one of its regulation
rows and every one of its entry rows back, byte for byte, so a native competition always keeps
the name, the calendar and the field the game gave it.  A club that the world also uses is left
in both lists: the native competition is the game's, and the world's own league is not touched.
Nothing else is modified.
"""

import argparse, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pesdb

C, R, N = 36, 2352, 12
NATIVE_CID_MAX = 255


def comp_cid(row):
    return row[5] | row[7] << 8


def reg_cid(row):
    return row[8] | row[0x910] << 8


def ent_cid(row):
    return row[8] | row[11] << 8


def reg_id(row):
    return int.from_bytes(row[2:4], "little")


def load(db, name):
    data = open(os.path.join(db, name + ".bin"), "rb").read()
    return data[:3], bytearray(pesdb.wesys_unpack(data))


def pesdb_of(where):
    where = os.path.abspath(where)
    if os.path.isdir(os.path.join(where, "common", "etc", "pesdb")):
        return os.path.join(where, "common", "etc", "pesdb")
    return where


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    world, base = pesdb_of(args.world), pesdb_of(args.base)
    ch, comps = load(world, "Competition")
    rh, regs = load(world, "CompetitionRegulation")
    eh, ents = load(world, "CompetitionEntry")
    _, bcomps = load(base, "Competition")
    _, bregs = load(base, "CompetitionRegulation")
    _, bents = load(base, "CompetitionEntry")

    native = {comp_cid(bytes(bcomps[o : o + C])) for o in range(0, len(bcomps), C)}
    native = {c for c in native if c <= NATIVE_CID_MAX}
    brows = {
        comp_cid(bytes(bcomps[o : o + C])): bytes(bcomps[o : o + C])
        for o in range(0, len(bcomps), C)
    }
    breg = {}
    for o in range(0, len(bregs), R):
        row = bytes(bregs[o : o + R])
        breg.setdefault(reg_cid(row), []).append(row)
    bent = {}
    for o in range(0, len(bents), N):
        row = bytes(bents[o : o + N])
        bent.setdefault(ent_cid(row), []).append(row)

    replaced = 0
    for o in range(0, len(comps), C):
        cid = comp_cid(bytes(comps[o : o + C]))
        if cid in brows:
            comps[o : o + C] = brows[cid]
            replaced += 1
    kept_r = 0
    out_r = bytearray()
    for o in range(0, len(regs), R):
        row = bytes(regs[o : o + R])
        if reg_cid(row) in native:
            continue
        out_r += row
        kept_r += 1
    added_r = 0
    for cid, rows in breg.items():
        if cid in native:
            out_r += b"".join(rows)
            added_r += len(rows)
    kept_e = 0
    out_e = bytearray()
    for o in range(0, len(ents), N):
        row = bytes(ents[o : o + N])
        if ent_cid(row) in native:
            continue
        out_e += row
        kept_e += 1
    added_e = 0
    for cid, rows in bent.items():
        if cid in native:
            out_e += b"".join(rows)
            added_e += len(rows)
    print(
        "native lock: %d competitions, %d regulations (ours %d, game %d), %d entries (ours %d, game %d)"
        % (
            replaced,
            len(out_r) // R,
            kept_r,
            added_r,
            len(out_e) // N,
            kept_e,
            added_e,
        ),
        flush=True,
    )
    if args.dry_run:
        return 0
    for name, hdr, raw in (
        ("Competition", ch, comps),
        ("CompetitionRegulation", rh, out_r),
        ("CompetitionEntry", eh, out_e),
    ):
        with open(os.path.join(world, name + ".bin"), "wb") as f:
            f.write(pesdb.wesys_pack(bytes(raw), hdr))
    print("native lock written:", world, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
