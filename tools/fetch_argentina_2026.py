r"""Collect the 2026 Argentine pyramid's participants from Spanish Wikipedia.

    python tools/fetch_argentina_2026.py

Writes tools/data/argentina_2026.json with the teams listed in each competition's
"Equipos participantes" (or equivalent) section, plus the published edition size.
"""

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "argentina_2026.json")
UA = "FL27Research/1.0 (offline reconstruction; contact: local-user)"
API = "https://es.wikipedia.org/w/api.php"

PAGES = {
    "primera": "Campeonato de Primera División 2026 (Argentina)",
    "nacional": "Campeonato de Primera Nacional 2026",
    "primera_b": "Campeonato de Primera B 2026 (Argentina)",
    "primera_c": "Campeonato de Primera C 2026 (Argentina)",
    "federal_a": "Torneo Federal A 2026",
    "regional": "Torneo Regional Federal Amateur 2026",
}


def api(params):
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as res:
                return json.load(res)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 503) or attempt == 5:
                raise
            time.sleep(3 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 5:
                raise
            time.sleep(2 * (attempt + 1))


def teams_from_section(wikitext, deep=False):
    heads = list(re.finditer(r"^==+\s*([^=\n]+?)\s*==+\s*$", wikitext, re.M))
    section = ""
    for i, h in enumerate(heads):
        if "participante" in h.group(1).lower() or h.group(1).strip().lower() in (
            "equipos",
            "clubes",
        ):
            if deep:
                end = next(
                    (
                        x.start()
                        for x in heads[i + 1 :]
                        if x.group(1).strip().lower()
                        in ("formato", "etapa clasificatoria", "etapa final")
                    ),
                    len(wikitext),
                )
            else:
                end = heads[i + 1].start() if i + 1 < len(heads) else len(wikitext)
            section = wikitext[h.end() : end]
            break
    if not section:
        return []
    names, seen = [], set()
    for row in re.split(r"\n\s*\|-", section):
        m = re.search(r"\[\[([^|\]]+)(?:\|([^\]]+))?\]\]", row)
        if not m:
            continue
        target, label = m.group(1).strip(), (m.group(2) or m.group(1)).strip()
        if target.lower().startswith(
            ("estadio", "ciudad", "provincia", "argentina", "equipo")
        ):
            continue
        if label in seen:
            continue
        seen.add(label)
        names.append(label)
    return names


def main():
    result = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            result = json.load(f)
    for key, title in PAGES.items():
        if result.get(key, {}).get("teams"):
            continue
        try:
            d = api(
                {
                    "action": "parse",
                    "page": title,
                    "prop": "wikitext",
                    "format": "json",
                    "formatversion": 2,
                }
            )
        except urllib.error.HTTPError as e:
            print(key, "retry later", e.code)
            break
        text = d["parse"]["wikitext"]
        teams = teams_from_section(text, deep=(key == "regional"))
        declared = re.search(
            r"equipos\s*=\s*(\d+)|n[_\s]?equipos\s*=\s*(\d+)|N[°º]\s*de\s*equipos\s*=\s*(\d+)",
            text,
            re.I,
        )
        result[key] = {
            "title": title,
            "teams": teams,
            "declared": int(next((x for x in declared.groups() if x), 0))
            if declared
            else 0,
        }
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        print(key, len(teams), result[key]["declared"])
        time.sleep(2.0)
    print("saved", OUT)


if __name__ == "__main__":
    main()
