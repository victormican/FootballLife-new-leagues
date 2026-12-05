r"""python import_fifa_ranking.py [--html <saved page>] [--out data/rankings.json]

Import the full FIFA men's ranking (211 teams, July 2026 table) into the
ranking base.  The game's national teams are matched by name (exact after
normalisation, then fuzzy); the club list already in the output is kept.
"""

import argparse, difflib, html as _html, json, os, re, sys, unicodedata, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pesdb
import rankings as RK

URL = "https://www.footagentexam.com/fifa-world-ranking/2026-07-20"
ALIASES = {
    "united states": "usa",
    "korea republic": "korea republic",
    "korea dpr": "korea dpr",
    "ir iran": "iran",
    "china pr": "china pr",
    "cote divoire": "cote divoire",
    "czechia": "czechia",
    "turkiye": "turkiye",
    "north macedonia": "north macedonia",
    "republic of ireland": "republic of ireland",
    "chinese taipei": "chinese taipei",
    "kyrgyz republic": "kyrgyzstan",
    "st kitts and nevis": "saint kitts and nevis",
    "st lucia": "saint lucia",
    "st vincent and the grenadines": "saint vincent and the grenadines",
    "us virgin islands": "united states virgin islands",
    "british virgin islands": "british virgin islands",
    "congo dr": "dr congo",
    "cabo verde": "cabo verde",
    "eswatini": "eswatini",
    "sao tome and principe": "sao tome and principe",
    "timor-leste": "timor-leste",
    "brunei darussalam": "brunei darussalam",
    "hong kong": "hong kong",
    "new zealand": "nueva zelanda",
    "solomon islands": "islas salomon",
    "fiji": "fiyi",
    "cook islands": "islas cook",
    "american samoa": "samoa americana",
    "the gambia": "gambia",
    "dpr korea": "korea dpr",
    "macau china": "macao",
    "brunei": "brunei darussalam",
}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return ALIASES.get(s, s)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore")


def parse(html):
    m = re.search(r"<table[^>]*>(.*?)</table>", html, re.S)
    if not m:
        raise SystemExit("no table in the page")
    t = m.group(1)
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S)
    out = []
    for row in rows[1:]:
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)
        if len(cells) < 5:
            continue
        rank = re.sub(r"<[^>]+>", "", cells[0]).strip()
        name_m = re.search(
            r'<span class="text-base font-semibold[^"]*"[^>]*>(.*?)</span>',
            cells[1],
            re.S,
        )
        name = (
            _html.unescape(re.sub(r"<[^>]+>", "", name_m.group(1)).strip())
            if name_m
            else ""
        )
        conf = re.sub(r"<[^>]+>", "", cells[2]).strip()
        pts = re.sub(r"<[^>]+>", "", cells[3]).strip()
        try:
            out.append((int(rank), name, conf, float(pts)))
        except ValueError:
            pass
    return out


def game_nationals(base):
    raw = pesdb.wesys_unpack((base / "Team.bin").read_bytes())
    out = []
    for o in range(0, len(raw), 1532):
        r = raw[o : o + 1532]
        if not (r[0x53] & 0x80):
            continue
        tid = int.from_bytes(r[8:12], "little")
        if tid >= 80000:
            continue
        name = pesdb.cstr(r[368 : 368 + 70])
        if (
            not name
            or "Sub-" in name
            or " U17" in name
            or " U19" in name
            or " U20" in name
        ):
            continue
        out.append((tid, name))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html")
    ap.add_argument(
        "--base",
        default=r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica\common\etc\pesdb",
    )
    ap.add_argument("--out", default=str(HERE.parent / "data" / "rankings.json"))
    a = ap.parse_args()
    html = Path(a.html).read_text(encoding="utf-8") if a.html else fetch(URL)
    fifa = parse(html)
    games = game_nationals(Path(a.base))
    by_norm = {}
    for tid, name in games:
        by_norm.setdefault(norm(name), (tid, name))
    matched, unmatched = [], []
    for rank, name, conf, pts in fifa:
        key = norm(name)
        hit = by_norm.get(key)
        if not hit:
            close = difflib.get_close_matches(key, list(by_norm), n=1, cutoff=0.78)
            if close:
                hit = by_norm[close[0]]
        if hit:
            matched.append(RK.entry(hit[0], hit[1], conf, pts))
        else:
            unmatched.append((rank, name, conf))
    out = Path(a.out)
    clubs = []
    if out.exists():
        try:
            clubs = RK.Book.load(out).clubs
        except Exception:
            clubs = []
    RK.Book(matched, clubs).save(out)
    print(
        "fifa",
        len(fifa),
        "matched",
        len(matched),
        "unmatched",
        len(unmatched),
        "->",
        out,
    )
    for u in unmatched:
        print("  unmatched", u)


if __name__ == "__main__":
    sys.exit(main())
