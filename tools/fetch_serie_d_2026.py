r"""Extract the 96 real 2026 Serie D clubs from Wikipedia's group templates.

    python tools/fetch_serie_d_2026.py

Writes tools/data/serie_d_2026.json: [{group, teams:[{code, name, state}], ...}].
Each club is expanded through the Portuguese Wikipedia `Futebol` template, so the
display name and the state flag in the template are both verifiable.
"""

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "serie_d_2026.json")
RAW = os.path.join(HERE, "data", "serie_d_raw.json")
RAW = os.path.join(HERE, "data", "serie_d_raw.json")
UA = "FL27Research/1.0 (offline reconstruction; contact: local-user)"
API = "https://pt.wikipedia.org/w/api.php"
PAGE = "Campeonato Brasileiro de Futebol de 2026 - Série D"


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


def wikitext(page, section=None):
    p = {
        "action": "parse",
        "page": page,
        "prop": "wikitext",
        "format": "json",
        "formatversion": 2,
    }
    if section is not None:
        p["section"] = section
    return api(p)["parse"]["wikitext"]


def main():
    sections = api(
        {
            "action": "parse",
            "page": PAGE,
            "prop": "sections",
            "format": "json",
            "formatversion": 2,
        }
    )["parse"]["sections"]
    groups = {}
    if os.path.exists(RAW):
        with open(RAW, encoding="utf-8") as f:
            groups = {int(k): v for k, v in json.load(f).items()}
    for s in sections:
        m = re.fullmatch(r"Grupo (A\d+)", s["line"].strip())
        if not m:
            continue
        n = int(m.group(1)[1:])
        if n in groups:
            continue
        try:
            text = wikitext(PAGE, s["index"])
            t = re.search(
                r"\{\{Tabela do Campeonato Brasileiro da Série D de 2026 - Grupo (A\d+)",
                text,
            )
            if not t:
                continue
            title = "Predefinição:" + t.group(0)[2:]
            body = wikitext(title)
        except urllib.error.HTTPError as e:
            print("grupo", n, "retry later", e.code)
            break
        codes = re.findall(r"\|team\d+=([A-Z]+)", body)
        defs = dict(re.findall(r"\|name_([A-Z]+)=(\{\{Futebol[^}]*\}\})", body))
        groups[n] = {"codes": codes, "defs": defs}
        with open(RAW, "w", encoding="utf-8") as f:
            json.dump(groups, f, ensure_ascii=False, indent=1)
        print("grupo", n, len(codes))
        time.sleep(2.0)

    templates = {}
    for g in groups.values():
        templates.update(g["defs"])
    keys = list(templates)
    lines = []
    for k in range(0, len(keys), 40):
        chunk = keys[k : k + 40]
        text = "\n".join(templates[x] for x in chunk)
        d = api(
            {
                "action": "expandtemplates",
                "text": text,
                "prop": "wikitext",
                "format": "json",
                "formatversion": 2,
            }
        )
        lines += d["expandtemplates"]["wikitext"].split("\n")
        time.sleep(1.0)
    expanded = dict(zip(keys, lines))
    result = []
    for n in sorted(groups):
        teams = []
        for code in groups[n]["codes"]:
            raw = expanded.get(code, "")
            state = re.search(r"alt=([^]|\}]+)", raw)
            links = re.findall(r"\[\[([^|\]]+)(?:\|([^\]]+))?\]\]", raw)
            pages = [
                x
                for x in links
                if not x[0]
                .lower()
                .startswith(("ficheiro:", "arquivo:", "file:", "image:"))
            ]
            name = (
                (pages[-1][1] or pages[-1][0])
                if pages
                else re.sub(r"\[\[|\]\]|<[^>]+>|&nbsp;", "", raw).strip()
            )
            teams.append(
                {
                    "code": code,
                    "name": name.strip(),
                    "state": state.group(1).strip() if state else "",
                }
            )
        result.append({"group": n, "teams": teams})
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("saved", OUT, sum(len(g["teams"]) for g in result), "clubs")


if __name__ == "__main__":
    main()
