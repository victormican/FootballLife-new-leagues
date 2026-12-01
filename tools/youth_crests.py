"""Give every national youth competition the emblem of its parent national team.

Each youth national team created by national_extra.py owns a one-team synthetic
league, and mkemblems draws a placeholder badge for it.  The Select Team Sub
folder therefore shows a league badge instead of the country's crest.  This pass
copies the parent national team's emblem (flag/e_<tid>_r[_l|_ll].png) into the
league's competition emblem files (emblemLc/emb_<cid>_<variant>.png), padded to
the square the emblem slot expects.

    python tools/youth_crests.py <world> [--fid 52] [--dry-run]
"""

import argparse
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkleague as M
import pesdb

REC, NAME, FLAG, CTY = 1532, 0x170, 0x53, 0x46
YOUTH = re.compile(r" U(?:15|17|20|23)$")
VARIANTS = (
    ("_l", 256),
    ("_ll", 512),
    ("_b_l", 256),
    ("_b_ll", 512),
    ("_w_l", 256),
    ("_w_ll", 512),
)


def cstr(raw):
    return raw.split(b"\0", 1)[0].decode("utf-8", "replace").strip()


def fid_of(row):
    return (int.from_bytes(row[CTY : CTY + 2], "little") >> 2) & 0x1FF


def square(path, size):
    from PIL import Image

    img = Image.open(path).convert("RGBA")
    img.thumbnail((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, ((size - img.width) // 2, (size - img.height) // 2), img)
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("world")
    ap.add_argument("--fid", type=int)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    db = os.path.join(args.world, "common", "etc", "pesdb")
    flagdir = os.path.join(args.world, "common", "render", "symbol", "flag")
    emblemdir = os.path.join(args.world, "common", "render", "symbol", "emblemLc")
    team = pesdb.wesys_unpack(open(os.path.join(db, "Team.bin"), "rb").read())
    players = {}
    parents = {}
    for o in range(0, len(team), REC):
        row = team[o : o + REC]
        name = cstr(row[NAME : NAME + 70])
        tid = int.from_bytes(row[8:12], "little")
        nat = bool(row[FLAG] & 0x80)
        players[tid] = (name, fid_of(row), nat)
        if nat and not YOUTH.search(name):
            parents.setdefault(fid_of(row), tid)
    ents = M.load(db, "CompetitionEntry.bin")
    cid_of = {}
    for o in range(0, len(ents), M.ENT):
        cid_of.setdefault(
            int.from_bytes(ents[o + M.E_TEAM : o + M.E_TEAM + 4], "little"),
            M.ent_cid(ents, o),
        )

    done = skipped = 0
    for tid, (name, fid, nat) in sorted(players.items()):
        if not (nat and YOUTH.search(name)):
            continue
        if args.fid is not None and fid != args.fid:
            continue
        cid = cid_of.get(tid)
        parent = parents.get(fid)
        if cid is None or parent is None:
            skipped += 1
            continue
        base = os.path.join(flagdir, "e_%06d_r" % parent)
        if not os.path.isfile(base + ".png"):
            skipped += 1
            continue
        for suffix, size in VARIANTS:
            src = base + ("_ll.png" if size == 512 else "_l.png")
            if not os.path.isfile(src):
                src = base + ".png"
            dst = os.path.join(emblemdir, "emb_%04d%s.png" % (cid, suffix))
            if args.dry_run:
                print(
                    "%s -> %s (%d)"
                    % (os.path.basename(src), os.path.basename(dst), size)
                )
                continue
            if os.path.isfile(dst) and not os.path.isfile(dst + ".before-crest"):
                shutil.copy2(dst, dst + ".before-crest")
            square(src, size).save(dst)
        done += 1
        print("crest %-38s fid %3d cid %4d" % (name, fid, cid))
    print("crests: %d youth competitions, %d skipped" % (done, skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
