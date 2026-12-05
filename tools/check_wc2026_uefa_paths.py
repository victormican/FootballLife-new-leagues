r"""python check_wc2026_uefa_paths.py --world <livecpk world> [--json <pots>]

Check that the four UEFA World Cup 2026 play-off path cups (2004..2007) are
seeded by the Nations League pots: one club from each pot, in the order
Pot 1, Pot 2, Pot 3, Pot 4, so the semi-finals are Pot 1 v Pot 4 and
Pot 2 v Pot 3.
"""

import argparse, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
POTS = ROOT / "data" / "wc2026_uefa_playoff_pots.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--json", default=str(POTS))
    a = ap.parse_args()
    data = json.loads(Path(a.json).read_text(encoding="utf-8"))
    pots = {int(k): [e["id"] for e in v] for k, v in data["pots"].items()}
    world = Path(a.world) / "fl26world.txt"
    cups = {}
    for line in world.open(encoding="utf-8-sig"):
        m = re.match(r"ccup (200[4-7]) .*?clubs=([0-9,]+)", line)
        if m:
            cups[int(m.group(1))] = [int(x) for x in m.group(2).split(",")]
    ok = True
    for reg, clubs in sorted(cups.items()):
        pot_of = {}
        for p, ids in pots.items():
            for c in ids:
                pot_of[c] = p
        if len(clubs) != 4 or any(c not in pot_of for c in clubs):
            print("FAIL", reg, clubs, "not four pot clubs")
            ok = False
            continue
        got = [pot_of[c] for c in clubs]
        if got != [1, 2, 3, 4]:
            print("FAIL", reg, clubs, "pots", got, "not 1,2,3,4")
            ok = False
        else:
            print(
                "OK  %d: Pot1 %d v Pot4 %d; Pot2 %d v Pot3 %d"
                % (reg, clubs[0], clubs[3], clubs[1], clubs[2])
            )
    print("OK" if ok else "FAILED")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
