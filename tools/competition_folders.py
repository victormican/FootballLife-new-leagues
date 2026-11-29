"""Select Team folders for competitions with multiple groups, not numeric levels."""

import collections
import re

import state_flags


def build(lines, plan):
    leagues = []
    for line in lines:
        if not line.startswith("league ") or " name=" not in line:
            continue
        head, name = line.split(" name=", 1)
        fields = dict(re.findall(r"(\w+)=(-?\d+)", head))
        if not all(k in fields for k in ("slot", "country", "tier", "cid")):
            continue
        row = {k: int(v) for k, v in fields.items()}
        if not 0 <= row["slot"] < 1024 or row["slot"] == 123 or row["tier"] <= 0:
            continue
        row["name"] = name
        leagues.append(row)
    by_slot = {row["slot"]: row for row in leagues}
    states = collections.defaultdict(list)
    for row in plan.get("leagues", []):
        if row.get("state_level") and row.get("slot") in by_slot:
            label = re.sub(r"\s+A[234]$", "", row["name"])
            label = label.removeprefix("Campeonato ")
            states[label].append(by_slot[row["slot"]])
    state_slots = {row["slot"] for rows in states.values() for row in rows}
    subs, folders = {}, {}

    def add(name, parent, cid, rows):
        fid = len(folders) + 1
        if fid > 1023:
            raise ValueError("Too many competition folders")
        label = name.replace("|", "/").encode("utf-8")[:47].decode("utf-8", "ignore")
        folders[fid] = (parent, cid, label)
        for row in rows:
            subs[row["slot"]] = fid
        return fid

    if states:
        root = add("Estatales", 0, state_flags.BRAZIL_CID, [])
        for label, rows in sorted(states.items()):
            if len(rows) == 1:
                subs[rows[0]["slot"]] = root
            else:
                uf = state_flags.uf_of_label(label)
                add("Campeonato " + label, root, state_flags.STATE_CID[uf], rows)

    candidates = collections.defaultdict(list)
    for row in leagues:
        if row["slot"] in state_slots:
            continue
        name = row["name"]
        stem = re.sub(
            r"\s+(?:Grupo|Group|Gr\.?|Zona|Zone|Groupe|Girone|Gruppe)\s+[\w-]+$",
            "",
            name,
            flags=re.IGNORECASE,
        )
        if stem == name:
            stem = re.sub(
                r"\s+(?:\d{1,2}|[A-Z]|North|South|East|West|Central|Nord|Sud)$",
                "",
                name,
            )
        if stem == name:
            stem = re.sub(r"\s+(?:Beyaz|Kırmızı|\d+\.) Grup$", "", name)
        if stem != name:
            candidates[(row["country"], row["tier"], stem)].append(row)

    for (country, tier, stem), rows in sorted(candidates.items()):
        for row in leagues:
            plain = row["name"].removesuffix(" (Argentina)")
            if (row["country"], row["tier"], plain) == (country, tier, stem):
                if row["slot"] not in state_slots and row not in rows:
                    rows.append(row)
        if len(rows) < 2:
            continue
        rows = [row for row in rows if row["slot"] not in subs]
        if len(rows) < 2:
            continue
        add(stem, 0, min(row["cid"] for row in rows), rows)
    return subs, folders


def apply(plan, world_file, log=print, base=None):
    with open(world_file, encoding="utf-8-sig", newline="") as f:
        text = f.read()
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    subs, folders = build(lines, plan)
    kept = [
        line for line in lines if not line.startswith(("confsub ", "confsubnames "))
    ]
    kept.append(
        "confsub slots=" + ",".join("%d:%d" % item for item in sorted(subs.items()))
    )
    kept.append(
        "confsubnames "
        + "|".join(
            "%d:%d:%d:%s" % (fid, parent, cid, name)
            for fid, (parent, cid, name) in sorted(folders.items())
        )
    )
    with open(world_file, "w", encoding="utf-8", newline="") as f:
        f.write(ending.join(kept) + ending)
    log(
        "competition folders: %d folders, %d grouped leagues; single leagues at country root"
        % (len(folders), len(subs))
    )
    return len(folders), 0
