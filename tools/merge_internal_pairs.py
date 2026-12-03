"""Hito 5b: merge the 25 internal pairs of duplicated competitions.

    python tools/merge_internal_pairs.py --world <world> [--apply]

Each pair holds the same club names twice, both cids below 256: one side has a `league` line in
the world (the one the menus show) and the other has none, so its clubs are never listed.  Here
the hidden side goes:

* every `CompetitionEntry` row that names a hidden club is repointed to its visible namesake
  (the league and the cup stop using two copies of the same club);
* the hidden competition loses its entry rows and its Competition / CompetitionRegulation
  records;
* the hidden clubs lose their `PlayerAssignment` rows (a free agent is a player with no row) and
  the world's `nopool` / `fans` / `fansx` / `nationals` lines follow the visible id.

The clubs themselves stay in Team.bin, orphaned, for `tools/merge_cleanup_orphans.py` to remove
together with `tools/merge_cleanup_tactics.py`.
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

PAIRS = [
    (93, 251),
    (94, 250),
    (110, 237),
    (88, 253),
    (89, 252),
    (59, 180),
    (26, 150),
    (38, 152),
    (105, 243),
    (81, 213),
    (60, 204),
    (80, 212),
    (62, 208),
    (63, 209),
    (83, 214),
    (50, 238),
    (96, 248),
    (98, 247),
    (99, 246),
    (108, 240),
    (87, 254),
    (107, 241),
    (104, 244),
    (106, 242),
    (109, 239),
]
REC, T_ID, T_NAME = 1532, 0x08, 0x170


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    text = (world / "fl26world.txt").read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    world_line = {}
    for l in lines:
        if l.startswith("league "):
            world_line[int(re.search(r"\bcid=(\d+)", l)[1])] = l

    head = {
        n: (db / (n + ".bin")).read_bytes()[:3]
        for n in (
            "Competition",
            "CompetitionRegulation",
            "CompetitionEntry",
            "Team",
            "PlayerAssignment",
        )
    }
    raw = {
        n: bytearray(pesdb.wesys_unpack((db / (n + ".bin")).read_bytes())) for n in head
    }
    comp, regs, ents, teams = (
        raw["Competition"],
        raw["CompetitionRegulation"],
        raw["CompetitionEntry"],
        raw["Team"],
    )
    name = {}
    for o in range(0, len(teams), REC):
        name[int.from_bytes(teams[o + T_ID : o + T_ID + 4], "little")] = (
            teams[o + T_NAME : o + T_NAME + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
    by_comp = collections.defaultdict(list)
    for r in pesdb.entry_rows(ents):
        if r["team"] not in (0, 0xFFFFFFFF):
            by_comp[r["comp"]].append(r["team"])

    mapping, gone_cids, shared = {}, [], 0
    for a, b in PAIRS:
        vis, hid = (a, b) if a in world_line else (b, a)
        if hid in world_line or vis not in world_line:
            raise SystemExit("pair %d/%d is not one visible and one hidden" % (a, b))
        twins = {}
        for t in by_comp[vis]:
            twins.setdefault(name.get(t, ""), t)
        for t in by_comp[hid]:
            if t in by_comp[vis]:
                shared += 1
                continue
            twin = twins.get(name.get(t, ""))
            if twin is None:
                raise SystemExit(
                    "no namesake in %d for %s (%d)" % (vis, name.get(t), t)
                )
            mapping[t] = twin
        gone_cids.append(hid)
    print(
        "pairs:",
        len(PAIRS),
        "| hidden competitions:",
        len(gone_cids),
        "| clubs to repoint:",
        len(mapping),
        "| shared ids left alone:",
        shared,
    )
    for l in lines:
        if l.startswith(("nopool ", "fans ", "fansx ", "nationals ")):
            for tok in l.split()[1:]:
                if tok.isdigit() and int(tok) in mapping:
                    print("   world line names a hidden club:", l[:60])
                    break
    if not args.apply:
        print("dry run: no file written")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("internal-pairs-" + stamp)
    backup.mkdir()
    for n in head:
        shutil.copy2(db / (n + ".bin"), backup / (n + ".bin"))
    shutil.copy2(world / "fl26world.txt", backup / "fl26world.txt")

    moved = 0
    for o in range(0, len(ents), M.ENT):
        row = pesdb.entry_rows(ents[o : o + M.ENT])[0]
        if row["comp"] in gone_cids:
            ents[o : o + M.ENT] = pesdb.entry_pack(
                0xFFFFFFFF, row["rowid"], row["comp"], 0
            )
            continue
        if row["team"] in mapping:
            ents[o : o + M.ENT] = pesdb.entry_pack(
                mapping[row["team"]], row["rowid"], row["comp"], row["slot"]
            )
            moved += 1
    for cid in gone_cids:
        for o in range(0, len(comp), M.COMP):
            if M.comp_cid(comp, o) == cid:
                comp[o : o + M.COMP] = bytes(M.COMP)
        for o in range(0, len(regs), M.REG):
            if M.reg_cid(regs, o) == cid:
                regs[o : o + M.REG] = bytes(M.REG)
    assign = pesdb.wesys_unpack((db / "PlayerAssignment.bin").read_bytes())
    kept, freed = [], 0
    for o in range(0, len(assign), 16):
        team = int.from_bytes(assign[o + 8 : o + 12], "little")
        if team in mapping:
            freed += 1
        else:
            kept.append(bytes(assign[o : o + 16]))
    for i, l in enumerate(lines):
        if not l.startswith(("nopool ", "fans ", "fansx ", "nationals ")):
            continue
        parts = l.split()
        new = [parts[0]]
        for tok in parts[1:]:
            new.append(
                str(mapping[int(tok)]) if tok.isdigit() and int(tok) in mapping else tok
            )
        lines[i] = " ".join(new)

    for n, data in (
        ("Competition", comp),
        ("CompetitionRegulation", regs),
        ("CompetitionEntry", ents),
    ):
        (db / (n + ".bin")).write_bytes(pesdb.wesys_pack(bytes(data), head[n]))
    (db / "PlayerAssignment.bin").write_bytes(
        pesdb.wesys_pack(b"".join(kept), head["PlayerAssignment"])
    )
    (world / "fl26world.txt").write_text(ending.join(lines) + ending, encoding="utf-8")
    print(
        "entry rows repointed:",
        moved,
        "| assignments freed:",
        freed,
        "| hidden competitions removed:",
        len(gone_cids),
    )
    print("backup", backup)


if __name__ == "__main__":
    main()
