"""Configure the five native Select Team lists with senior national teams only.

The confederation groups remain leagues/clubs, Academy included. The custom
Oceania, No-FIFA, CONIFA, Regional and Sub groups keep their own selection lists.
Only fl26world.txt is written; no database team or competition is changed.
"""

import argparse
import collections
import re
from pathlib import Path

import pesdb

CONF_SLOT = {2: 0, 5: 1, 6: 2, 4: 3, 3: 4}
LABELS = ("Europa", "África", "Norte y Centroamérica", "América del Sur", "Asia")
SPECIAL_GROUPS = frozenset((6, 7, 8, 9, 10, 12))
NON_SENIOR = re.compile(r"\bSub[- ]?\d|\bU[- ]?\d|Classic|Women|Femen", re.I)


def collect(world, text):
    world = Path(world)
    db = world / "common/etc/pesdb"
    lines = text.splitlines()
    conf = next(line for line in lines if line.startswith("confgroups "))
    value = re.search(r"\bslots=(\S+)", conf).group(1)
    groups = {int(s): int(g) for s, g in re.findall(r"(\d+):(\d+)", value)}
    special = set()
    for line in lines:
        if not line.startswith("league "):
            continue
        fields = dict(re.findall(r"(\w+)=(\d+)", line))
        if groups.get(int(fields.get("slot", 123))) in SPECIAL_GROUPS:
            special.add(int(fields["cid"]))
    entries = pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    )
    excluded = {row["team"] for row in entries if row["comp"] in special}
    country = pesdb.wesys_unpack((db / "Country.bin").read_bytes())
    confed = {
        (int.from_bytes(country[o : o + 4], "little") >> 10) & 511: country[o + 5]
        for o in range(0, len(country), 1420)
    }
    teams = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    pools = [collections.defaultdict(list) for _ in LABELS]
    for o in range(0, len(teams), 1532):
        tid = int.from_bytes(teams[o + 8 : o + 12], "little")
        fid = (int.from_bytes(teams[o + 0x46 : o + 0x48], "little") >> 2) & 511
        name = teams[o + 0x170 : o + 0x170 + 70].split(b"\0")[0].decode("utf-8")
        slot = CONF_SLOT.get(confed.get(fid))
        if (
            slot is not None
            and teams[o + 0x53] & 128
            and tid not in excluded
            and not NON_SENIOR.search(name)
        ):
            pools[slot][fid].append({"id": tid, "country": fid, "name": name})
    result = []
    for slot, countries in enumerate(pools):
        ambiguous = {fid: rows for fid, rows in countries.items() if len(rows) != 1}
        if ambiguous:
            raise ValueError(
                "ambiguous senior teams in slot %d: %s" % (slot, ambiguous)
            )
        rows = [countries[fid][0] for fid in sorted(countries)]
        if not 0 < len(rows) <= 256:
            raise ValueError("invalid senior count for slot %d: %d" % (slot, len(rows)))
        result.append(rows)
    return result


def render(text, pools):
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = [line for line in text.splitlines() if not line.startswith("nationals ")]
    lines += [
        "nationals slot=%d teams=%s name=%s"
        % (slot, ",".join(str(row["id"]) for row in rows), LABELS[slot])
        for slot, rows in enumerate(pools)
    ]
    return ending.join(lines) + ending


def apply(world, log=print):
    path = Path(world) / "fl26world.txt"
    text = path.read_bytes().decode("utf-8-sig")
    pools = collect(world, text)
    updated = render(text, pools).encode("utf-8")
    if updated != path.read_bytes():
        path.write_bytes(updated)
    log(
        "native senior pools: "
        + ", ".join("%s=%d" % (LABELS[s], len(rows)) for s, rows in enumerate(pools))
    )
    return pools


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--world", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    path = Path(args.world) / "fl26world.txt"
    pools = collect(args.world, path.read_bytes().decode("utf-8-sig"))
    for slot, rows in enumerate(pools):
        print("%d %s: %d" % (slot, LABELS[slot], len(rows)))
    if args.apply:
        apply(args.world)
    else:
        print("dry run: no file written")


if __name__ == "__main__":
    main()
