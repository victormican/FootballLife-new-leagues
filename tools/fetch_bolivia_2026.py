r"""Collect the real 2026 Bolivian pyramid from Spanish Wikipedia.

    python tools/fetch_bolivia_2026.py

The source is explicit: División Profesional (16), the Copa Simón Bolívar national
phase (24 clubs in six groups of four) fed by the nine departmental associations
(72 declared, 69 effective after three withdrawals), and Copa Bolivia as a separate
cup. Writes tools/data/bolivia_2026.json.
"""

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "bolivia_2026.json")
UA = "FL27Research/1.0 (offline reconstruction; contact: local-user)"
API = "https://es.wikipedia.org/w/api.php"
PAGES = {
    "profesional": "Primera División de Bolivia 2026",
    "simon_bolivar": "Copa Simón Bolívar 2026 (Bolivia)",
}
WITHDRAWN = ("Nueva Trinidad", "Real Mapajo", "JU. VA.")


def api(page):
    url = (
        API
        + "?"
        + urllib.parse.urlencode(
            {
                "action": "parse",
                "page": page,
                "prop": "wikitext",
                "format": "json",
                "formatversion": "2",
            }
        )
    )
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as res:
                return json.load(res)["parse"]["wikitext"]
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 503) or attempt == 5:
                raise
            time.sleep(3 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 5:
                raise
            time.sleep(2 * (attempt + 1))


def label(text):
    m = re.search(r"\[\[([^|\]]+)(?:\|([^\]]+))?\]\]", text)
    if m:
        return (m.group(2) or m.group(1)).strip()
    m = re.search(r"'''([^']+)'''", text)
    return m.group(1).strip() if m else ""


def section(text, title):
    heads = list(re.finditer(r"^(=+)\s*([^=\n]+?)\s*\1\s*$", text, re.M))
    for i, h in enumerate(heads):
        if h.group(2).strip().lower() == title:
            end = len(text)
            for later in heads[i + 1 :]:
                if len(later.group(1)) <= len(h.group(1)):
                    end = later.start()
                    break
            return text[h.end() : end]
    raise SystemExit("missing section " + title)


def profesional_teams(text):
    part = section(text, "equipos participantes")
    out, seen = [], set()
    for row in re.split(r"\n\s*\|-", part):
        first = next((ln for ln in row.splitlines() if ln.startswith("|[[")), "")
        name = label(first)
        if name and name not in seen:
            seen.add(name)
            out.append(name)
    return out


def associations(text):
    part = section(text, "participantes")
    result, current, expect_club = [], None, False
    for line in part.splitlines():
        if "rowspan=" in line:
            links = re.findall(r"\[\[([^|\]]+)(?:\|([^\]]+))?\]\]", line)
            named = [
                (b or a).strip()
                for a, b in links
                if "(" in (b or a) and "Archivo" not in a and "Bandera" not in a
            ]
            if named:
                current = {"name": named[-1], "teams": [], "withdrawn": []}
                result.append(current)
            expect_club = False
            continue
        if current is None:
            continue
        if re.match(r"\|align=center\s*\|\s*(?:Primera|Provincial)", line):
            expect_club = True
            continue
        if not expect_club or not line.startswith("|"):
            continue
        name = label(line)
        expect_club = False
        if not name:
            continue
        if any(w in name for w in WITHDRAWN):
            current["withdrawn"].append(name)
        else:
            current["teams"].append(name)
    return result


def main():
    result = {
        "sources": {
            "pyramid": "https://es.wikipedia.org/wiki/Sistema_de_ligas_de_f%C3%BAtbol_de_Bolivia",
            "profesional": "https://es.wikipedia.org/wiki/"
            + urllib.parse.quote(PAGES["profesional"].replace(" ", "_")),
            "simon_bolivar": "https://es.wikipedia.org/wiki/"
            + urllib.parse.quote(PAGES["simon_bolivar"].replace(" ", "_")),
        },
        "pyramid": {
            "1": "División Profesional (16 clubs)",
            "2": "Copa Simón Bolívar national phase (24 clubs, 6 groups of 4, then octavos; champion promoted, runner-up plays the penultimate Primera club)",
            "3": "Nine departmental associations (Primera A and Torneo Provincial), 8 qualifiers each, 69 effective in 2026",
        },
        "note": "From 2027 the directly relegated Primera club enters Copa Simón Bolívar from its first phase (FBF circular 21/2026).",
        "profesional": {
            "title": PAGES["profesional"],
            "teams": profesional_teams(api(PAGES["profesional"])),
        },
        "simon_bolivar": {
            "title": PAGES["simon_bolivar"],
            "declared": 72,
            "effective": 69,
            "national_phase": {"teams": 24, "groups": 6, "per_group": 4},
            "associations": associations(api(PAGES["simon_bolivar"])),
        },
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("profesional", len(result["profesional"]["teams"]))
    for a in result["simon_bolivar"]["associations"]:
        print(
            "%-20s %d (+%d withdrawn)"
            % (a["name"], len(a["teams"]), len(a["withdrawn"]))
        )
    print("wrote", OUT)


if __name__ == "__main__":
    main()
