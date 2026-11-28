"""Build the final Colombian Primera C (219 clubs) from three sources.

Sources: GigaPack's Primera C, our 2026 Wikipedia groups and Ligas.xlsx (Colombia).
Primera D is only documented as a draft: it is NOT added to the world.
Run: python tools/build_colombia_cd_data.py
"""

import collections
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "tools", "data")
PC_SRC = os.path.join(DATA, "primera_c_2026.json")
PLAN = os.path.join(ROOT, "out", "world-combined", "leaguebuilder-plan.json")
XLSX = os.path.join(os.path.dirname(ROOT), "Descargas", "Ligas.xlsx")
OUT = os.path.join(DATA, "colombia_cd_final.json")
REPORT = os.path.join(ROOT, "out", "colombia_cd_report.txt")
FILLER = {
    "fc",
    "f",
    "c",
    "cd",
    "club",
    "de",
    "la",
    "el",
    "the",
    "deportivo",
    "futbol",
    "sport",
}
FORCED_C = ["Uniautonóma F. C.", "Universitario de Popayán", "Girardot F. C."]
TOTAL_C = 219


def clean(name):
    s = str(name or "")
    s = re.sub(r"\[[^\]]*\]", "", s)
    s = re.sub(r"^15px\|Escudo de\s*", "", s)
    return re.sub(r"\s+", " ", s).strip()


def key(name):
    s = (
        unicodedata.normalize("NFKD", clean(name))
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    s = re.sub(r"[^a-z0-9]+", " ", s)
    words = [w for w in s.split() if w not in FILLER]
    return " ".join(words) if words else s.strip()


def excel_colombia():
    import xlsx_read

    if not os.path.exists(XLSX):
        alt = os.path.join(r"C:\Users\viarm\Downloads", "Ligas.xlsx")
        rows = xlsx_read.read_sheet(alt, "Colombia")
    else:
        rows = xlsx_read.read_sheet(XLSX, "Colombia")
    return [clean(r["A"]) for r in rows[1:] if r.get("A")]


def main():
    pc = json.load(open(PC_SRC, encoding="utf-8"))
    plan = json.load(open(PLAN, encoding="utf-8"))
    col = [L for L in plan["leagues"] if L.get("country") == 148]
    by_name = {L["name"]: L for L in col}
    especial = list(by_name["Primera C Especial"]["club_names"])
    giga_c = list(by_name["Primera C"]["club_names"])
    excel = excel_colombia()

    esp_keys = {key(n) for n in especial}
    created = {key(n) for L in plan["leagues"] for n in (L.get("club_names") or [])}

    c_groups = []
    removed = []
    seen = set(esp_keys)
    for g in pc["groups"]:
        teams = []
        for raw in g["teams"]:
            name = clean(raw)
            k = key(name)
            if k in esp_keys:
                removed.append((g["group"], name, "Primera C Especial"))
            elif k in seen:
                removed.append((g["group"], name, "duplicado"))
            else:
                seen.add(k)
                teams.append(name)
        c_groups.append(
            {
                "group": g["group"],
                "zone": g["zone"],
                "target": len(g["teams"]),
                "teams": teams,
            }
        )

    def place(name, source, log):
        """Put a club in the group with the lowest occupancy; never repeat a name."""
        k = key(name)
        if k in seen:
            return None
        group = min(
            c_groups, key=lambda g: (len(g["teams"]) / g["target"], len(g["teams"]))
        )
        group["teams"].append(name)
        seen.add(k)
        log.append((group["group"], name))
        return group["group"]

    added_forced = []
    for name in FORCED_C:
        place(name, "user", added_forced)

    added_giga = []
    for name in giga_c:
        if sum(len(g["teams"]) for g in c_groups) >= TOTAL_C:
            break
        place(name, "giga", added_giga)

    added_excel = []
    for name in excel:
        if sum(len(g["teams"]) for g in c_groups) >= TOTAL_C:
            break
        place(name, "excel", added_excel)

    total_c = sum(len(g["teams"]) for g in c_groups)
    if total_c != TOTAL_C:
        raise SystemExit("Primera C must have %d clubs, got %d" % (TOTAL_C, total_c))
    all_c = [n for g in c_groups for n in g["teams"]]
    if len({key(n) for n in all_c}) != TOTAL_C:
        raise SystemExit("Primera C has duplicate club names")

    # Draft only: clubs left over are a candidate pool, not a set of leagues.
    draft = []
    for name in excel:
        k = key(name)
        if k in seen or k in created:
            continue
        seen.add(k)
        draft.append(name)

    counter = collections.Counter(key(n) for n in excel)
    dubious = sorted({n for n in excel if counter[key(n)] > 1})
    wiki_only = sorted(
        {
            clean(t)
            for g in pc["groups"]
            for t in g["teams"]
            if key(t) not in {key(n) for n in excel}
            and key(t) not in esp_keys
            and key(t) not in {key(n) for n in FORCED_C}
        }
    )

    json.dump(
        {
            "source": {
                "primera_c": pc["source"],
                "excel": XLSX
                if os.path.exists(XLSX)
                else r"C:\Users\viarm\Downloads\Ligas.xlsx",
            },
            "status": "primera_c_installed; primera_d_draft_not_installed",
            "primera_c": {"groups": c_groups, "total": total_c},
            "added": {
                "forced": added_forced,
                "giga": added_giga,
                "excel": added_excel,
            },
            "primera_d": {
                "status": "draft_not_installed",
                "candidates": draft,
                "total": len(draft),
            },
            "especial": especial,
            "giga_primera_c": giga_c,
            "forced": FORCED_C,
        },
        open(OUT, "w", encoding="utf-8"),
        ensure_ascii=False,
        indent=1,
    )

    lines = ["Primera C final: %d clubs in %d groups" % (total_c, len(c_groups)), ""]
    for g in c_groups:
        lines.append(
            "Primera C %02d (%d): %s"
            % (g["group"], len(g["teams"]), ", ".join(g["teams"]))
        )
    lines += ["", "Bajas de nuestros grupos", ""]
    lines += ["  G%02d  %-40s -> %s" % r for r in removed]
    lines += ["", "Altas obligatorias pedidas por el usuario", ""]
    lines += ["  G%02d  %s" % a for a in added_forced]
    lines += ["", "Altas desde la Primera C de GigaPack", ""]
    lines += ["  G%02d  %s" % a for a in added_giga]
    lines += ["", "Altas desde Ligas.xlsx (pestaña Colombia)", ""]
    lines += ["  G%02d  %s" % a for a in added_excel]
    lines += ["", "Primera C Especial (se conserva, sin duplicar)", ""]
    lines += ["  " + n for n in especial]
    lines += ["", "Duplicados normalizados en el Excel (%d)" % len(dubious), ""]
    lines += ["  " + n for n in dubious]
    lines += ["", "Nombres de la wiki ausentes en el Excel (%d)" % len(wiki_only), ""]
    lines += ["  " + n for n in wiki_only]
    lines += [
        "",
        "Proyecto Primera D (NO instalado): %d candidatos del Excel" % len(draft),
        "",
    ]
    lines += ["  " + n for n in draft]
    open(REPORT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("wrote", OUT)
    print("wrote", REPORT)
    print("C", total_c, "draft D", len(draft), "groups", len(c_groups))


if __name__ == "__main__":
    main()
