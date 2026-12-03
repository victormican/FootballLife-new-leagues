"""Map every native competition to its world copy and its clubs, read only.

    python tools/merge_duplicates_map.py --world <world> [--out <dir>]

For each competition of the game (cid < 256) with entries, find the world competition
(cid >= 256 with a `league` line) of the same name and pair the clubs by exact name.
Writes `merge-map.json` (pairs and native club -> world club) and `merge-map.txt` (the
report, with every anomaly).  Nothing is changed.
"""

import argparse
import json
import os
import re
import sys
import collections
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--out", default="out")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    ents = pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    )
    regs = pesdb.reg_rows(
        pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    )
    teams = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    name = {}
    for o in range(0, len(teams), 1532):
        name[int.from_bytes(teams[o + 8 : o + 12], "little")] = (
            teams[o + 0x170 : o + 0x170 + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
    by_comp = collections.defaultdict(list)
    for r in ents:
        if r["team"] not in (0, 0xFFFFFFFF):
            by_comp[r["comp"]].append(r["team"])
    reg_name = {}
    for r in regs:
        if r["comp"] not in reg_name and r["names"][0].strip():
            reg_name[r["comp"]] = r["names"][0].strip()
    lines = (world / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
    world_line = {}
    for l in lines:
        if l.startswith("league "):
            cid = int(re.search(r"\bcid=(\d+)", l).group(1))
            world_line[cid] = l
    world_by_name = collections.defaultdict(list)
    for cid, l in world_line.items():
        world_by_name[l.split("name=")[-1].strip()].append(cid)
    world_by_reg = collections.defaultdict(list)
    for cid in by_comp:
        if cid < 256:
            continue
        if cid in reg_name:
            world_by_reg[reg_name[cid]].append(cid)
        if cid in world_line:
            world_by_name[world_line[cid].split("name=")[-1].strip()].append(cid)
    pairs, unmatched, anomalies = [], [], []
    for cid in sorted(by_comp):
        if cid >= 256:
            continue
        nm = reg_name.get(cid, "")
        cand = sorted(set(world_by_name.get(nm, []) + world_by_reg.get(nm, [])))
        cand = [c for c in cand if c >= 256]
        cand.sort(key=lambda c: (c not in world_line, c))
        if not cand:
            unmatched.append((cid, nm, len(by_comp[cid])))
            continue
        if len(cand) > 1:
            anomalies.append(
                "comp %d %r: %d world copies %s" % (cid, nm, len(cand), cand)
            )
        wcid = cand[0]
        n_ids, w_ids = by_comp[cid], by_comp[wcid]
        w_by_name = collections.defaultdict(list)
        for t in w_ids:
            w_by_name[name.get(t, "")].append(t)
        mapping, missing, ambiguous = {}, [], []
        for t in n_ids:
            nm_t = name.get(t, "")
            cands = w_by_name.get(nm_t, [])
            if len(cands) == 1:
                mapping[t] = cands[0]
            elif not cands:
                missing.append((t, nm_t))
            else:
                ambiguous.append((t, nm_t, cands))
        if missing:
            anomalies.append(
                "comp %d %r: %d native clubs without a world namesake: %s"
                % (cid, nm, len(missing), missing[:4])
            )
        if ambiguous:
            anomalies.append(
                "comp %d %r: %d native clubs with several world namesakes: %s"
                % (cid, nm, len(ambiguous), ambiguous[:3])
            )
        pairs.append(
            {
                "native": cid,
                "world": wcid,
                "name": nm,
                "native_clubs": len(n_ids),
                "world_clubs": len(w_ids),
                "mapped": len(mapping),
                "map": mapping,
            }
        )
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "merge-map.json").write_text(
        json.dumps(
            {"pairs": pairs, "unmatched": unmatched, "anomalies": anomalies}, indent=1
        ),
        encoding="utf8",
    )
    total = sum(p["native_clubs"] for p in pairs)
    mapped = sum(p["mapped"] for p in pairs)
    lines_out = [
        "pairs: %d" % len(pairs),
        "native clubs: %d | mapped 1:1: %d" % (total, mapped),
        "native comps with no world copy: %d" % len(unmatched),
        "anomalies: %d" % len(anomalies),
    ]
    lines_out += anomalies[:40]
    lines_out.append("--- first pairs")
    for p in pairs[:12]:
        lines_out.append(
            "%-40s %3d -> %3d  %d/%d"
            % (p["name"][:40], p["native"], p["world"], p["mapped"], p["native_clubs"])
        )
    (out / "merge-map.txt").write_text("\n".join(lines_out), encoding="utf8")
    print("\n".join(lines_out[:8]))


if __name__ == "__main__":
    main()
