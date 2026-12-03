"""Selecciones Sub: group -> confederation -> Sub-15 / Sub-17 / Sub-20 / Sub-23.

    python tools/sub_confederations.py --world <world> [--apply]

The 853 youth competitions of group 10 (Selecciones Sub) are laid out one country at a time:
the group opened on 214 country rows of four leagues.  The confederation is in Country.bin (+5:
2 UEFA, 3 AFC, 4 CONMEBOL, 5 CAF, 6 CONCACAF, 7 OFC), so each slot is given a menu country of
its confederation (370..375, named in `confnames`) and a folder of its age group (`confsub` /
`confsubnames`, 400..423, four per confederation).  The loader then shows six confederations and,
inside each, the four age groups, with that confederation's selections under them.

Nothing in the tables changes: the leagues, their names and their teams stay as they are.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb

GROUP = 10
COUNTRY_REC = 1420
CONF_FIELD = 5
CATEGORIES = ("Sub-15", "Sub-17", "Sub-20", "Sub-23")
# Country.bin confederation -> (name, emblem), in the order the rows are wanted
CONF = {
    2: ("UEFA", 9900),
    4: ("CONMEBOL", 9901),
    5: ("CAF", 9904),
    3: ("AFC", 9903),
    6: ("CONCACAF", 9902),
    7: ("OFC", 9905),
}
FOLDER_BASE = 400


def field(line, key):
    m = re.search(r"\b%s=(\S*)" % key, line)
    return m.group(1) if m else ""


def set_field(line, key, value):
    m = re.search(r"\b%s=(\S*)" % key, line)
    return line[: m.start(1)] + value + line[m.end(1) :]


def pairs(text):
    return [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", text or "")]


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

    country = bytearray(pesdb.wesys_unpack((db / "Country.bin").read_bytes()))
    conf_of = {}
    for o in range(0, len(country), COUNTRY_REC):
        conf_of[o // COUNTRY_REC] = country[o + CONF_FIELD]
    senior = {}  # a country whose Country.bin row has no code: its senior leagues
    for l in lines:
        if l.startswith("league ") and "Sub-" not in l:
            m1 = re.search(r"\bcountry=(\d+)", l)
            m2 = re.search(r"\bconf=(\d+)", l)
            if m1 and m2 and int(m2.group(1)):
                senior.setdefault(int(m1.group(1)), int(m2.group(1)))

    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[ci]
    slots = dict(pairs(field(conf, "slots")))
    countries = dict(pairs(field(conf, "countries")))
    youth = [s for s, g in slots.items() if g == GROUP]
    league = {}
    for l in lines:
        if l.startswith("league ") and int(field(l, "slot") or -1) in slots:
            league.setdefault(int(field(l, "slot")), l)

    cnames = [x for x in lines[next(i for i, l in enumerate(lines) if l.startswith("confnames "))][10:].split("|") if ":" in x]
    used_ids = {int(x.split(":")[0]) for x in cnames} | set(countries.values())
    embs = next((l for l in lines if l.startswith("confctryemb ")), "")
    used_ids |= {int(a) for a, _ in pairs(embs.split(" ", 1)[1] if embs else "")}
    menu_id = {}
    for code in CONF:
        i = 300
        while i in used_ids:
            i += 1
        used_ids.add(i)
        menu_id[code] = i

    plan, skipped, drop = {}, [], []
    for s in youth:
        row = league.get(s)
        if row and int(field(row, "clubs")) == 0:   # a header row, not a selection
            drop.append(s)
            continue
        name = row and re.search(r"\bname=(.*)$", row)
        cat = next(
            (k for k, c in enumerate(CATEGORIES) if name and name.group(1).endswith(c)),
            None,
        )
        real = int(field(row, "country")) if row else None
        # the world's senior leagues carry the confederation Country.bin does not always hold
        code = senior.get(real)
        if code not in CONF:
            code = conf_of.get(real)
        if cat is None or code not in CONF:
            skipped.append((s, real, name.group(1) if name else "?"))
            continue
        menu, emblem = menu_id[code], CONF[code][1]
        folder = FOLDER_BASE + code * 4 - 8 + cat
        plan[s] = (menu, folder)
    print(
        "youth leagues:",
        len(youth),
        "| laid out:",
        len(plan),
        "| skipped:",
        skipped[:5],
    )
    if skipped:
        raise SystemExit("cannot place every youth league")
    used = {
        f
        for _, f in pairs(
            next(l for l in lines if l.startswith("confsub ")).split("slots=", 1)[1]
        )
    }
    named = {
        int(x.split(":")[0])
        for x in next(l for l in lines if l.startswith("confsubnames "))[13:].split("|")
        if ":" in x
    }
    new_folders = {f for _, f in plan.values()}
    if new_folders & (used | named):
        raise SystemExit(
            "folder ids already used: %s" % sorted(new_folders & (used | named))
        )
    if len(new_folders) != len(CONF) * len(CATEGORIES):
        raise SystemExit(
            "expected %d folders, got %d"
            % (len(CONF) * len(CATEGORIES), len(new_folders))
        )
    if not args.apply:
        print("dry run: no file written;", len(new_folders), "folders")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("sub-confederations-" + stamp)
    backup.mkdir()
    shutil.copy2(world / "fl26world.txt", backup / "fl26world.txt")

    slots = {s: g for s, g in slots.items() if s not in drop}
    lines[ci] = set_field(
        conf, "slots", ",".join("%d:%d" % p for p in sorted(slots.items()))
    )
    conf = lines[ci]
    countries = {s: c for s, c in countries.items() if s not in plan and s not in drop}
    for s, (menu, _) in plan.items():
        countries[s] = menu
    lines[ci] = set_field(
        conf, "countries", ",".join("%d:%d" % p for p in sorted(countries.items()))
    )

    sub_i = next(i for i, l in enumerate(lines) if l.startswith("confsub "))
    subs = pairs(lines[sub_i].split("slots=", 1)[1])
    subs = [(s, f) for s, f in subs if s not in plan]
    subs += [(s, f) for s, (_, f) in plan.items()]
    lines[sub_i] = "confsub slots=" + ",".join("%d:%d" % p for p in sorted(subs))

    sn_i = next(i for i, l in enumerate(lines) if l.startswith("confsubnames "))
    names = [x for x in lines[sn_i][13:].split("|") if x]
    have = {int(x.split(":")[0]) for x in names}
    for code, (label, emblem) in sorted(CONF.items()):
        for k, cat in enumerate(CATEGORIES):
            folder = FOLDER_BASE + code * 4 - 8 + k
            if folder not in have:
                names.append("%d:0:%d:%s" % (folder, emblem, cat))
    lines[sn_i] = "confsubnames " + "|".join(names)

    cn_i = next(i for i, l in enumerate(lines) if l.startswith("confnames "))
    cnames = [x for x in lines[cn_i][10:].split("|") if ":" in x]
    have = {int(x.split(":")[0]) for x in cnames}
    for code, (label, _) in CONF.items():
        menu = menu_id[code]
        if menu not in have:
            cnames.append("%d:%s/%s" % (menu, label, label))
    lines[cn_i] = "confnames " + "|".join(
        sorted(cnames, key=lambda x: int(x.split(":")[0]))
    )

    emb = next((l for l in lines if l.startswith("confctryemb ")), None)
    table = dict(pairs(emb.split(" ", 1)[1])) if emb else {}
    for code, (label, emblem) in CONF.items():
        table[menu_id[code]] = emblem
    line = "confctryemb " + "|".join("%d:%d" % p for p in sorted(table.items()))
    if emb:
        lines[lines.index(emb)] = line
    else:
        lines.insert(cn_i + 1, line)

    (world / "fl26world.txt").write_text(ending.join(lines) + ending, encoding="utf-8")
    print("written; backup", backup)


if __name__ == "__main__":
    main()
