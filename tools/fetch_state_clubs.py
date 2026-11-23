r"""Collect verifiable Brazilian state club names from Wikipedia categories.

    python tools/fetch_state_clubs.py

Writes tools/data/brazil_state_clubs.json: {uf: [club name, ...]}. The lists are
category members (pages in the "Clubes de futebol ..." category of each federation),
not a claim that these are the exact 2026 participants. The world recipe uses them
for the reconstructed state top flights, documented as such.
"""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "brazil_state_clubs.json")
UA = "FL27Research/1.0 (offline reconstruction; contact: local-user)"
API = "https://pt.wikipedia.org/w/api.php"

# Federation -> candidate Wikipedia categories, tried in order until one resolves.
STATES = {
    "AC": ["Clubes de futebol do Acre"],
    "AL": ["Clubes de futebol de Alagoas"],
    "AP": ["Clubes de futebol do Amapá"],
    "AM": ["Clubes de futebol do Amazonas"],
    "BA": ["Clubes de futebol da Bahia"],
    "CE": ["Clubes de futebol do Ceará"],
    "DF": [
        "Clubes de futebol do Distrito Federal (Brasil)",
        "Clubes de futebol do Distrito Federal",
    ],
    "ES": [
        "Clubes de futebol do Espírito Santo (estado)",
        "Clubes de futebol do Espírito Santo",
    ],
    "GO": ["Clubes de futebol de Goiás"],
    "MA": ["Clubes de futebol do Maranhão"],
    "MT": ["Clubes de futebol de Mato Grosso"],
    "MS": ["Clubes de futebol de Mato Grosso do Sul"],
    "MG": ["Clubes de futebol de Minas Gerais"],
    "PA": ["Clubes de futebol do Pará"],
    "PB": ["Clubes de futebol da Paraíba"],
    "PR": ["Clubes de futebol do Paraná"],
    "PE": ["Clubes de futebol de Pernambuco"],
    "PI": ["Clubes de futebol do Piauí"],
    "RJ": [
        "Clubes de futebol do estado do Rio de Janeiro",
        "Clubes de futebol do Rio de Janeiro",
    ],
    "RN": ["Clubes de futebol do Rio Grande do Norte"],
    "RS": ["Clubes de futebol do Rio Grande do Sul"],
    "RO": ["Clubes de futebol de Rondônia"],
    "RR": ["Clubes de futebol de Roraima"],
    "SC": ["Clubes de futebol de Santa Catarina"],
    "SP": [
        "Clubes de futebol do estado de São Paulo",
        "Clubes de futebol de São Paulo",
    ],
    "SE": ["Clubes de futebol de Sergipe"],
    "TO": ["Clubes de futebol do Tocantins"],
}


def api(params):
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as res:
                return json.load(res)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 503) or attempt == 4:
                raise
            time.sleep(3 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 4:
                raise
            time.sleep(2 * (attempt + 1))


def members(category):
    out, cont = [], {}
    while True:
        p = {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": "Categoria:" + category,
            "cmlimit": 500,
            "cmnamespace": 0,
            "format": "json",
            "formatversion": 2,
        }
        p.update(cont)
        d = api(p)
        out += [x["title"] for x in d.get("query", {}).get("categorymembers", [])]
        if "continue" not in d:
            return out
        cont = d["continue"]


def main():
    result = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            result = {k: v for k, v in json.load(f).items() if v}
    for uf, candidates in STATES.items():
        if result.get(uf):
            continue
        for category in candidates:
            try:
                names = members(category)
            except urllib.error.HTTPError as e:
                print("%s retry later (%s)" % (uf, e.code))
                break
            if names:
                result[uf] = names
                print("%s %-55s %d" % (uf, category, len(names)))
                break
        else:
            if uf not in result:
                result[uf] = []
                print("%s SIN CATEGORIA" % uf)
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        time.sleep(2.0)
    print("saved", OUT)


if __name__ == "__main__":
    main()
