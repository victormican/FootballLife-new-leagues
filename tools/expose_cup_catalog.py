import argparse
import collections
import csv
import json
import re
from pathlib import Path

import mkleague as M
import pesdb


def read_catalog(world):
    db = world / "common/etc/pesdb"
    tables = {}
    for name, stride in (("Competition", M.COMP), ("CompetitionRegulation", M.REG)):
        data = pesdb.wesys_unpack((db / (name + ".bin")).read_bytes())
        if len(data) % stride:
            raise ValueError(name + ": incomplete row")
        tables[name] = [data[o : o + stride] for o in range(0, len(data), stride)]
    comps = {M.comp_cid(row) for row in tables["Competition"] if M.comp_cid(row)}
    by_cid = collections.defaultdict(list)
    by_reg = collections.defaultdict(set)
    for row in tables["CompetitionRegulation"]:
        rid = int.from_bytes(row[2:4], "little")
        cid = M.reg_cid(row)
        if not rid or cid not in comps:
            continue
        by_cid[cid].append(row)
        by_reg[rid].add(cid)
    reasons = collections.defaultdict(set)
    preferred = {}
    declared = collections.Counter()
    unresolved = []
    for cid, rows in by_cid.items():
        if any(row[M.R_TYPE] in (1, 2, 3) for row in rows):
            reasons[cid].add("database-cup-phase")
    text = (world / "fl26world.txt").read_text(encoding="utf-8-sig")
    for number, line in enumerate(text.splitlines(), 1):
        tcup = re.match(r"^\s*sline\s+fl26_swiss_tcup\s+(\d+)\b", line)
        if tcup:
            rid = int(tcup[1])
            cids = by_reg.get(rid, set())
            declared["tcup"] += 1
            if len(cids) != 1:
                unresolved.append({"line": number, "rid": rid, "cids": sorted(cids)})
            else:
                reasons[next(iter(cids))].add("tcup")
            continue
        match = re.match(r"^\s*(ccup|tcup|gsuper|league)\s+(\d+)\b", line)
        if not match:
            continue
        kind, rid = match[1], int(match[2])
        refs = []
        if kind in ("ccup", "tcup", "gsuper"):
            refs.append((rid, kind))
            declared[kind] += 1
        if kind == "league":
            refs += [
                (int(m[2]), "league-" + m[1])
                for m in re.finditer(r"\b(cup|supercup)=(\d+)\b", line)
            ]
        for rid, source in refs:
            cids = by_reg.get(rid, set())
            if len(cids) != 1:
                unresolved.append({"line": number, "rid": rid, "cids": sorted(cids)})
                continue
            cid = next(iter(cids))
            reasons[cid].add(source)
            if kind in ("ccup", "tcup") and "name=" in line:
                preferred[cid] = line.split("name=", 1)[1].strip()
    rows = []
    for cid in sorted(reasons):
        regs = by_cid[cid]
        by_kind = {
            r[M.R_TYPE]: int.from_bytes(r[2:4], "little")
            for r in regs
            if r[M.R_TYPE] in (1, 2, 3)
        }
        if not by_kind:
            raise ValueError("competition %d has no cup-phase regulation" % cid)
        reg = by_kind[2] if 2 in by_kind else by_kind[3] if 3 in by_kind else by_kind[1]
        if not 0 < reg < 0xFFFF:
            raise ValueError(
                "competition %d regulation %d outside 1..65534" % (cid, reg)
            )
        name = preferred.get(cid) or regs[0][M.R_NAME : M.R_NAME + M.NAME_SLOT].split(
            b"\0"
        )[0].decode("utf-8", "replace")
        rows.append(
            {
                "cid": cid,
                "reg": reg,
                "name": name,
                "regulations": ",".join(
                    str(int.from_bytes(r[2:4], "little")) for r in regs
                ),
                "kinds": ",".join(str(k) for k in sorted({r[M.R_TYPE] for r in regs})),
                "sources": ",".join(sorted(reasons[cid])),
            }
        )
    if any(not 0 < row["cid"] < M.CID_LIMIT for row in rows):
        raise ValueError("catalog exceeds the wide competition-id range")
    return rows, {
        "competitions": len(rows),
        "world_declarations": dict(declared),
        "unresolved": unresolved,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--world", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows, summary = read_catalog(args.world)
    if summary["unresolved"]:
        raise SystemExit(json.dumps(summary, ensure_ascii=False, indent=2))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        "".join("cup {cid} {reg} name={name}\n".format(**r) for r in rows),
        encoding="utf-8",
    )
    with args.out.with_suffix(".csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    args.out.with_suffix(".json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
