"""Fix the spelling of the selection names of No-FIFA, CONIFA and Regional (groups 7, 8, 9).

    python tools/rename_selections.py --world <world> [--apply]

The names came in English or with a typo (Székelyfold, Basque Country, Falkland Islands...).  A
selection's name is in three places and all three change together: the world line, the
competition's name in CompetitionRegulation.bin and the team's name and abbreviation in
Team.bin.  Nothing else is touched.
"""

import argparse
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mkleague as M
import pesdb

M.CID_WIDE = True

GROUPS = (7, 8, 9)
NAME_LEN, ABBR_LEN = 70, 3
T_NAME, T_ABBR = 0x170, 0x372
# group -> the names to fix: English in a Spanish menu, or a typo
MAPS = {
    8: {
        "Székelyfold": "Székelyföld",
        "Basque Country": "País Vasco",
        "Brittany": "Bretaña",
        "Corsica": "Córcega",
        "Sicily": "Sicilia",
        "Sardinia": "Cerdeña",
        "Cornwall": "Cornualles",
        "Provence": "Provenza",
        "Two Sicilies": "Dos Sicilias",
        "South Ossetia": "Osetia del Sur",
        "Abkhazia": "Abjasia",
        "Northern Cyprus": "Chipre del Norte",
        "Greenland": "Groenlandia",
        "Western Sahara": "Sahara Occidental",
        "East Turkestan": "Turkestán Oriental",
        "Ryukyu Islands": "Islas Ryukyu",
        "West Papua": "Papúa Occidental",
        "Chagos Islands": "Islas Chagos",
        "Catalonia": "Cataluña",
        "Raetia": "Retia",
        "Chameria": "Camería",
        "Matabeleland": "Matabelelandia",
        "Heligoland": "Heligolandia",
    },
    7: {
        "Martinique": "Martinica",
        "Guadeloupe": "Guadalupe",
        "French Guiana": "Guayana Francesa",
        "Saint Martin": "San Martín",
        "Falkland Islands": "Islas Malvinas",
        "Zanzibar": "Zanzíbar",
        "Réunion": "Reunión",
        "Palau": "Palaos",
        "Hawaii": "Hawái",
    },
    9: {},
}


def abbr_of(name):
    plain = "".join(
        c
        for c in unicodedata.normalize("NFKD", name.upper())
        if c.isascii() and c.isalpha()
    )
    return (plain + "XXX")[:ABBR_LEN].encode("ascii")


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
    slots = dict(re.findall(r"(\d+):(\d+)", field(lines[ci], "slots")))
    group = {int(s) for s, g in slots.items() if int(g) in GROUPS}

    regs = bytearray(
        pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    )
    reg_header = (db / "CompetitionRegulation.bin").read_bytes()[:3]
    raw = bytearray(pesdb.wesys_unpack((db / "Team.bin").read_bytes()))
    team_header = (db / "Team.bin").read_bytes()[:3]
    pos = {}
    for o in range(0, len(raw), 1532):
        pos[int.from_bytes(raw[o + 8 : o + 12], "little")] = o
    first = {}
    for r in pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    ):
        if r["team"] != 0xFFFFFFFF:
            first.setdefault(r["comp"], r["team"])

    plan = []
    for i, l in enumerate(lines):
        if not l.startswith("league "):
            continue
        if int(field(l, "slot") or -1) not in group:
            continue
        g = int(slots.get(field(l, "slot"), -1))
        old = l.rsplit("name=", 1)[1]
        new = MAPS.get(g, {}).get(old)
        if new:
            plan.append(
                (i, l, int(field(l, "cid")), first.get(int(field(l, "cid"))), old, new, g)
            )
    print("renamed:", len(plan), "of", sum(len(m) for m in MAPS.values()))
    for p in plan:
        print("   group %d %-22s -> %s" % (p[6], p[4], p[5]))
    present = {l.rsplit("name=", 1)[1] for l in lines if l.startswith("league ")}
    missing = sorted(old for m in MAPS.values() for old, new in m.items()
                     if old not in present and new not in present)
    if missing:                          # already renamed is fine, gone is not
        raise SystemExit("not found: %s" % missing)
    if not args.apply:
        print("dry run: no file written")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("selection-names-" + stamp)
    backup.mkdir()
    for name in ("Team.bin", "CompetitionRegulation.bin"):
        shutil.copy2(db / name, backup / name)
    shutil.copy2(world / "fl26world.txt", backup / "fl26world.txt")

    for i, line, cid, tid, old, new, _ in plan:
        lines[i] = line[: line.rindex("name=")] + "name=" + new
        for o in range(0, len(regs), M.REG):
            if M.reg_cid(regs, o) != cid:
                continue
            if not regs[o + M.R_NAME : o + M.R_NAME + M.NAME_SLOT].split(b"\0")[0]:
                break                    # a regulation with no name: nothing to rename
            regs[o + M.R_NAME : o + M.R_NAME + NAME_LEN] = new.encode()[
                : NAME_LEN - 1
            ].ljust(NAME_LEN, b"\0")
            break
        o = pos[tid]
        raw[o + T_NAME : o + T_NAME + NAME_LEN] = new.encode()[: NAME_LEN - 1].ljust(
            NAME_LEN, b"\0"
        )
        raw[o + T_ABBR : o + T_ABBR + ABBR_LEN] = abbr_of(new)

    (world / "fl26world.txt").write_text(ending.join(lines) + ending, encoding="utf-8")
    (db / "CompetitionRegulation.bin").write_bytes(
        pesdb.wesys_pack(bytes(regs), reg_header)
    )
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(bytes(raw), team_header))
    print("written; backup", backup)


if __name__ == "__main__":
    main()
