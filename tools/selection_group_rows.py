"""One competition per selection group, so the game lists its countries with their own names.

    python tools/selection_group_rows.py --world <world> [--apply]

Oceania, No-FIFA, CONIFA and Regional hold one one-team competition per selection: the menu
opened a competition page for every country.  Here each group keeps a single competition (its
first league with clubs) and every selection of the group moves into it, in slot order, so the
game builds one row whose clubs are the countries -- the names come from the game's own entry
records.  The other competitions of the group lose their line, their slot and their three
records.

The group's own emblem (emb_<group cid>*) is copied onto the kept competition, and the row takes
the group's name in CompetitionRegulation.bin and in the world.
"""

import argparse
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

GROUPS = {6: "Oceania", 7: "No-FIFA", 8: "CONIFA", 9: "Regionales e históricas"}
GROUP_EMBLEM = {6: 9910, 7: 9906, 8: 9907, 9: 9908}
NAME_LEN = 70
COUNT_FIELD = 0x0B
TABLES = ("Competition", "CompetitionRegulation", "CompetitionEntry")


def field(line, key):
    m = re.search(r"\b%s=(\S*)" % key, line)
    return m.group(1) if m else ""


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
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    slots = {
        int(a): int(b) for a, b in re.findall(r"(\d+):(\d+)", field(lines[ci], "slots"))
    }

    header, raw = {}, {}
    for name in TABLES:
        header[name] = (db / (name + ".bin")).read_bytes()[:3]
        raw[name] = bytearray(pesdb.wesys_unpack((db / (name + ".bin")).read_bytes()))
    comp, regs, ents = (
        raw["Competition"],
        raw["CompetitionRegulation"],
        raw["CompetitionEntry"],
    )
    entries = pesdb.entry_rows(ents)

    plan = {}
    for g, name in GROUPS.items():
        leagues = [
            l
            for l in lines
            if l.startswith("league ") and slots.get(int(field(l, "slot"))) == g
        ]
        leagues.sort(key=lambda l: int(field(l, "slot")))
        if not leagues:
            raise SystemExit("group %d has no league" % g)
        teams = []
        for l in leagues:  # the teams, in the order of the rows
            cid = int(field(l, "cid"))
            teams += [
                r["team"]
                for r in sorted(
                    (
                        r
                        for r in entries
                        if r["comp"] == cid and r["team"] != 0xFFFFFFFF
                    ),
                    key=lambda r: r["slot"],
                )
            ]
        host = next(
            l
            for l in leagues
            if int(field(l, "cid")) in {int(field(x, "cid")) for x in leagues}
            and any(
                r["comp"] == int(field(l, "cid")) and r["team"] != 0xFFFFFFFF
                for r in entries
            )
        )
        plan[g] = dict(
            name=name,
            host=host,
            hcid=int(field(host, "cid")),
            cids=[int(field(l, "cid")) for l in leagues],
            teams=teams,
        )
        print(
            "group %2d %-24s host cid %d, %d selections, %d leagues"
            % (g, name, plan[g]["hcid"], len(teams), len(leagues))
        )
    if not args.apply:
        print("dry run: no file written")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("selection-groups-" + stamp)
    backup.mkdir()
    for name in TABLES:
        shutil.copy2(db / (name + ".bin"), backup / (name + ".bin"))
    shutil.copy2(world / "fl26world.txt", backup / "fl26world.txt")

    emblem_dir = world / "common/render/symbol/emblemLc"
    for g, p in plan.items():
        hcid, cids, teams = p["hcid"], p["cids"], p["teams"]
        records = [
            o
            for o in range(0, len(ents), M.ENT)
            if pesdb.entry_rows(ents[o : o + M.ENT])[0]["comp"] in cids
        ]
        if len(records) != len(teams):
            raise SystemExit(
                "group %d: %d records for %d teams" % (g, len(records), len(teams))
            )
        for n, (o, team) in enumerate(zip(records, teams)):
            rowid = pesdb.entry_rows(ents[o : o + M.ENT])[0]["rowid"]
            ents[o : o + M.ENT] = pesdb.entry_pack(team, rowid, hcid, n + 1)
        for o in range(0, len(comp), M.COMP):
            if M.comp_cid(comp, o) == hcid:
                comp[o + COUNT_FIELD] = len(teams)
        for o in range(0, len(regs), M.REG):
            if M.reg_cid(regs, o) != hcid:
                continue
            regs[o + COUNT_FIELD] = len(teams)
            regs[o + M.R_NAME : o + M.R_NAME + NAME_LEN] = (
                p["name"].encode()[: NAME_LEN - 1].ljust(NAME_LEN, b"\0")
            )
        for cid in cids:
            if cid == hcid:
                continue
            for o in range(0, len(comp), M.COMP):
                if M.comp_cid(comp, o) == cid:
                    comp[o : o + M.COMP] = bytes(M.COMP)
            for o in range(0, len(regs), M.REG):
                if M.reg_cid(regs, o) == cid:
                    regs[o : o + M.REG] = bytes(M.REG)
        for i, l in enumerate(lines):
            if l is None or not l.startswith("league "):
                continue
            cid = int(field(l, "cid"))
            if cid == hcid:
                lines[i] = re.sub(
                    r"\bname=.*$",
                    "name=" + p["name"],
                    re.sub(r"\bclubs=\d+", "clubs=%d" % len(teams), l),
                )
            elif cid in cids:
                lines[i] = None
        src = GROUP_EMBLEM[g]
        for suf in ("_l", "_ll", "_b_l", "_b_ll", "_w_l", "_w_ll"):
            a = emblem_dir / ("emb_%04d%s.png" % (src, suf))
            b = emblem_dir / ("emb_%04d%s.png" % (hcid, suf))
            if a.exists():
                if b.exists():
                    shutil.copy2(b, backup / b.name)
                shutil.copy2(a, b)

    lines = [l for l in lines if l is not None]
    keep = {int(field(p["host"], "slot")) for p in plan.values()}
    drop = set()
    for l in text.splitlines():
        if not l.startswith("league "):
            continue
        s = int(field(l, "slot"))
        if s in slots and slots[s] in GROUPS and s not in keep:
            drop.add(s)
    slots = {s: g for s, g in slots.items() if s not in drop}
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    line = lines[ci]
    m = re.search(r"\bslots=(\S*)", line)
    lines[ci] = (
        line[: m.start(1)]
        + ",".join("%d:%d" % (s, slots[s]) for s in sorted(slots))
        + line[m.end(1) :]
    )

    (world / "fl26world.txt").write_text(ending.join(lines) + ending, encoding="utf-8")
    for name in TABLES:
        (db / (name + ".bin")).write_bytes(
            pesdb.wesys_pack(bytes(raw[name]), header[name])
        )
    print("written; backup", backup)


if __name__ == "__main__":
    main()
