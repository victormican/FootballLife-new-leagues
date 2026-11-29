"""One-off: fetch the real 512 px logos for competitions this world adds.

Sources are football-logos.cc and are credited in the vault. The PNGs are kept in
tools/data/tournament_emblems/ so installing the world never needs the network.
"""

import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "tournament_emblems")
SOURCES = {
    "1319_leagues-cup.png": "https://assets.football-logos.cc/logos/tournaments/512x512/leagues-cup.88c0f698.png",
    "1320_concacaf-caribbean-cup.png": "https://assets.football-logos.cc/logos/tournaments/512x512/concacaf-caribbean-cup.9b5f9909.png",
    "1321_concacaf-central-american-cup.png": "https://assets.football-logos.cc/logos/tournaments/512x512/concacaf-central-american-cup.4ad0a19c.png",
    "510_supercopa-rei.png": "https://assets.football-logos.cc/logos/brazil/512x512/supercopa-rei.a7a4b6cd.png",
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, url in SOURCES.items():
        path = os.path.join(OUT, name)
        if os.path.isfile(path) and os.path.getsize(path) > 1000:
            print("have", name, os.path.getsize(path))
            continue
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        if not data.startswith(b"\x89PNG"):
            raise SystemExit("not a PNG: " + url)
        with open(path, "wb") as f:
            f.write(data)
        print("saved", name, len(data))


if __name__ == "__main__":
    main()
