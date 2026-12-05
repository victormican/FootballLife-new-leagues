r"""rankings.py -- national-team and club rankings for FL27.

The base is a JSON file with national and clubs lists.  update is an Elo step:
R' = R + K * (result - expected) * goal factor.  The same table is the
confederation ranking (filter by conf); the viewer in Mod Studio reads it and
the native module can write it back after matches.

  python tools/rankings.py show data/rankings.json [--clubs] [--conf UEFA]
  python tools/rankings.py update data/rankings.json 5 12 2 1 [--clubs]
  python tools/rankings.py pots data/rankings.json 16 [--clubs]
"""

import argparse, csv, json, math, sys
from pathlib import Path

CONFS = ["UEFA", "CONMEBOL", "CONCACAF", "AFC", "CAF", "OFC"]
DEFAULT = 1500.0


def entry(eid, name, conf, points=DEFAULT):
    return {
        "id": int(eid),
        "name": str(name),
        "conf": conf,
        "points": float(points),
        "played": 0,
        "w": 0,
        "d": 0,
        "l": 0,
        "gf": 0,
        "ga": 0,
    }


def _normalise(e):
    e.setdefault("points", DEFAULT)
    for k in ("played", "w", "d", "l", "gf", "ga"):
        e.setdefault(k, 0)
    e.setdefault("conf", "?")
    return e


class Book:
    def __init__(self, national=None, clubs=None):
        self.national = [_normalise(e) for e in (national or [])]
        self.clubs = [_normalise(e) for e in (clubs or [])]

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(data, list):
            return cls(national=data)
        return cls(data.get("national"), data.get("clubs"))

    def save(self, path):
        data = {"version": 1, "national": self.national, "clubs": self.clubs}
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(
            json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8"
        )

    def entries(self, clubs=False):
        return self.clubs if clubs else self.national

    def ranked(self, clubs=False, conf=None, search=""):
        out = [
            e
            for e in self.entries(clubs)
            if (not conf or conf == "All" or e.get("conf") == conf)
        ]
        if search:
            q = search.lower()
            out = [e for e in out if q in e.get("name", "").lower()]
        out.sort(key=lambda e: (-float(e.get("points", 0)), e.get("name", "")))
        for i, e in enumerate(out, 1):
            e["_rank"] = i
        return out

    def find(self, eid, clubs=False):
        for e in self.entries(clubs):
            if int(e["id"]) == int(eid):
                return e
        return None

    def pots(self, n, clubs=False):
        ranked = self.ranked(clubs)
        return [ranked[i : i + n] for i in range(0, len(ranked), n)]


def expected(ra, rb):
    return 1.0 / (1.0 + math.pow(10.0, (rb - ra) / 400.0))


def update_match(book, a_id, b_id, goals_a, goals_b, clubs=False, k=30.0, home_adv=0.0):
    a, b = book.find(a_id, clubs), book.find(b_id, clubs)
    if not a or not b:
        raise KeyError("team %s" % (a_id if not a else b_id))
    ra, rb = float(a["points"]), float(b["points"])
    ea = expected(ra + home_adv, rb)
    if goals_a > goals_b:
        sa = 1.0
    elif goals_a < goals_b:
        sa = 0.0
    else:
        sa = 0.5
    gd = abs(int(goals_a) - int(goals_b))
    factor = 1.0 + min(gd, 4) * 0.25
    delta = k * factor * (sa - ea)
    a["points"] = round(ra + delta, 2)
    b["points"] = round(rb - delta, 2)
    for e, gf, ga in ((a, goals_a, goals_b), (b, goals_b, goals_a)):
        e["played"] = int(e.get("played", 0)) + 1
        e["gf"] = int(e.get("gf", 0)) + int(gf)
        e["ga"] = int(e.get("ga", 0)) + int(ga)
        if gf > ga:
            e["w"] = int(e.get("w", 0)) + 1
        elif gf < ga:
            e["l"] = int(e.get("l", 0)) + 1
        else:
            e["d"] = int(e.get("d", 0)) + 1
    return a, b


def import_csv(path, default_conf="?"):
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rows.append(
                entry(
                    r.get("id", 0),
                    r.get("name", ""),
                    r.get("conf") or default_conf,
                    float(r.get("points") or DEFAULT),
                )
            )
    return rows


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("show", "update", "pots", "import"):
        print(__doc__)
        return 1
    cmd = a[0]
    path = Path(a[1])
    clubs = "--clubs" in a
    if cmd == "show":
        book = Book.load(path)
        conf = a[a.index("--conf") + 1] if "--conf" in a else None
        for e in book.ranked(clubs, conf):
            print(
                "%4d  %-32s %-9s %7.1f  %3d"
                % (e["_rank"], e["name"][:32], e["conf"], e["points"], e["played"])
            )
        return 0
    if cmd == "update":
        book = Book.load(path)
        args = a[3:7]
        update_match(
            book,
            int(args[0]),
            int(args[1]),
            int(args[2]),
            int(args[3]),
            clubs=clubs,
            k=float(a[a.index("--k") + 1]) if "--k" in a else 30.0,
        )
        book.save(path)
        print("updated", path)
        return 0
    if cmd == "pots":
        book = Book.load(path)
        n = int(a[2]) if len(a) > 2 else 4
        for i, pot in enumerate(book.pots(n, clubs), 1):
            print("Pot %d: %s" % (i, ", ".join(e["name"] for e in pot)))
        return 0
    if cmd == "import":
        rows = import_csv(a[1])
        Book(rows).save(a[2])
        print("imported", len(rows), "->", a[2])
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
