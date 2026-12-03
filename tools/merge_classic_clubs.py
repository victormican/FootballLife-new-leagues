"""Put the 100 Classic Clubs in one competition row.

    python tools/merge_classic_clubs.py --world <world> [--apply]

The clubs were split over three competitions (48 + 48 + 4, `Classic Clubs 1/3` ... `3/3`) so
that Select Team showed three rows and the third one held four clubs.  The game lists a league
row's clubs from its competition entry, and rows of 750 clubs exist in the stock game (Classic
Teams), so the 100 go in competition 2900 alone: its `clubs` in the world line, the team count
in Competition.bin and CompetitionRegulation.bin, and the 100 entry records in order.  The other
two competitions lose their line, their slot and their three records.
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

KEEP = 2900
GONE = (2901, 2902)
COUNT_FIELD = 0x0B
GROUP = 12


def field(line, key):
    m = re.search(r"\b%s=(\S*)" % key, line)
    return m.group(1) if m else ""


def set_field(line, key, value):
    if key == "name":                      # a name runs to the end of the line
        return re.sub(r"\bname=.*$", "name=" + value, line)
    m = re.search(r"\b%s=(\S*)" % key, line)
    return line[: m.start(1)] + value + line[m.end(1) :]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    raw = {
        name: db / (name + ".bin")
        for name in ("Competition", "CompetitionRegulation", "CompetitionEntry")
    }
    header = {name: raw[name].read_bytes()[:3] for name in raw}
    comp = bytearray(pesdb.wesys_unpack(raw["Competition"].read_bytes()))
    regs = bytearray(pesdb.wesys_unpack(raw["CompetitionRegulation"].read_bytes()))
    ents = bytearray(pesdb.wesys_unpack(raw["CompetitionEntry"].read_bytes()))
    text = (world / "fl26world.txt").read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()

    rows = [
        (o, r)
        for o in range(0, len(ents), M.ENT)
        for r in pesdb.entry_rows(ents[o : o + M.ENT])
        if r["comp"] in (KEEP,) + GONE and r["team"] != 0xFFFFFFFF
    ]
    teams = [r["team"] for _, r in rows]
    if len(teams) != len(set(teams)):
        raise SystemExit("a club is in two of the rows")
    keep_lines = [
        l for l in lines if l.startswith("league ") and int(field(l, "cid")) == KEEP
    ]
    if len(keep_lines) != 1:
        raise SystemExit("expected one world line for cid %d" % KEEP)
    slots = [
        int(field(l, "slot"))
        for l in lines
        if l.startswith("league ") and int(field(l, "cid")) in GONE
    ]
    print("clubs:", len(teams), "| kept row:", len(rows), "| slots to drop:", slots)
    if not args.apply:
        print("dry run: no file written")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("classics-one-row-" + stamp)
    backup.mkdir()
    for name, path in raw.items():
        shutil.copy2(path, backup / path.name)
    shutil.copy2(world / "fl26world.txt", backup / "fl26world.txt")

    for n, (o, r) in enumerate(rows):
        ents[o : o + M.ENT] = pesdb.entry_pack(r["team"], r["rowid"], KEEP, n + 1)
    for cid in GONE:
        for o in range(0, len(comp), M.COMP):
            if M.comp_cid(comp, o) == cid:
                comp[o : o + M.COMP] = bytes(M.COMP)
        for o in range(0, len(regs), M.REG):
            if M.reg_cid(regs, o) == cid:
                regs[o : o + M.REG] = bytes(M.REG)
    for o in range(0, len(comp), M.COMP):
        if M.comp_cid(comp, o) == KEEP:
            comp[o + COUNT_FIELD] = len(teams)
    for o in range(0, len(regs), M.REG):
        if M.reg_cid(regs, o) == KEEP:
            regs[o + COUNT_FIELD] = len(teams)

    lines = [
        l
        for l in lines
        if not (l.startswith("league ") and int(field(l, "cid")) in GONE)
    ]
    i = lines.index(keep_lines[0])
    lines[i] = set_field(
        set_field(lines[i], "clubs", str(len(teams))), "name", "Classic Clubs"
    )
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[ci]
    pairs = [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", field(conf, "slots"))]
    if any(g != GROUP for s, g in pairs if s in slots):
        raise SystemExit("the dropped slots are not in group %d" % GROUP)
    lines[ci] = set_field(
        conf,
        "slots",
        ",".join("%d:%d" % p for p in sorted(q for q in pairs if q[0] not in slots)),
    )

    raw["Competition"].write_bytes(pesdb.wesys_pack(bytes(comp), header["Competition"]))
    raw["CompetitionRegulation"].write_bytes(
        pesdb.wesys_pack(bytes(regs), header["CompetitionRegulation"])
    )
    raw["CompetitionEntry"].write_bytes(
        pesdb.wesys_pack(bytes(ents), header["CompetitionEntry"])
    )
    (world / "fl26world.txt").write_text(ending.join(lines) + ending, encoding="utf-8")

    got = pesdb.entry_rows(pesdb.wesys_unpack(raw["CompetitionEntry"].read_bytes()))
    counts = {
        c: sum(1 for r in got if r["comp"] == c and r["team"] != 0xFFFFFFFF)
        for c in (KEEP,) + GONE
    }
    print("entries now:", counts, "| backup", backup)


if __name__ == "__main__":
    main()
