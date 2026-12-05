r"""python import_club_coefficients.py [--base <pesdb>] [--out data/rankings.json]

Add the top club coefficients of each confederation to the ranking base.
The coefficients are the real published values (UEFA five-year, CONMEBOL
ranking, AFC IFFHS, CONCACAF Champions Cup points); the CAF/OFC list is the
known club order.  Each confederation is normalised to 1200..1900 Elo points
so the global table is comparable; the original coefficient is kept in coef.
"""

import argparse, difflib, re, sys, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pesdb
import rankings as RK

CLUBS = {
    "UEFA": [
        ("Bayern München", 147.5),
        ("Real Madrid", 144.5),
        ("Paris Saint-Germain", 132.0),
        ("Liverpool", 130.0),
        ("Inter", 127.0),
        ("Manchester City", 125.5),
        ("Arsenal", 119.0),
        ("Barcelona", 113.25),
        ("Bayer Leverkusen", 105.0),
        ("Atlético Madrid", 104.75),
        ("Borussia Dortmund", 100.75),
        ("Chelsea", 98.0),
        ("Juventus", 96.0),
        ("AC Milan", 94.0),
        ("Manchester United", 92.0),
        ("Napoli", 90.0),
        ("Atalanta", 88.0),
        ("Benfica", 86.0),
        ("Porto", 84.0),
        ("Sporting CP", 82.0),
        ("Ajax", 80.0),
        ("PSV", 78.0),
        ("Feyenoord", 76.0),
    ],
    "CONMEBOL": [
        ("Palmeiras", 9828.6),
        ("Flamengo", 9303.1),
        ("River Plate", 8762.8),
        ("Boca Juniors", 7360.0),
        ("Peñarol", 6029.4),
        ("Atlético Mineiro", 5900.0),
        ("São Paulo", 5700.0),
        ("Nacional", 5500.0),
        ("Racing Club", 5300.0),
        ("Independiente", 5100.0),
        ("Colo-Colo", 4900.0),
        ("Olimpia", 4700.0),
    ],
    "AFC": [
        ("Al Hilal", 248.5),
        ("Al Ahli", 207.5),
        ("Al Nassr", 161.5),
        ("Vissel Kobe", 147.5),
        ("Sanfrecce Hiroshima", 141.0),
        ("Al Ittihad", 132.0),
        ("Kawasaki Frontale", 143.0),
        ("Ulsan HD", 90.0),
        ("Jeonbuk Hyundai", 85.0),
        ("Persepolis", 80.0),
        ("Al Sadd", 75.0),
    ],
    "CONCACAF": [
        ("Vancouver Whitecaps FC", 1233.0),
        ("Los Angeles FC", 1222.0),
        ("Monterrey", 1216.0),
        ("Philadelphia Union", 1205.0),
        ("FC Cincinnati", 1202.0),
        ("LA Galaxy", 1184.0),
        ("Nashville SC", 1182.0),
        ("Pumas UNAM", 1182.0),
        ("San Diego FC", 1171.0),
        ("Olimpia", 1155.0),
        ("Forge FC", 1150.0),
        ("Inter Miami", 1140.0),
    ],
    "CAF": [
        ("Al Ahly", 100.0),
        ("Zamalek", 92.0),
        ("Wydad Casablanca", 88.0),
        ("Raja Casablanca", 84.0),
        ("Espérance de Tunis", 80.0),
        ("Mamelodi Sundowns", 76.0),
        ("Petro de Luanda", 72.0),
        ("Simba SC", 68.0),
    ],
    "OFC": [
        ("Auckland City", 100.0),
        ("Wellington Olympic", 80.0),
        ("Birkenhead United", 70.0),
    ],
}


ALIASES = {
    "inter": "inter milan",
    "psv": "psv eindhoven",
    "ajax": "ajax amsterdam",
    "la galaxy": "los angeles galaxy",
    "pumas unam": "pumas",
    "raja casablanca": "raja club athletic",
    "petro de luanda": "petro atletico",
}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return ALIASES.get(s, s)


def game_clubs(base):
    raw = pesdb.wesys_unpack((base / "Team.bin").read_bytes())
    out = []
    for o in range(0, len(raw), 1532):
        r = raw[o : o + 1532]
        if r[0x53] & 0x80:
            continue
        tid = int.from_bytes(r[8:12], "little")
        if tid < 100:
            continue
        name = pesdb.cstr(r[368 : 368 + 70])
        if not name or "Sub-" in name or " U17" in name or " U19" in name:
            continue
        out.append((tid, name))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--base",
        default=r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica\common\etc\pesdb",
    )
    ap.add_argument("--out", default=str(HERE.parent / "data" / "rankings.json"))
    a = ap.parse_args()
    out = Path(a.out)
    book = RK.Book.load(out) if out.exists() else RK.Book()
    games = game_clubs(Path(a.base))
    by_norm = {}
    for tid, name in games:
        by_norm.setdefault(norm(name), (tid, name))
    clubs, unmatched = [], []
    for conf, rows in CLUBS.items():
        vals = [v for _n, v in rows]
        lo, hi = min(vals), max(vals)
        span = hi - lo or 1.0
        for name, coef in rows:
            key = norm(name)
            hit = by_norm.get(key)
            if not hit:
                close = difflib.get_close_matches(key, list(by_norm), n=1, cutoff=0.8)
                if close:
                    hit = by_norm[close[0]]
            if hit:
                e = RK.entry(hit[0], hit[1], conf, 1200.0 + 700.0 * (coef - lo) / span)
                e["coef"] = coef
                clubs.append(e)
            else:
                unmatched.append((name, conf))
    seen, unique = set(), []
    for e in clubs:
        if e["id"] in seen:
            continue
        seen.add(e["id"])
        unique.append(e)
    book.clubs = unique
    book.save(out)
    print("clubs", len(clubs), "unmatched", len(unmatched))
    for u in unmatched:
        print("  unmatched", u)


if __name__ == "__main__":
    sys.exit(main())
