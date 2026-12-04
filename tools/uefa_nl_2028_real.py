import re
import shutil
import time
from pathlib import Path

WORLD = Path(
    r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
)
WF = WORLD / "fl26world.txt"
MOD_WF = WORLD.parent.parent / "modules" / "fl26world.txt"

# Real 2026-27 Nations League outcomes (UEFA, 20 Nov 2026) and the seeded sides of the
# two play-off rounds.  The seeded sides are provisional: the 2028 fill swaps the
# winner/loser of each tie from the career's March 2027 play-offs.
A = [
    9,
    5,
    8,
    14,
    10,
    16,
    6,
    7,  # quarter-finalists
    28,
    12,  # best third-placed: Greece, Italy
    21,
    2,
    17,
    11,  # League B winners: Austria, N. Ireland, Sweden, Switzerland
    15,
    1550,
    24,
    4,
]  # A/B seeded: Denmark, Serbia, Croatia, Wales
B = [
    13,
    29,  # worst A fourths: Czechia, Türkiye
    1170,
    22,
    1,
    23,  # A/B unseeded: Bosnia, Hungary, Ireland, Slovenia
    5440,
    19,
    3,
    30,  # B thirds: Kosovo, Poland, Scotland, Ukraine
    1165,
    1175,
    1551,
    20,  # C winners: Albania, Iceland, Montenegro, Slovakia
    1180,
    26,
    1174,
    1164,
]  # B/C seeded: North Macedonia, Romania, Georgia, Israel
C = [
    1171,
    1172,
    1173,
    1169,  # B/C unseeded: Cyprus, Estonia, Faroe, Belarus
    18,
    1183,
    1167,
    59,
    1176,
    1182,
    27,
    1179,  # C third/fourth
    5439,
    1181,
    1166,
    1178,
    1168,
    1177,
]  # League D: Gibraltar, Malta, Andorra, Lithuania, Azerbaijan, Liechtenstein

assert len(A) == 18 and len(B) == 18 and len(C) == 18


def main():
    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    done = 0
    for i, line in enumerate(lines):
        if line.startswith(("ccup 58058 ", "ccup 58060 ", "ccup 58062 ")):
            reg = int(line.split()[1])
            new = A if reg == 58058 else B if reg == 58060 else C
            line2, n = re.subn(
                r"clubs=[\d,]+", "clubs=" + ",".join(map(str, new)), line
            )
            if n == 1:
                lines[i] = line2
                done += 1
    if done != 3:
        raise SystemExit("expected 3 2028-29 cups, replaced %d" % done)
    if "nl2028 a=58058 b=58060 c=58062 ab=58042 bc=58043" not in lines:
        lines.append("nl2028 a=58058 b=58060 c=58062 ab=58042 bc=58043")
    if "uefa 48 0 12 17" not in lines:
        lines.append("uefa 48 0 12 17")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("uefa-nl-2028-real-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    shutil.copy2(WF, bak / "fl26world.txt")
    WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    MOD_WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    print("2028-29 A", len(A), "B", len(B), "C", len(C))
    print("backup", bak)


if __name__ == "__main__":
    main()
