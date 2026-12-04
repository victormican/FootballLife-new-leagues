r"""python audit_concacaf.py --world <livecpk world> [--db <pesdb>]

Static audit of the CONCACAF club cups in a built world: the world lines, the
competition/regulation rows they name, the field sizes, the knockout sizes and
the placement-cup sources. It does not play a season; it catches the wiring
mistakes before one starts.
"""

import argparse, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

WANT = {
    2064: "CONCACAF Champions Cup",
    2070: "Leagues Cup",
    2072: "Caribbean Cup",
    2074: "Central American Cup",
    1923: "MLS Cup",
    1854: "Leagues Cup Third Place",
    1919: "Caribbean Cup Third Place",
    1920: "Central American SF Losers",
    1921: "Central American Play-in A",
    1922: "Central American Play-in B",
}


def ccup_lines(path):
    out = {}
    for line in path.open(encoding="utf-8-sig"):
        if not line.startswith("ccup "):
            continue
        m = re.match(r"ccup (\d+) (.*)", line.strip())
        if not m:
            continue
        reg = int(m.group(1))
        rest = m.group(2)
        d = {"reg": reg, "raw": line.strip()}
        for k in ("ko", "groups", "group_size", "qual"):
            mm = re.search(r"\b%s=(\d+)" % k, rest)
            d[k] = int(mm.group(1)) if mm else None
        mm = re.search(r"\bentry=([0-9:,]+)", rest)
        d["entry"] = (
            [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", mm.group(1))]
            if mm
            else []
        )
        mm = re.search(r"\bfrom=([0-9:wl,]+)", rest)
        d["from"] = mm.group(1) if mm else ""
        mm = re.search(r"\balt=([0-9:,]+)", rest)
        d["alt"] = (
            [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", mm.group(1))]
            if mm
            else []
        )
        mm = re.search(r"\blike=(\d+)", rest)
        d["like"] = int(mm.group(1)) if mm else None
        mm = re.search(r"\bsizes=([0-9,]+)", rest)
        d["sizes"] = [int(x) for x in mm.group(1).split(",")] if mm else []
        mm = re.search(r"\bname=(.*)$", rest)
        d["name"] = mm.group(1) if mm else ""
        out[reg] = d
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--db")
    a = ap.parse_args()
    world = Path(a.world)
    db = Path(a.db) if a.db else world / "common" / "etc" / "pesdb"
    comp = M.load(str(db), "Competition.bin")
    regs = M.load(str(db), "CompetitionRegulation.bin")
    comps = [comp[i * M.COMP : (i + 1) * M.COMP] for i in range(len(comp) // M.COMP)]
    rows = {
        E.rid(regs[i * M.REG : (i + 1) * M.REG]): bytearray(
            regs[i * M.REG : (i + 1) * M.REG]
        )
        for i in range(len(regs) // M.REG)
    }
    cids = {M.comp_cid(c) for c in comps}
    cups = ccup_lines(world / "fl26world.txt")
    lpre = {}
    for line in (world / "fl26world.txt").open(encoding="utf-8-sig"):
        m = re.match(r"lpre (\d+) cup=(\d+) (.*)", line.strip())
        if m:
            lpre[int(m.group(2))] = {
                "reg": int(m.group(1)),
                "rest": m.group(3),
                "raw": line.strip(),
            }
    ok = True

    def fail(msg):
        nonlocal ok
        ok = False
        print("FAIL", msg)

    def need(cond, msg):
        if not cond:
            fail(msg)

    for reg, label in WANT.items():
        c = cups.get(reg)
        if not c:
            fail("%s: no ccup %d" % (label, reg))
            continue
        need(reg in rows, "%s: regulation %d missing" % (label, reg))
        ko = c["ko"] or reg
        need(ko in rows, "%s: knockout regulation %d missing" % (label, ko))
        if c["like"]:
            need(
                c["like"] in rows, "%s: like regulation %d missing" % (label, c["like"])
            )
        groups = c["groups"] or 0
        gsize = c["group_size"] or (c["sizes"][0] if c["sizes"] else 4)
        if groups:
            need(
                len(c["entry"]) == groups * gsize,
                "%s: %d entries for %d groups of %d"
                % (label, len(c["entry"]), groups, gsize),
            )
        else:
            need(
                len(c["entry"]) in (2, 4, 8, 16, 29, 32) or c["like"],
                "%s: %d entries in a straight knockout" % (label, len(c["entry"])),
            )
        if c["from"]:
            for src, kind, slot, win in re.findall(
                r"(\d+):(\d+):(\d+):([wl])", c["from"]
            ):
                need(int(src) in rows, "%s: from source %s missing" % (label, src))
        if c["alt"]:
            need(
                all(0 <= i < len(c["entry"]) for i, _l in c["alt"]),
                "%s: alt entry index out of range" % label,
            )

    # expected sizes
    need(len(cups.get(2064, {}).get("entry", [])) == 16, "Champions: not 16 entries")
    need(len(cups.get(2070, {}).get("entry", [])) == 36, "Leagues Cup: not 36 entries")
    need(
        cups.get(2070, {}).get("groups") == 1
        and cups.get(2070, {}).get("sizes") == [36],
        "Leagues Cup: not one 36-club table",
    )
    need(cups.get(2070, {}).get("qual") == 10, "Leagues Cup: qual is not 10")
    need(len(cups.get(2072, {}).get("entry", [])) == 10, "Caribbean: not 10 entries")
    need(
        cups.get(2074, {}).get("entry", []) and len(cups[2074]["entry"]) == 20,
        "Central American: not 20 entries",
    )
    need(cups.get(1923, {}).get("like") == 23, "MLS Cup: not like=23")
    need(len(cups.get(1923, {}).get("entry", [])) == 16, "MLS Cup: not 16 entries")
    l = lpre.get(2064)
    need(l is not None, "Champions: no lpre for 2064")
    if l:
        ent = re.search(r"entry=([0-9:,]+)", l["rest"])
        n = len(re.findall(r"\d+:\d+", ent.group(1))) if ent else 0
        need(n == 22, "Champions pre-round: %d entries, not 22" % n)
        alts = re.search(r"alt=([0-9:,]+)", l["rest"])
        if alts:
            need(
                all(
                    0 <= int(i) < n
                    for i, _l in re.findall(r"(\d+):(\d+)", alts.group(1))
                ),
                "Champions pre-round: alt index out of range",
            )
    print(
        "cups",
        len(cups),
        "lpre",
        len(lpre),
        "regulations",
        len(rows),
        "competitions",
        len(cids),
    )
    print("OK" if ok else "FAILED")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
