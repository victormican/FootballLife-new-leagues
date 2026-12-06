r"""python build_inventory_md.py

Build docs/research/fl27-inventory-20261205.md from the 2026-12-03 cup CSV
(131 lines) and the current world's ccup CSV (336 lines).  The current
cups_inventory.py output is docs/research/fl27-cups-inventory-20261203/ccups.csv.
"""

import csv, collections, shutil
from pathlib import Path

BASE = Path("docs/research/fl27-cups-inventory-20261203")
OUT = Path("docs/research/fl27-inventory-20261205.md")
OUTDIR = Path("docs/research/fl27-inventory-20261205")
old = list(csv.DictReader(open(BASE / "ccups-20261203.csv", encoding="utf-8")))
new = list(csv.DictReader(open(BASE / "ccups.csv", encoding="utf-8")))
old_ids = {r["rid"] for r in old}
new_ids = {r["rid"] for r in new}
added = [r for r in new if r["rid"] not in old_ids]
removed = [r for r in old if r["rid"] not in new_ids]


def cat(n):
    s = n.lower()
    if "sub-15" in s:
        return "Mundial Sub-15"
    if any(k in s for k in ("sub-17", "sub-20", "u17", "u19", "u20", "u21", "u23", "u-23", "toulon")):
        return "Juveniles Sub-17/19/20/21/23"
    if "world cup 2026" in s or "mundial 2026" in s:
        return "Mundial 2026 y clasificatorios"
    if "euro 2028" in s:
        return "Euro 2028"
    if "afcon 2027" in s or "africa cup of nations 2027" in s:
        return "AFCON 2027"
    if "asian cup" in s:
        return "Asian Cup 2027"
    if "gold cup" in s:
        return "Gold Cup 2027"
    if "copa america" in s:
        return "Copa America 2027"
    if "arab cup" in s:
        return "FIFA Arab Cup"
    if "nations league" in s:
        return "Nations League (selecciones)"
    if any(
        k in s
        for k in (
            "concacaf",
            "leagues cup",
            "caribbean",
            "central american",
            "mls cup",
            "cfu",
        )
    ):
        return "CONCACAF (clubes)"
    if "ofc" in s:
        return "OFC"
    if any(k in s for k in ("afc", "asean", "shopee")):
        return "AFC / ASEAN"
    if "uefa" in s:
        return "UEFA"
    if s.startswith("copa do brasil"):
        return "Copa do Brasil 126"
    if s.startswith("copa "):
        return "Copas estatales/regionales Brasil"
    return "Otros / domesticas"


groups = collections.defaultdict(list)
for r in added:
    groups[cat(r["name"])].append(r)

OUTDIR.mkdir(parents=True, exist_ok=True)
shutil.copy2(BASE / "ccups.csv", OUTDIR / "ccups.csv")

lines = []
A = lines.append
A("# FL27 - inventario de copas (2026-12-05)")
A("")
A("Fuente: `fl26world.txt` lineas `ccup` + `Competition`/`CompetitionRegulation`. ")
A("CSV completo: `docs/research/fl27-inventory-20261205/ccups.csv` (336 lineas).")
A("")
A("## Resumen")
A("")
A("- **336 copas `ccup`** en el mundo actual.")
A("- **131 nativas** en el inventario del 2026-12-03.")
A("- **207 lineas nuevas/creadas** desde entonces.")
A(
    f"- **{len(removed)} lineas antiguas sustituidas**: {', '.join(r['name'] for r in removed) or 'ninguna'}."
)
A(
    "- **8 copas `tcup` creadas**: repechaje 58180-58182, AFC quinta 58184, CONCACAF primera 58187, Intercontinental 58188, Campeones Cup 58189 y finales de la Pro League 58195."
)
A("- **1 `tcup` nativa**: Finalissima 2115.")
A("")
A("## Nativo (`ccup`, 131)")
A("")
A("### Clubes continentales (12)")
A("")
for n in ["CAF Champions League", "CAF Confederation Cup", "AFC Champions League Two",
          "AFC Challenge League", "Copa Sudamericana", "CONCACAF Champions Cup",
          "CFU Club Shield", "Leagues Cup", "Caribbean Cup", "Central American Cup",
          "OFC Champions League", "FIFA Club World Cup"]:
    A(f"- {n}")
A("")
A("### Selecciones absolutas (5)")
A("")
for n in ["UEFA Nations League", "Concacaf Nations League", "Concacaf Gold Cup",
          "ASEAN Cup", "Finalissima"]:
    A(f"- {n}")
A("")
A("### Domesticas y juveniles (114)")
A("")
A("- Copas domesticas, copas de liga, play-offs de ascenso/descenso y copas U17/U18/U19 (Premier League U19, Bundesliga U19, Primavera, PSL Development, etc.).")
A("- Lista completa en `docs/research/fl27-inventory-20261205/ccups.csv`.")
A("")
A("## Creado (`ccup`, 207)")
A("")
for name in sorted(groups):
    rows = groups[name]
    A(f"### {name} ({len(rows)})")
    A("")
    for r in sorted(rows, key=lambda x: x["name"]):
        A(f"- {r['name']} (`{r['rid']}`)")
    A("")
A("## `tcup` creadas")
A("")
for rid, name in [
    (58180, "Repechaje intercontinental - semifinales"),
    (58181, "Repechaje intercontinental - final A"),
    (58182, "Repechaje intercontinental - final B"),
    (58184, "AFC World Cup 2026 Fifth Round"),
    (58187, "CONCACAF World Cup 2026 First Round"),
    (58188, "FIFA Intercontinental Cup"),
    (58189, "Campeones Cup"),
    (58195, "OFC Pro League Finals"),
]:
    A(f"- {name} (`{rid}`)")
A("")
A("## `tcup` nativa")
A("")
A("- Finalissima (`2115`)")
A("")
A("## Nativas sin linea `ccup` (principales)")
A("")
A("- UEFA: Champions League, Europa League, Conference League, Supercopa de Europa.")
A("- CONMEBOL: Copa Libertadores, Recopa Sudamericana, Copa America 2024.")
A("- AFC: AFC Champions League Elite, Asian Cup 2024.")
A("- CAF: AFCON 2025.")
A("- CONCACAF: Gold Cup 2025.")
A("- FIFA: FIFA Club World Cup (`ccup 2224`), Mundial 2026 (`ccup 34`).")
A("")
A("## Modificadas")
A("")
A("- CAF Champions League y Confederation Cup: 16 clubes / 4 grupos / KO de 8.")
A(
    "- CONCACAF Champions, Leagues Cup, Caribbean, Central American, MLS Cup y placement cups."
)
A("- AFC Challenge League y ACL2: formatos reales.")
A(
    "- AFCON 2027, Euro 2028, Asian Cup 2027, Gold Cup 2027, Copa America 2027, OFC Nations 2028, FIFA Arab Cup."
)
A("- AFCON 2027: clasificatorio 48/12 en una edicion 2026, cada 2 anos; final 2027/2029.")
A("- Asian Cup 2027: 18 directos + 6 del clasificatorio 24/6 (feed 9, regla 23); cada 4 anos.")
A("- OFC Nations 2028: 7 directos + ganador del clasificatorio 4/1 (2745/3769); cada 4 anos.")
A("- OFC Champions League 2026: 8 clubes, 2 grupos, KO de 4; sin plaza FIFA.")
A("- OFC Pro League 2027: 8 franquicias, split/finales, plaza ICC/CWC; 4 copias borradas.")
A("- Copas estatales/regionales de Brasil: 25 (24 estatales de 8 clubes, 2 grupos y KO de 4; Copa Verde de 16 clubes, 4 grupos).")
A("- Copa do Brasil 2026/27: 126 equipos en dos fases, 12 copas regionales (106 clubes: 10 de 9 y 2 de 8, KO a partido unico) y una final de 32 (20 de la Serie A + los 12 campeones regionales).")
A("- Mundial 2026: 48 equipos, clasificatorios, repechaje y deduplicacion de paths.")
A("")
A("## Pendientes de este inventario")
A("")
A("- Youth League, Libertadores Sub-20, U20 Intercontinental y las 48 ligas U19.")
A("- UEFA U21, AFC U23, CONMEBOL Pre-Olympic y OFC U23.")
A("- Periodicidad de los clasificatorios del Mundial, la Euro y la Copa Oro para 2030+.")
A("- Rankings: hook nativo, Liga Master y base completa de clubes.")
A("- Validar el split y la final de la Pro League, y los nuevos clasificatorios en carrera.")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(
    "written",
    OUT,
    "lines",
    len(lines),
    "added",
    len(added),
    "groups",
    {k: len(v) for k, v in sorted(groups.items())},
)
