"""Find a crest source and link for every club added to Colombia's Primera C.

Sources, in order: GigaPack's own crests, footylogos DLS, Wikimedia Commons.
Run: python tools/find_colombia_crests.py
"""

import csv
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "tools", "data")
OUT = os.path.join(ROOT, "out")
CD = os.path.join(DATA, "colombia_cd_final.json")
GIGA = os.path.join(
    os.environ.get("TEMP", r"C:\Users\viarm\AppData\Local\Temp"),
    "opencode",
    "gigapack",
    "SiderAddons",
    "livecpk",
    "_FL26Megapack",
    "leaguebuilder-plan.json",
)
COMMONS = "https://commons.wikimedia.org/w/api.php"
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


def slug(name):
    s = (
        unicodedata.normalize("NFKD", clean(name))
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def get_json(url):
    request = urllib.request.Request(
        url, headers={"User-Agent": "footballlife-next/1.0"}
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.load(response)


def commons(name):
    query = urllib.parse.urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": name,
            "gsrnamespace": 6,
            "gsrlimit": 6,
            "prop": "imageinfo",
            "iiprop": "url",
            "format": "json",
        }
    )
    try:
        data = get_json(COMMONS + "?" + query)
    except Exception as exc:
        return [], str(exc)
    out = []
    for page in (data.get("query") or {}).get("pages", {}).values():
        image = (page.get("imageinfo") or [{}])[0].get("url")
        title = page.get("title") or ""
        if not image or not re.search(r"\.(png|svg|jpe?g)$", image, re.I):
            continue
        link = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(
            title.replace(" ", "_")
        )
        out.append((title, image, link))
    return out[:3], ""


def names_in_file(path, country):
    """Clubes de un plan de LeagueBuilder, por id de país."""
    if not os.path.exists(path):
        return {}
    plan = json.load(open(path, encoding="utf-8"))
    out = {}
    for league in plan.get("leagues") or []:
        if league.get("country") != country:
            continue
        teams = league.get("teams") or []
        for i, name in enumerate(league.get("club_names") or []):
            if i < len(teams) and isinstance(teams[i], int):
                out.setdefault(key(name), (clean(name), teams[i]))
    return out


def main():
    cd = json.load(open(CD, encoding="utf-8"))
    added = cd.get("added") or {}
    groups = {
        name: g["group"] for g in cd["primera_c"]["groups"] for name in g["teams"]
    }
    giga_col = names_in_file(GIGA, 148)
    mandatory = ["Uniautonóma F. C.", "Universitario de Popayán", "Girardot F. C."]
    team_names = [n for g in cd["primera_c"]["groups"] for n in g["teams"]]
    mandatory = [n for n in mandatory if n in team_names]
    rows = []
    seen = set()
    sources = [("obligatorio del usuario", [(None, n) for n in mandatory])]
    sources += [
        (
            "obligatorio del usuario",
            [
                tuple(x) if isinstance(x, (list, tuple)) else (None, x)
                for x in added.get("forced") or []
            ],
        ),
        ("GigaPack", added.get("giga") or []),
        ("Ligas.xlsx", added.get("excel") or []),
    ]
    for source, entries in sources:
        for group, name in entries:
            name = clean(name)
            k = key(name)
            if not k or k in seen:
                continue
            seen.add(k)
            if group is None:
                group = groups.get(name) or groups.get(k)
            src, url, detail = "", "", ""
            hit = giga_col.get(k)
            tid = hit[1] if hit else None
            if tid is not None:
                src = "GigaPack 1.0 (escudo real)"
                url = (
                    r"C:\Users\viarm\Downloads\GigaPack-1.0.zip → "
                    "SiderAddons/livecpk/_FL26Megapack/common/render/symbol/flag/"
                    "e_%06d_r.png" % tid
                )
                detail = "team id %d" % tid
            else:
                found, error = commons(name)
                if found:
                    title, image, link = found[0]
                    src = "Wikimedia Commons (candidato, verificar)"
                    url = image
                    detail = "%s — %s" % (title, link)
                else:
                    src = "footylogos (DLS; solo si existe)"
                    url = "https://www.footylogos.com/dls/logo/%s.png" % slug(name)
                    detail = error or "sin coincidencia en Commons; comprobar URL DLS"
            rows.append(
                {
                    "equipo": name,
                    " Grupo": "Primera C %02d" % group if group else "",
                    "origen_del_alta": source,
                    "fuente": src,
                    "enlace_o_ruta": url,
                    "detalle": detail,
                }
            )

    csv_path = os.path.join(OUT, "colombia_crests.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# Escudos de los equipos añadidos a la Primera C de Colombia",
        "",
        "Fuente de los clubes: `tools/data/colombia_cd_final.json`.",
        "Orden de búsqueda: GigaPack 1.0 → Wikimedia Commons → footylogos DLS.",
        "Los resultados de Commons son candidatos: conviene abrir el enlace antes de importar.",
        "",
        "| Equipo | Grupo | Alta desde | Fuente | Enlace / ruta |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            "| %s | %s | %s | %s | %s |"
            % (
                row["equipo"],
                row[" Grupo"],
                row["origen_del_alta"],
                row["fuente"],
                row["enlace_o_ruta"],
            )
        )
    lines += ["", "## Detalle", ""]
    for row in rows:
        lines.append("- **%s**: %s" % (row["equipo"], row["detalle"]))
    md_path = os.path.join(OUT, "colombia_crests.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", csv_path)
    print("wrote", md_path)
    print("rows", len(rows))


if __name__ == "__main__":
    main()
