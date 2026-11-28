r"""Collect the real 2026 participants of every Brazilian state division.

    python tools/fetch_state_divisions.py

Writes tools/data/brazil_state_divisions.json: {uf: {A1|A2|A3|A4: [club, ...]}}.

Only articles whose title names the state are accepted: a bare search for
"Campeonato ... de Futebol de 2026" also returns the national Brasileirao, which
is not a state league.  Titles are fetched in one batched MediaWiki query and
the "Participantes" table is parsed from the wikitext.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "brazil_state_divisions.json")
UA = "FL27Research/1.0 (offline reconstruction; local-user@example.invalid)"
API = "https://pt.wikipedia.org/w/api.php"

STATES = {
    "AC": ("Acre", "Acreano"),
    "AL": ("Alagoas", "Alagoano"),
    "AP": ("Amapá", "Amapaense"),
    "AM": ("Amazonas", "Amazonense"),
    "BA": ("Bahia", "Baiano"),
    "CE": ("Ceará", "Cearense"),
    "DF": ("Distrito Federal", "Candango"),
    "ES": ("Espírito Santo", "Capixaba"),
    "GO": ("Goiás", "Goiano"),
    "MA": ("Maranhão", "Maranhense"),
    "MT": ("Mato Grosso", "Mato-Grossense"),
    "MS": ("Mato Grosso do Sul", "Sul-Mato-Grossense"),
    "MG": ("Minas Gerais", "Mineiro"),
    "PA": ("Pará", "Paraense"),
    "PB": ("Paraíba", "Paraibano"),
    "PR": ("Paraná", "Paranaense"),
    "PE": ("Pernambuco", "Pernambucano"),
    "PI": ("Piauí", "Piauiense"),
    "RJ": ("Rio de Janeiro", "Carioca"),
    "RN": ("Rio Grande do Norte", "Potiguar"),
    "RO": ("Rondônia", "Rondoniense"),
    "RR": ("Roraima", "Roraimense"),
    "SC": ("Santa Catarina", "Catarinense"),
    "SP": ("São Paulo", "Paulista"),
    "SE": ("Sergipe", "Sergipano"),
    "TO": ("Tocantins", "Tocantinense"),
}

PREFIXES = (
    "Associação Atlética ",
    "Associação Desportiva ",
    "Associação Cultural e Desportiva ",
    "Club Atlético ",
    "Club Sportivo ",
    "Clube Atlético ",
    "Clube Esportivo ",
    "Clube de Futebol ",
    "Esporte Clube ",
    "Futebol Clube ",
    "Grêmio Esportivo ",
    "Grêmio Atlético ",
    "Sociedade Esportiva ",
    "Sport Club ",
)


def api(params):
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(7):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as res:
                return json.load(res)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code not in (500, 503):
                raise
            time.sleep(min(60, 5 * (attempt + 1) ** 2))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 6:
                raise
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("MediaWiki API unavailable")


def search(term):
    d = api(
        {
            "action": "query",
            "list": "search",
            "srsearch": term,
            "srlimit": 50,
            "format": "json",
            "formatversion": 2,
        }
    )
    return [x["title"] for x in d.get("query", {}).get("search", [])]


def wikitexts(titles):
    """{title: wikitext}; MediaWiki accepts up to 50 titles per query."""
    out = {}
    for start in range(0, len(titles), 40):
        chunk = titles[start : start + 40]
        d = api(
            {
                "action": "query",
                "prop": "revisions",
                "rvprop": "content",
                "rvslots": "main",
                "titles": "|".join(chunk),
                "format": "json",
                "formatversion": 2,
            }
        )
        for page in d.get("query", {}).get("pages", []):
            rev = (page.get("revisions") or [{}])[0]
            out[page["title"]] = (rev.get("slots", {}).get("main", {}) or {}).get(
                "content", ""
            )
    return out


def short(name):
    name = re.sub(r"\s*\([^)]*\)\s*$", "", name.strip())
    name = re.sub(r"\s*\(.*?\)", "", name)
    for prefix in PREFIXES:
        if name.startswith(prefix):
            name = name[len(prefix) :]
            break
    name = re.sub(r"\s+", " ", name).strip(" ,.-")
    return name[:30]


def division(title):
    t = title.lower()
    if any(x in t for x in ("feminino", "sub-20", "sub-17", "brasileiro", "copa")):
        return None
    for marker, level in (
        ("série a4", "A4"),
        ("serie a4", "A4"),
        ("quarta divisão", "A4"),
        ("série c", "A3"),
        ("serie c", "A3"),
        ("série b", "A2"),
        ("serie b", "A2"),
        ("série a3", "A3"),
        ("serie a3", "A3"),
        ("terceira divisão", "A3"),
        ("série a2", "A2"),
        ("serie a2", "A2"),
        ("segunda divisão", "A2"),
        ("segunda divisao", "A2"),
        ("módulo ii", "A2"),
        ("modulo ii", "A2"),
        ("divisão de acesso", "A2"),
        ("divisao de acesso", "A2"),
    ):
        if marker in t:
            return level
    if "2026" in t:
        return "A1"
    return None


def club_names(text):
    out = []
    for raw in text.splitlines():
        raw = raw.strip()
        if not raw.startswith("|"):
            continue
        m = re.match(r"\|\s*\{\{\s*(?:Futebol|Clube|Time)\s*([^|}]+)", raw, re.I)
        if not m:
            m = re.match(r"\|\s*\[\[([^]|]+)(?:\|[^]]*)?\]\]", raw)
        if not m:
            continue
        value = m.group(1).strip()
        if value.lower().startswith(("br-", "estádio", "estadio", "n/a", "--")):
            continue
        nm = short(value)
        if nm and nm.lower() not in ("equipe", "clube", "time"):
            out.append(nm)
    return out


def participants(text):
    m = re.search(
        r"==+\s*[^=\n]*participantes?[^=\n]*\s*==+",
        text,
        re.I,
    )
    if not m:
        return []
    part = re.split(r"\n==[^=]", text[m.end() :], 1)[0]
    tables = re.findall(r"\{\|[^\n]*\n(.*?)\n\|\}", part, re.S)
    best = []
    for table in tables:
        names = club_names(table)
        if len(names) > len(best):
            best = names
    if len(best) < 6:
        names = club_names(part)
        if len(names) > len(best):
            best = names
    return best[:32]


SUFFIXES = (
    "",
    " - Série A1",
    " - Série A2",
    " - Série A3",
    " - Série A4",
    " - Série B",
    " - Série C",
    " - Segunda Divisão",
    " - Terceira Divisão",
    " - Quarta Divisão",
    " - Módulo I",
    " - Módulo II",
    " - Divisão de Acesso",
)


def year_titles(state, label, year):
    out = []
    for suffix in SUFFIXES:
        out.append("Campeonato %s de Futebol de %d%s" % (label, year, suffix))
        out.append("Campeonato %s de Futebol Masculino de %d%s" % (state, year, suffix))
    return out


def main():
    candidates = {}
    for uf, (state, label) in STATES.items():
        years = [2026, 2025]
        titles = []
        for year in years:
            titles += search("Campeonato %s de Futebol de %d" % (label, year))[:12]
            titles += year_titles(state, label, year)
        hits = {}
        for title in titles:
            t = title.lower()
            if not re.search(r"20(25|26)", t):
                continue
            if state.lower() not in t and label.lower() not in t:
                continue
            level = division(title)
            if level:
                hits.setdefault(level, []).append(title)
        if hits:
            candidates[uf] = hits
        print(uf, state, {k: len(v) for k, v in sorted(hits.items())}, flush=True)
        time.sleep(0.8)

    pages = sorted(
        {t for opts in candidates.values() for ts in opts.values() for t in ts}
    )
    texts = wikitexts(pages)
    result = {}
    for uf in STATES:
        names = {}
        meta = {}
        for level, titles in sorted(candidates.get(uf, {}).items()):
            for title in titles:
                rows = participants(texts.get(title, ""))
                if len(rows) >= 6:
                    names[level] = rows
                    meta[level] = title
                    break
            print(uf, level, len(names.get(level, [])), meta.get(level, ""), flush=True)
        if names:
            names["_meta"] = meta
            result[uf] = names
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("saved", OUT, "states", len(result), flush=True)


if __name__ == "__main__":
    main()
