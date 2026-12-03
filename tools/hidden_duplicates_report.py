"""The duplicated clubs that no menu shows: the hidden side of the 25 internal pairs.

    python tools/hidden_duplicates_report.py --world <world> [--out <file.md>]

The review of 2026-12-02 left 25 pairs of competitions whose two sides hold the same club names,
both with a cid below 256.  One side has a `league` line in the world -- it is the one the menus
show -- and the other has none, so nothing lists it: its clubs are in the tables, they take ids,
squads and tactics, and other competitions (cups, continental) still point at them, but no league
menu ever shows them.  This writes the list, pair by pair.
"""

import argparse
import collections
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb

PAIRS = [
    (93, 251),
    (94, 250),
    (110, 237),
    (88, 253),
    (89, 252),
    (59, 180),
    (26, 150),
    (38, 152),
    (105, 243),
    (81, 213),
    (60, 204),
    (80, 212),
    (62, 208),
    (63, 209),
    (83, 214),
    (50, 238),
    (96, 248),
    (98, 247),
    (99, 246),
    (108, 240),
    (87, 254),
    (107, 241),
    (104, 244),
    (106, 242),
    (109, 239),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--out", default="docs/research/fl27-hidden-clubs-20261203.md")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    ents = pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    )
    regs = pesdb.reg_rows(
        pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    )
    teams = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    name = {}
    for o in range(0, len(teams), 1532):
        name[int.from_bytes(teams[o + 8 : o + 12], "little")] = (
            teams[o + 0x170 : o + 0x170 + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
    by_comp = collections.defaultdict(list)
    for r in ents:
        if r["team"] not in (0, 0xFFFFFFFF):
            by_comp[r["comp"]].append(r["team"])
    reg_name = {}
    for r in regs:
        nm = (r["names"][0] or "").strip()
        if nm and r["comp"] not in reg_name:
            reg_name[r["comp"]] = nm
    lines = (world / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
    world_line = {}
    for l in lines:
        if l.startswith("league "):
            world_line[int(re.search(r"\bcid=(\d+)", l)[1])] = l

    out = [
        "# FL27 - clubes duplicados ocultos (2026-12-03)",
        "",
        "Los 25 pares de competiciones que dejó la revisión del 2026-12-02: los dos lados",
        "tienen los mismos nombres de club y los dos cids están por debajo de 256. Un lado",
        "tiene línea `league` en el mundo (el que ven los menús) y el otro no tiene ninguna,",
        "así que sus clubes existen en las tablas pero ninguna liga los muestra.",
        "",
    ]
    hidden_all, side_all, rows_out = set(), set(), collections.Counter()
    total_hidden = total_side = 0
    for a, b in PAIRS:
        vis, hid = (a, b) if a in world_line else (b, a)
        if hid in world_line or vis not in world_line:
            out.append("## %d / %d — fuera de lo esperado" % (a, b))
            continue
        side = by_comp[vis]
        hidden = by_comp[hid]
        twins = {name.get(t, ""): t for t in side}
        shared = set(hidden) & set(side)
        only = [t for t in hidden if t not in shared]
        total_side += len(side)
        total_hidden += len(only)
        hidden_all.update(only)
        side_all.update(hidden)
        nm = reg_name.get(vis) or reg_name.get(hid) or "?"
        out.append(
            "## %s — cid %d (visible, %d clubes) / cid %d (oculta, %d clubes)"
            % (nm, vis, len(side), hid, len(hidden))
        )
        out.append("")
        out.append("| Club oculto | id oculto | id visible |")
        out.append("|---|---|---|")
        for t in sorted(hidden, key=lambda x: name.get(x, "")):
            out.append(
                "| %s | %d | %s |"
                % (name.get(t, "?"), t, twins.get(name.get(t, ""), "—"))
            )
        out.append("")
    for r in ents:
        if r["team"] in side_all and r["comp"] not in {c for p in PAIRS for c in p}:
            rows_out[r["comp"]] += 1
    summary = [
        "- Pares: %d. Clubes por lado: %d. **Clubes ocultos: %d** (los otros 31 comparten id con"
        " el lado visible: el mismo equipo en las dos competiciones)."
        % (len(PAIRS), total_side, len(hidden_all)),
        "- Los clubes del lado oculto aparecen además en **%d filas de %d competiciones** de"
        " fuera del par (copas, continentales): la liga y la copa usan copias distintas del"
        " mismo club." % (sum(rows_out.values()), len(rows_out)),
        "- Por qué están ocultos: la competición oculta no tiene línea `league` en el mundo, así"
        " que no tiene slot ni fila en Select Team; sus clubes siguen en `Team.bin`, con sus"
        " plantillas y sus tácticas, y otras competiciones los apuntan, pero ninguna liga los"
        " enseña.",
        "",
    ]
    out = out[:7] + summary + out[7:]
    Path(args.out).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(
        "clubes por lado:",
        total_side,
        "| ocultos:",
        len(hidden_all),
        "| filas fuera del par:",
        sum(rows_out.values()),
        "en",
        len(rows_out),
        "competiciones",
    )
    print("escrito", args.out)


if __name__ == "__main__":
    main()
