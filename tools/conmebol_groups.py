"""Post-build group items and Select Team folders for the merged CONMEBOL world.

    from conmebol_groups import annotate, apply

    recipe = annotate(recipe)
    pl = B.plan(recipe, base)
    B.build(pl, base, game, True)
    apply(pl, world_file, log)

`leaguebuilder` already writes `lphase`/`lpname` from `group_of`/`group_label`, but
`tools/argentina.apply` (country_rules) rewrites those keys and its own `confsub`
folders at the end of Build. This helper puts both back: Argentina's lines are
kept verbatim, our phase lines are regenerated from the plan, and the folders
are merged into one `confsub`/`confsubnames` pair with fresh folder ids.
"""

import re

import leaguebuilder as B

PHASE_KEYS = ("lphase", "lpname")
FOLDER_KEYS = ("confsub", "confsubnames")
ALL_KEYS = PHASE_KEYS + FOLDER_KEYS


def annotate(recipe):
    """Mark the groups of one division so Build emits their Competition Info items."""
    for L in recipe.get("leagues") or []:
        country, name = str(L.get("country", "")), L["name"]
        if country == "Colombia" and name.startswith("Primera C "):
            if name == "Primera C Especial":
                continue
            n = int(name.rsplit(" ", 1)[1])
            L["group_label"] = "Grupo %02d" % n
            if n > 1:
                L["group_of"] = "Primera C 01"
        elif country == "Brazil" and name.startswith("Brasileirao Serie D "):
            n = int(name.rsplit(" ", 1)[1])
            L["group_label"] = "Grupo A%d" % n
            if n > 1:
                L["group_of"] = "Brasileirao Serie D 01"
        elif country == "Chile" and name.startswith("Tercera B Chile "):
            L["group_label"] = "Zona Norte" if name.endswith("Norte") else "Zona Sur"
            if name.endswith("Sur"):
                L["group_of"] = "Tercera B Chile Norte"
        elif country == "Bolivia" and re.fullmatch(r"Copa Simon Bolivar [A-Z]", name):
            L["group_label"] = "Grupo %s" % name[-1]
            if name[-1] != "A":
                L["group_of"] = "Copa Simon Bolivar A"
        elif country == "Peru" and re.fullmatch(r"Liga 3 Peru [A-Z]", name):
            L["group_label"] = "Grupo %s" % name[-1]
            if name[-1] != "A":
                L["group_of"] = "Liga 3 Peru A"
        elif country == "Peru" and re.fullmatch(r"Copa Peru [A-Z]", name):
            L["group_label"] = "Grupo %s" % name[-1]
            if name[-1] != "A":
                L["group_of"] = "Copa Peru A"
        elif country == "Ecuador" and name.startswith("Segunda Categoria "):
            L["group_of"] = "Serie B"
            L["group_label"] = "Segunda Categoria"
        elif country == "Mexico" and name.startswith("Liga Premier "):
            series = name.rsplit(" ", 1)[-1]
            L["group_label"] = "Serie %s" % series[-1]
            if series == "B":
                L["group_of"] = "Liga Premier Serie A"
        elif country == "Usa" and name.startswith("United Premier Soccer League "):
            letter = name.rsplit(" ", 1)[-1]
            L["group_label"] = "Group %s" % letter
            if letter == "B":
                L["group_of"] = "United Premier Soccer League A"
        elif country == "Usa" and name.startswith("NPSL "):
            region = name[5:]
            L["group_label"] = region
            if region != "East":
                L["group_of"] = "NPSL East"
        elif country == "Usa" and name.startswith("USSL D2 "):
            division = name[8:-9]
            L["group_label"] = division
            if division != "Great Plains":
                L["group_of"] = "USSL D2 Great Plains Division"
    return recipe


def _parse_folders(lines):
    slots, folders = [], []
    for line in lines:
        if line.startswith("confsub slots="):
            for item in line.split("=", 1)[1].split(","):
                if ":" in item:
                    a, b = item.split(":", 1)
                    slots.append((int(a), int(b)))
        elif line.startswith("confsubnames "):
            for item in line.split(" ", 1)[1].split("|"):
                p = item.split(":", 3)
                if len(p) == 4:
                    folders.append((int(p[0]), int(p[1]), int(p[2]), p[3]))
    return slots, folders


def _new_folders(pl, first):
    """Folders of our countries; ids continue after Argentina's 1..14."""
    by = {L["name"]: L for L in pl.get("leagues") or []}
    slots, folds = [], []
    next_id = first

    def add(name, parent, cid, leagues):
        nonlocal next_id
        f = next_id
        next_id += 1
        folds.append((f, parent, cid or 0, name))
        for n in leagues:
            L = by.get(n)
            if L and L.get("slot", 255) < 1024:
                slots.append((L["slot"], f))
        return f

    brazil = [L["name"] for L in pl.get("leagues") or [] if L.get("country") == 146]
    add(
        "Campeonatos Estaduais",
        0,
        0,
        [n for n in brazil if n.startswith("Campeonato ")],
    )
    add(
        "Serie C",
        0,
        (by.get("Brasileirao Serie C") or {}).get("cid", 0),
        [n for n in brazil if n == "Brasileirao Serie C"],
    )
    add("Serie D", 0, 0, [n for n in brazil if n.startswith("Brasileirao Serie D ")])

    col = [L["name"] for L in pl.get("leagues") or [] if L.get("country") == 148]
    add(
        "Primera C Colombia",
        0,
        (by.get("Primera C Especial") or {}).get("cid", 0),
        [n for n in col if n.startswith("Primera C ")],
    )

    bol = add("Copa Simon Bolivar", 0, 0, [])
    for letter in "AB":
        host = "Copa Simon Bolivar %s" % letter
        if host in by:
            add("Grupo %s" % letter, bol, by[host]["cid"], [host])
    depts = add(
        "Asociaciones Departamentales", 0, 0, ["Torneo Nacional Interprovincial"]
    )
    for name in by:
        if name.startswith("Primera A "):
            dept = name[len("Primera A ") :]
            lower = "Primera B %s" % dept
            add(dept, depts, by[name]["cid"], [name] + ([lower] if lower in by else []))

    ecu = [L["name"] for L in pl.get("leagues") or [] if L.get("country") == 149]
    add(
        "Segunda Categoria",
        0,
        0,
        [n for n in ecu if n.startswith("Segunda Categoria ")],
    )

    if not any(
        n in by for n in ("Primera B Chile", "Primera Division Paraguay", "Liga FUTVE")
    ):
        return slots, folds

    chile = add("Chile", 0, 0, [])
    add(
        "Primera B",
        chile,
        (by.get("Primera B Chile") or {}).get("cid", 0),
        ["Primera B Chile"],
    )
    add(
        "Segunda Division",
        chile,
        (by.get("Segunda Division Chile") or {}).get("cid", 0),
        ["Segunda Division Chile"],
    )
    add(
        "Tercera",
        chile,
        0,
        ["Tercera A Chile", "Tercera B Chile Norte", "Tercera B Chile Sur"],
    )

    pry = add("Paraguay", 0, 0, [])
    add(
        "Primera Division",
        pry,
        (by.get("Primera Division Paraguay") or {}).get("cid", 0),
        ["Primera Division Paraguay"],
    )
    add(
        "Division Intermedia",
        pry,
        (by.get("Division Intermedia") or {}).get("cid", 0),
        ["Division Intermedia"],
    )
    add(
        "Primera B",
        pry,
        0,
        ["Primera B Metropolitana Paraguay", "Primera B Nacional Paraguay"],
    )
    add(
        "Primera C",
        pry,
        (by.get("Primera C Paraguay") or {}).get("cid", 0),
        ["Primera C Paraguay"],
    )
    add(
        "Interior UFI",
        pry,
        (by.get("Interior UFI") or {}).get("cid", 0),
        ["Interior UFI"],
    )

    ven = add("Venezuela", 0, 0, [])
    add("Liga FUTVE", ven, (by.get("Liga FUTVE") or {}).get("cid", 0), ["Liga FUTVE"])
    add("FUTVE 2", ven, (by.get("Liga FUTVE 2") or {}).get("cid", 0), ["Liga FUTVE 2"])
    add("FUTVE 3", ven, (by.get("Liga FUTVE 3") or {}).get("cid", 0), ["Liga FUTVE 3"])

    per = add("Peru", 0, 0, [])
    add("Liga 1", per, (by.get("Liga 1 Peru") or {}).get("cid", 0), ["Liga 1 Peru"])
    add("Liga 2", per, (by.get("Liga 2 Peru") or {}).get("cid", 0), ["Liga 2 Peru"])
    liga3 = add("Liga 3", per, 0, [])
    for letter in "AB":
        host = "Liga 3 Peru %s" % letter
        if host in by:
            add("Grupo %s" % letter, liga3, by[host]["cid"], [host])
    copa = add("Copa Perú", per, 0, [])
    for letter in "AB":
        host = "Copa Peru %s" % letter
        if host in by:
            add("Grupo %s" % letter, copa, by[host]["cid"], [host])

    mex = add("Mexico", 0, 0, [])
    add("Liga MX", mex, (by.get("Liga MX") or {}).get("cid", 0), ["Liga MX"])
    add(
        "Liga de Expansion MX",
        mex,
        (by.get("Liga de Expansion MX") or {}).get("cid", 0),
        ["Liga de Expansion MX"],
    )
    premier = add("Liga Premier", mex, 0, [])
    for series in "AB":
        host = "Liga Premier Serie %s" % series
        if host in by:
            add("Serie %s" % series, premier, by[host]["cid"], [host])

    us = add("USA", 0, 0, [])
    for name in (
        "USL Championship",
        "MLS Next Pro",
        "USL League One",
    ):
        add(name, us, (by.get(name) or {}).get("cid", 0), [name])
    upsl = add("United Premier Soccer League", us, 0, [])
    for letter in "AB":
        host = "United Premier Soccer League %s" % letter
        if host in by:
            add("Group %s" % letter, upsl, by[host]["cid"], [host])
    npsl = add("NPSL", us, 0, [])
    for region in ("East", "South", "West"):
        host = "NPSL %s" % region
        if host in by:
            add(region, npsl, by[host]["cid"], [host])
    add(
        "USSL Championship",
        us,
        (by.get("USSL Championship") or {}).get("cid", 0),
        ["USSL Championship"],
    )
    ussl = add("USSL D2", us, 0, [])
    for name in by:
        if name.startswith("USSL D2 "):
            add(name[8:-9], ussl, by[name]["cid"], [name])

    def europe_family(name):
        for prefix in (
            "EFL League One",
            "EFL League Two",
            "National League North",
            "National League South",
            "National League",
            "Championnat National",
            "2. Bundesliga",
            "3. Liga",
            "Liga Portugal 2",
        ):
            if name == prefix:
                return prefix
        rules = (
            ("Southern League Premier ", "Non-League Premier"),
            ("Northern Premier League Premier ", "Non-League Premier"),
            ("Isthmian League Premier", "Non-League Premier"),
            ("National 2 ", "National 2"),
            ("National 3 ", "National 3"),
            ("Regional 1 ", "Regional 1"),
            ("Regionalliga ", "Regionalliga"),
            ("Oberliga ", "Oberliga"),
            ("Serie C ", "Serie C"),
            ("Serie D ", "Serie D"),
            ("Prima Categoria ", "Prima Categoria"),
            ("Campeonato de Portugal ", "Campeonato de Portugal"),
            ("Liga 3 ", "Liga 3"),
            ("Primera Federacion ", "Primera Federacion"),
            ("Segunda Federacion ", "Segunda Federacion"),
            ("Tercera Federacion ", "Tercera Federacion"),
            ("Preferente ", "Regional Preferente"),
        )
        for prefix, folder in rules:
            if name.startswith(prefix):
                return folder
        return "Non-League Premier" if name.endswith(" Premier") else None

    for cid, country in (
        (204, "England"),
        (208, "France"),
        (210, "Germany"),
        (215, "Italy"),
        (228, "Portugal"),
        (236, "Spain"),
    ):
        root = add(country, 0, 0, [])
        families = {}
        for name in by:
            L = by[name]
            if L.get("country") != cid:
                continue
            folder = europe_family(name)
            if folder:
                families.setdefault(folder, []).append(name)
        for folder, names in sorted(families.items()):
            add(folder, root, by[names[0]].get("cid", 0), sorted(names))
    return slots, folds


def apply(pl, world_file, log=print):
    """Restore our phase lines after Argentina's rules and merge all Select Team folders."""
    with open(world_file, "r", encoding="utf-8", newline="") as f:
        ending = "\r\n" if "\r\n" in f.read(4096) else "\n"
        f.seek(0)
        lines = f.read().splitlines()

    phases = [line for line in lines if line.startswith(PHASE_KEYS)]
    slots, folds = _parse_folders(lines)
    next_id = max([f[0] for f in folds], default=0) + 1
    more_slots, more_folds = _new_folders(pl, next_id)
    slots += more_slots
    folds += more_folds

    for line in B.lphase_lines(pl):
        if line not in phases:
            phases.append(line)

    kept = [line for line in lines if not line.startswith(ALL_KEYS)]
    kept += phases
    kept.append("confsub slots=" + ",".join("%d:%d" % s for s in slots))
    kept.append("confsubnames " + "|".join(":".join(str(x) for x in f) for f in folds))

    with open(world_file, "w", encoding="utf-8", newline="") as f:
        f.write(ending.join(kept) + ending)
    log(
        "groups: %d phase line(s), %d folder(s), %d league(s) nested"
        % (len(phases), len(folds), len(slots))
    )
