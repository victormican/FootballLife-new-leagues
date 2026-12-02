"""Give every created selection its crest and a competition emblem.

    python tools/selection_emblems.py --world <livecpk world> [--apply]

The selection groups (Oceania, No-FIFA, CONIFA, Regional and Sub) are one-team
competitions.  Select Team draws a league's row with the emblem of its competition
(emb_<cid>*.png); without one the row falls back to the generic CUSTOM CUP, and a team
with no crest shows a placeholder.  This writes the six emblem variants of every such
competition from its team's flag, gives the 853 teams that have no crest of their own
the flag of their country, and gives each selection group's header row an emblem of its
own (`emblems=` in the confgroups line).  Nothing in the tables is changed.
"""

import argparse
import os
import re
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lbassets
import mkemblems
import pesdb

GROUPS = frozenset((6, 7, 8, 9, 10))
TEAM_REC, TEAM_ID, TEAM_NAME, TEAM_CTY = 1532, 8, 0x170, 0x46
GROUP_EMBLEM = {0: 9900, 1: 9901, 2: 9902, 3: 9903, 4: 9904, 5: 9905,
                 6: 9905, 7: 9906, 8: 9907, 9: 9908, 10: 9909}
GROUP_LABEL = {
    9906: ("NO", "FIFA"),
    9907: ("CONIFA", ""),
    9908: ("REG", "HIST"),
    9909: ("SUB", "15-23"),
}


def pairs(value):
    return [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", value or "")]


def field(line, key):
    m = re.search(r"\b%s=([^ ]*)" % key, line)
    return m.group(1) if m else ""


def set_field(line, key, value):
    m = re.search(r"\b%s=([^ ]*)" % key, line)
    if not m:
        return line + " " + key + "=" + value
    return line[: m.start(1)] + value + line[m.end(1) :]


def read_world(world):
    world = Path(world)
    db = world / "common/etc/pesdb"
    lines = (world / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
    conf = next(line for line in lines if line.startswith("confgroups "))
    groups = dict(pairs(field(conf, "slots")))
    comps = []
    for line in lines:
        if not line.startswith("league "):
            continue
        slot = int(field(line, "slot") or 123)
        if groups.get(slot) in GROUPS:
            comps.append({"cid": int(field(line, "cid")), "name": field(line, "name")})
    cids = {c["cid"] for c in comps}
    entries = pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    )
    first, teams = {}, set()
    for row in entries:
        if row["comp"] not in cids or row["team"] in (0, 0xFFFFFFFF):
            continue
        first.setdefault(row["comp"], row["team"])
        teams.add(row["team"])
    raw = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    country, name = {}, {}
    for o in range(0, len(raw), TEAM_REC):
        tid = int.from_bytes(raw[o + TEAM_ID : o + TEAM_ID + 4], "little")
        country[tid] = (
            int.from_bytes(raw[o + TEAM_CTY : o + TEAM_CTY + 2], "little") >> 2
        ) & 0x1FF
        name[tid] = (
            raw[o + TEAM_NAME : o + TEAM_NAME + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
        )
    return comps, first, teams, country, name, conf, lines


def country_flag(symbols, fid):
    flag = symbols / "flag"
    for name in (
        "flag_%03d_ll.png" % fid,
        "flag_%03d_l.png" % fid,
        "flag_%03d.png" % fid,
    ):
        if (flag / name).exists():
            return flag / name
    return None


def crest_of(symbols, tid):
    path = symbols / "flag" / ("e_%06d_r.png" % tid)
    return path if path.exists() else None


def write_group_emblems(world):
    folder = Path(world) / "common/render/symbol/emblemLc"
    folder.mkdir(parents=True, exist_ok=True)
    for cid, (label, sub) in GROUP_LABEL.items():
        for suf, px in mkemblems.VARIANTS:
            mode = "b" if "_b" in suf else ("w" if "_w" in suf else "")
            mkemblems.emblem(cid, label, sub, px, mode).save(
                folder / ("emb_%04d%s.png" % (cid, suf))
            )


def set_group_emblems(world, conf):
    wanted = [(g, cid) for g, cid in sorted(GROUP_EMBLEM.items())]
    have = pairs(field(conf, "emblems"))
    have = [(g, cid) for g, cid in have if g not in GROUP_EMBLEM]
    return set_field(
        conf, "emblems", ",".join("%d:%d" % p for p in sorted(have + wanted))
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    symbols = world / "common/render/symbol"
    comps, first, teams, country, names, conf, lines = read_world(world)
    bare = sorted(t for t in teams if crest_of(symbols, t) is None)
    fillable = [t for t in bare if country_flag(symbols, country.get(t, 0)) is not None]
    print(
        "competitions: %d; teams: %d; without crest: %d (fillable: %d)"
        % (len(comps), len(teams), len(bare), len(fillable))
    )
    if not args.apply:
        print("dry run: no file written")
        return
    for tid in fillable:
        lbassets.club_crest(
            str(world),
            tid,
            names.get(tid, ""),
            picture=str(country_flag(symbols, country.get(tid, 0))),
        )
    written = 0
    for comp in comps:
        tid = first.get(comp["cid"])
        if not tid:
            continue
        picture = crest_of(symbols, tid) or country_flag(symbols, country.get(tid, 0))
        if picture is None:
            continue
        lbassets.league_logo(str(world), comp["cid"], comp["name"], str(picture))
        written += 1
    write_group_emblems(world)
    updated = set_group_emblems(world, conf)
    if updated != conf:
        text = (world / "fl26world.txt").read_text(encoding="utf-8-sig")
        (world / "fl26world.txt").write_text(
            text.replace(conf, updated), encoding="utf-8"
        )
    print(
        "crests written: %d; emblems written: %d; group emblems: %s"
        % (len(fillable), written, sorted(GROUP_EMBLEM.items()))
    )


if __name__ == "__main__":
    main()
