r"""python caf_draw.py [--rankings data/rankings.json] [--seed 2026] [--out data/caf_draw.json]

CAF World Cup qualifying draw: 54 teams in six pots of nine by the FIFA
ranking, drawn into nine groups of six, one team from each pot per group.
This is the format of the 2026 draw and the base for the next cycle; the
current world keeps its real 2026 groups.

  python tools/caf_draw.py --seed 2030 --out data/caf_draw_2030.json
"""

import argparse, json, random, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rankings as RK


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rankings", default=str(HERE.parent / "data" / "rankings.json"))
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default=str(HERE.parent / "data" / "caf_draw.json"))
    a = ap.parse_args()
    book = RK.Book.load(a.rankings)
    caf = [e for e in book.national if e.get("conf") == "CAF"]
    caf.sort(key=lambda e: -float(e.get("points", 0)))
    if len(caf) < 54:
        raise SystemExit("need 54 CAF teams, got %d" % len(caf))
    caf = caf[:54]
    pots = [caf[i : i + 9] for i in range(0, 54, 9)]
    rng = random.Random(a.seed)
    groups = [[] for _ in range(9)]
    for pot in pots:
        order = pot[:]
        rng.shuffle(order)
        for g, team in enumerate(order):
            groups[g].append(team)
    letters = "ABCDEFGHI"
    print("CAF draw, seed %d (pots by FIFA ranking)" % a.seed)
    for i, pot in enumerate(pots, 1):
        print("Pot %d: %s" % (i, ", ".join(e["name"] for e in pot)))
    print("")
    for g, letter in enumerate(letters):
        print("Group %s: %s" % (letter, ", ".join(e["name"] for e in groups[g])))
    clubs = [e["id"] for group in groups for e in group]
    print("")
    print("ccup clubs=%s" % ",".join(str(c) for c in clubs))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "seed": a.seed,
                "pots": [[e["id"] for e in pot] for pot in pots],
                "groups": {letters[g]: [e["id"] for e in groups[g]] for g in range(9)},
                "clubs": clubs,
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    print("written", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
