import shutil
import time
from pathlib import Path

WORLD = Path(
    r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
)
WF = WORLD / "fl26world.txt"
MOD_WF = WORLD.parent.parent / "modules" / "fl26world.txt"

# 2027 Gold Cup: eight direct places (four CNL A quarter-final winners and the four
# CNL B group winners), a random guest from South America or Asia, seven prelim winners.
GUESTS = [
    44,
    45,
    46,
    47,
    48,
    49,
    50,
    51,
    1128,
    1129,  # CONMEBOL
    52,
    53,
    54,
    55,
    56,
    57,
    1010,
    1026,
    1032,
    1033,  # AFC
]
FROM = (
    [(2104, 51, k, 1) for k in range(4)]
    + [(58013, 52, 0, 0), (58013, 52, 1, 0), (58013, 53, 0, 1), (58013, 53, 0, 0)]
    + [(58063, 255, k, 1) for k in range(7)]
)
ENTRY = ",".join("0:0" for _ in range(16))


def main():
    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    new_line = None
    for i, line in enumerate(lines):
        if not line.startswith("ccup 2090 "):
            continue
        head = line.split(" entry=")[0]
        tail = line.split(" name=", 1)[1]
        guests = ",".join(str(x) for x in GUESTS)
        froms = ",".join(
            "%d:%d:%d:%s" % (reg, kind, slot, "w" if win else "l")
            for reg, kind, slot, win in FROM
        )
        new_line = (
            head
            + " entry="
            + ENTRY
            + " guest="
            + guests
            + " guestyear=2027 guestfixed=56"
            + " from="
            + froms
            + " fill=177 national=1 days=180,187,194,201,208,215 name="
            + tail
        )
        lines[i] = new_line
        break
    if not new_line:
        raise SystemExit("ccup 2090 not found")

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("goldcup-direct-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    shutil.copy2(WF, bak / "fl26world.txt")
    WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    MOD_WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    print(new_line)
    print("backup", bak)


if __name__ == "__main__":
    main()
