r"""Collect the 2027 Argentine pyramid from Ligas Argentinas' own dataset.

    python tools/fetch_argentina_2027.py

The season page renders only the first division's clubs in HTML. The hydrate payload
embedded in the site's JS chunk carries every club's `historia` (level per year) and
`afiliacion` (1/3 direct = Metropolitana, 2 indirect = Federal, 0 = provincial), so
the two branches of the 2027 pyramid can be reconstructed exactly as the source
publishes them. Writes tools/data/argentina_2027.json.
"""

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "argentina_2027.json")
PAGE = "https://ligasargentinas.com.ar/2027"
UA = "FL27Research/1.0 (offline reconstruction; contact: local-user)"

# level, branch -> source's division name. Level 1/2 are shared by both branches;
# afiliacion splits their clubs, which is kept in the JSON as well.
DIVISIONS = {
    (1, None): "Liga Profesional",
    (2, None): "Primera Nacional",
    (3, "metro"): "Primera B Metropolitana",
    (3, "federal"): "Torneo Federal A",
    (4, "metro"): "Primera C",
    (4, "federal"): "Torneo Argentino del Interior",
    (5, "metro"): "Torneo Promocional Amateur",
    (5, "federal"): "Regional Federal Amateur",
    (6, "federal"): "Ligas Regionales",
}


def get(url):
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as res:
                return res.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 503) or attempt == 5:
                raise
            time.sleep(3 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 5:
                raise
            time.sleep(2 * (attempt + 1))


def js_string(raw):
    """Decode the body of a JS single-quoted string literal."""
    out = []
    i = 0
    while i < len(raw):
        c = raw[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        n = raw[i + 1]
        i += 2
        if n == "x":
            out.append(chr(int(raw[i : i + 2], 16)))
            i += 2
        elif n == "u":
            out.append(chr(int(raw[i : i + 4], 16)))
            i += 4
        elif n == "n":
            out.append("\n")
        elif n == "r":
            out.append("\r")
        elif n == "t":
            out.append("\t")
        else:
            out.append(n)
    return "".join(out)


def dataset():
    html = get(PAGE)
    scripts = re.findall(r'/static/js/[^"\']+\.js', html)
    for path in scripts:
        js = get("https://ligasargentinas.com.ar" + path)
        marker = 'JSON.parse(\'{"YEARS"'
        start = js.find(marker)
        if start < 0:
            continue
        start += len("JSON.parse('")
        i = start
        while i < len(js):
            if js[i] == "'" and js[i - 1] != "\\":
                break
            i += 1
        return json.loads(js_string(js[start:i]))
    raise SystemExit("no YEARS dataset in the site's JS chunks")


def hydrate(value, years):
    """Undo the site's "<year>:<digits>" run-length compression."""
    if isinstance(value, int):
        return [value] * len(years)
    if isinstance(value, list) and len(value) == 2 and isinstance(value[1], list):
        start = years.index(str(value[0]))
        row = [0] * len(years)
        for n, digit in enumerate(value[1]):
            row[start + n] = digit
        return row
    if isinstance(value, str) and ":" in value:
        start_text, digits = value.split(":", 1)
        start = years.index(start_text)
        row = [0] * len(years)
        for n, ch in enumerate(digits):
            row[start + n] = int(ch)
        return row
    return [0] * len(years)


def main():
    data = dataset()
    years = data["YEARS"]
    year = years.index("2027")
    teams = data["TEAMS"]

    buckets = {}
    for slug, team in teams.items():
        level = hydrate(team["historia"], years)[year]
        if not 1 <= level <= 6:
            continue
        af = hydrate(team["afiliacion"], years)[year]
        branch = "metro" if af in (1, 3) else "federal"
        key = (level, None if level <= 2 else branch)
        name = team["name"]
        buckets.setdefault(key, []).append(
            {"slug": slug, "name": name, "afiliacion": af}
        )

    divisions = []
    for key, label in DIVISIONS.items():
        rows = sorted(buckets.get(key, []), key=lambda r: r["name"].lower())
        divisions.append(
            {
                "key": "%d-%s" % (key[0], key[1] or "comun"),
                "name": label,
                "level": key[0],
                "branch": key[1] or "comun",
                "count": len(rows),
                "teams": rows,
            }
        )

    branches = {"metropolitana": {}, "federal": {}}
    for division in divisions:
        if division["branch"] == "comun":
            branches["metropolitana"][division["name"]] = [
                t["name"] for t in division["teams"] if t["afiliacion"] in (1, 3)
            ]
            branches["federal"][division["name"]] = [
                t["name"] for t in division["teams"] if t["afiliacion"] not in (1, 3)
            ]
        else:
            side = "metropolitana" if division["branch"] == "metro" else "federal"
            branches[side][division["name"]] = [t["name"] for t in division["teams"]]

    result = {
        "source": PAGE,
        "season": "2027",
        "note": "Season not yet played: the site repeats 2026's roster until the AFA confirms it.",
        "divisions": divisions,
        "branches": branches,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
        f.write("\n")
    for d in divisions:
        print("%2d %-32s %s" % (d["level"], d["name"], d["count"]))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
