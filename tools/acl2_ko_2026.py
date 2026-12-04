import re
import shutil
import time
from pathlib import Path

WORLD = Path(
    r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
)
WF = WORLD / "fl26world.txt"
MOD_WF = WORLD.parent.parent / "modules" / "fl26world.txt"

TAB = 0x10000000
WIN = 0x20000000
GROUPS = [3091, 4115, 5139, 6163, 7187, 8211, 9235, 10259]
REG = 2060


def tab(reg, pos):
    return TAB | (reg << 8) | pos


def win(tie):
    return WIN | (REG << 8) | tie


def main():
    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    got = 0
    for i, line in enumerate(lines):
        if line.startswith("ccup 2059 "):
            line = line.replace(
                "ko=2060 groups=8 ", "ko=0 groups=8 group_size=4 qual=0 ", 1
            )
            if "rounds=6" not in line:
                line = line.replace(
                    " alt=", " rounds=6 gdays=258,273,294,308,329,343 alt=", 1
                )
            lines[i] = line
            got += 1
    if got != 1:
        raise SystemExit("ccup 2059 not found")

    ties = []
    for j in range(0, 8, 2):
        ties.append((0, tab(GROUPS[j], 1), tab(GROUPS[j + 1], 2)))
        ties.append((0, tab(GROUPS[j + 1], 1), tab(GROUPS[j], 2)))
    for j in range(4):
        ties.append((1, win(2 * j), win(2 * j + 1)))
    ties.append((2, win(8), win(9)))
    ties.append((2, win(10), win(11)))
    ties.append((3, win(12), win(13)))

    # R16 two legs and a real draw (bit 5, split 4+4 for West/East); QF, SF and final one match
    v = [
        REG,
        34,
        2049,
        4,
        2 | 0x20 | (4 << 8),
        41,
        48,
        1,
        62,
        62,
        1,
        97,
        97,
        1,
        136,
        136,
        len(ties),
    ]
    for r, a, b in ties:
        v += [r, a, b]
    v.append(0)
    line = "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)
    lines = [l for l in lines if not l.startswith("sline fl26_swiss_tcup %d " % REG)]
    lines.append(line)

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("acl2-ko-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    shutil.copy2(WF, bak / "fl26world.txt")
    WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    MOD_WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    print("ccup 2059 group-only + tcup 2060")
    print("ties", len(ties))
    print(line)
    print("backup", bak)


if __name__ == "__main__":
    main()
