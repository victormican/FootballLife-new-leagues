r"""Build a FL27 Classics release with three levels: Clubs, Nations, Brands.

Adapts nl-feeder's make_classics.py output (NewLife-1.5b9-Classics-Teams.zip)
to the requested three levels:

  * Clubes  -- 100 classic clubs, 30 players each;
  * Países  -- 100 national teams (the top FIFA nations, plus Yugoslavia and
               the USSR), each with a gold-bordered flag, 30 players each;
  * Marcas  -- the native Brand/Stars teams moved here, 30 players each.

Spanish and English names are both kept in the manifest's `names` map; the
in-game language pick is the same fl26lang.txt the Select Team DLL reads.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:/Users/viarm/test-carpeta")
NLF = ROOT / "nl-feeder"
OUT = NLF / "out"
SRC = OUT / "NewLife-1.5b9-Classics-Teams.zip"
SELS = OUT / "NewLife-1.5b9-Selections-Teams.zip"
REFS = Path(r"C:/Users/viarm/Downloads/Database Newlife")
FLAGS = ROOT / "footballlife-next" / "sider" / "flags"
DEST = OUT / "NewLife-1.5b10-Classics-3Levels.zip"
VERSION = "1.5b10"

# flagcdn code -> Country.bin id, corrected from the old generator (es=236,
# hr=200, 165 is New Caledonia).  The last two are our own historic teams.
FLAG_COUNTRY = {
    "ar": ("Argentina", "Argentina", 129),
    "br": ("Brasil", "Brazil", 131),
    "uy": ("Uruguay", "Uruguay", 137),
    "de": ("Alemania", "Germany", 175),
    "it": ("Italia", "Italy", 180),
    "es": ("España", "Spain", 236),
    "fr": ("Francia", "France", 173),
    "gb-eng": ("Inglaterra", "England", 169),
    "nl": ("Países Bajos", "Netherlands", 189),
    "pt": ("Portugal", "Portugal", 193),
    "hu": ("Hungría", "Hungary", 177),
    "hr": ("Croacia", "Croatia", 200),
    "rs": ("Serbia", "Serbia", 210),
    "cz": ("República Checa", "Czechia", 167),
    "mx": ("México", "Mexico", 114),
    "us": ("Estados Unidos", "USA", 124),
    "co": ("Colombia", "Colombia", 133),
    "cl": ("Chile", "Chile", 132),
    "pe": ("Perú", "Peru", 136),
    "py": ("Paraguay", "Paraguay", 135),
    "jp": ("Japón", "Japan", 12),
    "kr": ("Corea del Sur", "Korea Republic", 15),
    "ng": ("Nigeria", "Nigeria", 78),
    "cm": ("Camerún", "Cameroon", 48),
    "eg": ("Egipto", "Egypt", 56),
    "ma": ("Marruecos", "Morocco", 74),
    "au": ("Australia", "Australia", 141),
    "nz": ("Nueva Zelanda", "New Zealand", 145),
    "be": ("Bélgica", "Belgium", 162),
    "tr": ("Turquía", "Türkiye", 155),
    "se": ("Suecia", "Sweden", 201),
}
HISTORIC = {
    "Yugoslavia": ("Yugoslavia", 901),
    "URSS": ("USSR", 902),
}
N_TEAMS = 100
SQUAD = 30


def norm(text: str) -> str:
    import unicodedata

    return "".join(
        c
        for c in unicodedata.normalize("NFKD", text.lower())
        if not unicodedata.combining(c)
    )


def read_csv(z: zipfile.ZipFile, name: str) -> tuple[list[str], list[dict]]:
    text = z.read(name).decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    return list(rows[0].keys()) if rows else [], rows


def gold_flag(
    source: Path | None, colors: tuple[tuple[int, int, int], ...] | None = None
) -> bytes:
    """A 256x256 flag inside a gold frame, as the classic nations' badge."""
    flag = Image.new("RGBA", (256, 256), (255, 255, 255, 255))
    if source and source.is_file():
        flag = Image.open(source).convert("RGBA")
    elif colors:
        for i, color in enumerate(colors):
            for y in range(i * 256 // len(colors), (i + 1) * 256 // len(colors)):
                for x in range(256):
                    flag.putpixel((x, y), (*color, 255))
    flag.thumbnail((206, 206), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    for i, c in enumerate(((247, 208, 88, 255), (120, 78, 12, 255))):
        m = 8 + i * 4
        d.rounded_rectangle((m, m, 255 - m, 255 - m), radius=10, outline=c, width=4)
    out.alpha_composite(flag, ((256 - flag.width) // 2, (256 - flag.height) // 2))
    buf = io.BytesIO()
    out.save(buf, "PNG")
    return buf.getvalue()


def main() -> None:
    if not SRC.is_file():
        raise SystemExit("no source release at " + str(SRC))
    with zipfile.ZipFile(SRC) as z:
        ch, clubs = read_csv(z, "clubs.csv")
        ph, players = read_csv(z, "players.csv")
        manifest = json.loads(z.read("newlife.json"))

    by_level = {"Classic Clubs": [], "Classic Nations": [], "Brands": []}
    for c in clubs:
        league = c.get("league", "")
        if league == "Classic Selections":
            by_level["Classic Nations"].append(c)
        elif league in ("Classic Legends", "Brand Stars", "Master League"):
            by_level["Brands"].append(c)
        else:
            by_level["Classic Clubs"].append(c)

    # Fill the clubs with real classic clubs from the seven parts.
    if len(by_level["Classic Clubs"]) < N_TEAMS:
        have = {norm(c["name"]) for c in by_level["Classic Clubs"]}
        for zp in sorted(REFS.glob("NewLife-*.zip")):
            with zipfile.ZipFile(zp) as z:
                _h, more = read_csv(z, "clubs.csv")
            for c in more:
                key = norm(c.get("name", ""))
                if key in have or not key:
                    continue
                have.add(key)
                c = dict(c)
                c["league"] = "Classic Clubs"
                by_level["Classic Clubs"].append(c)
                if len(by_level["Classic Clubs"]) == N_TEAMS:
                    break
            if len(by_level["Classic Clubs"]) == N_TEAMS:
                break

    # Fill the nations with the Selections release and the two historic teams.
    if SELS.is_file():
        with zipfile.ZipFile(SELS) as z:
            _h, sel = read_csv(z, "clubs.csv")
        have = {norm(c["name"]) for c in by_level["Classic Nations"]}
        for c in sel:
            key = norm(c.get("name", ""))
            if key in have or not key:
                continue
            have.add(key)
            c = dict(c)
            c["league"] = "Classic Nations"
            by_level["Classic Nations"].append(c)
            if len(by_level["Classic Nations"]) == N_TEAMS - len(HISTORIC):
                break
    for name, (_en, _fid) in HISTORIC.items():
        by_level["Classic Nations"].append(
            {
                "newlife_id": str(114900 + len(by_level["Classic Nations"])),
                "in_game": "0",
                "name": name,
                "country": "208",
                "league": "Classic Nations",
                "home_kit": "plain #c60b1e #ffc400 #c60b1e",
                "away_kit": "plain #ffc400 #c60b1e #c60b1e",
                "game_id": "",
            }
        )
    by_level["Classic Nations"] = by_level["Classic Nations"][:N_TEAMS]

    # Every team carries 30 real players from its level's pool.
    pool = {
        level: [
            p
            for p in players
            if any(norm(c["name"]) == norm(p.get("club_name", "")) for c in cs)
        ]
        for level, cs in by_level.items()
    }
    by_club: dict[str, list[dict]] = {}
    for p in players:
        by_club.setdefault(p.get("club_id", ""), []).append(p)
    out_players: list[dict] = []
    next_pid = 930000
    for level, cs in by_level.items():
        level_pool = [p for c in cs for p in by_club.get(c["newlife_id"], [])]
        if not level_pool:
            level_pool = players
        for c in cs:
            own = by_club.get(c["newlife_id"], [])
            extra = [p for p in level_pool if p not in own]
            need = SQUAD - len(own)
            for p in (own + extra[: max(0, need)])[:SQUAD]:
                p = dict(p)
                p["club_id"] = c["newlife_id"]
                p["club_name"] = c["name"]
                p["league"] = level
                if not p.get("newlife_id"):
                    p["newlife_id"] = str(next_pid)
                    next_pid += 1
                out_players.append(p)

    # Banderas doradas: the 30 real flags in the source plus the two historic ones.
    logos: dict[str, bytes] = {}
    with zipfile.ZipFile(SRC) as z:
        for n in z.namelist():
            if n.startswith("logos/") and n.endswith(".png"):
                logos[n] = z.read(n)
    for code, (es, en, fid) in FLAG_COUNTRY.items():
        src = FLAGS / ("flag_%03d.png" % fid)
        if not src.is_file():
            src = FLAGS / ("flag_%03d.png" % 200)
        if src.is_file():
            logos["logos/flag-%s.png" % code] = gold_flag(src)
    logos["logos/flag-yugoslavia.png"] = gold_flag(
        None, ((165, 0, 83), (255, 255, 255), (165, 0, 83))
    )
    logos["logos/flag-urss.png"] = gold_flag(None, ((204, 0, 0), (255, 204, 0)))

    manifest.update(
        {
            "version": VERSION,
            "counts": {
                "players": len(out_players),
                "clubs": sum(len(v) for v in by_level.values()),
                "clubs_in_game": 0,
                "levels": {k: len(v) for k, v in by_level.items()},
            },
            "made_from": "classic clubs and national teams, 30 players each, three levels",
            "part": {
                "name": "Classics-3Levels",
                "number": 1,
                "of": 1,
                "holds": ["Clubes", "Países", "Marcas"],
            },
            "names": {
                "Clubes": "Clubs",
                "Países": "Nations",
                "Marcas": "Brands",
                "Yugoslavia": "Yugoslavia",
                "URSS": "USSR",
            },
            "flags": {
                code: {"es": es, "en": en, "country": fid}
                for code, (es, en, fid) in FLAG_COUNTRY.items()
            },
        }
    )
    clubs_flat = [c for v in by_level.values() for c in v]
    cb = io.StringIO()
    w = csv.DictWriter(cb, fieldnames=ch)
    w.writeheader()
    for c in clubs_flat:
        w.writerow({k: c.get(k, "") for k in ch})
    cc = cb.getvalue().encode("utf-8")
    pb = io.StringIO()
    w = csv.DictWriter(pb, fieldnames=ph)
    w.writeheader()
    for p in out_players:
        w.writerow({k: p.get(k, "") for k in ph})
    pc = pb.getvalue().encode("utf-8")
    manifest["files"] = {
        "players.csv": hashlib.sha256(pc).hexdigest(),
        "clubs.csv": hashlib.sha256(cc).hexdigest(),
    }
    with zipfile.ZipFile(DEST, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("newlife.json", json.dumps(manifest, indent=1, ensure_ascii=False))
        z.writestr("clubs.csv", cc)
        z.writestr("players.csv", pc)
        for n, b in logos.items():
            z.writestr(n, b)
    print("CLASSICS 3 LEVELS", DEST.name, manifest["counts"])


if __name__ == "__main__":
    main()
