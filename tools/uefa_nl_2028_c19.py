import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, "tools")
import mkleague as M
import pesdb

M.CID_WIDE = True
WORLD = Path(
    r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
)
DB = WORLD / "common/etc/pesdb"
WF = WORLD / "fl26world.txt"
MOD_WF = WORLD.parent.parent / "modules" / "fl26world.txt"
REG = 58062
RUSSIA = 31

# The current C list, plus Russia: the real 2028-29 League C has 19 teams (55 UEFA members)
C = [
    1171,
    1172,
    1173,
    1169,
    18,
    1183,
    1167,
    59,
    1176,
    1182,
    27,
    1179,
    5439,
    1181,
    1166,
    1178,
    1168,
    1177,
    RUSSIA,
]
assert len(C) == 19


def main():
    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    got = 0
    for i, line in enumerate(lines):
        if not line.startswith("ccup %d " % REG):
            continue
        line = re.sub(r"entry=[\d:,]+", "entry=" + ",".join("0:0" for _ in C), line)
        line = re.sub(r"clubs=[\d,]+", "clubs=" + ",".join(map(str, C)), line)
        if "sizes=" not in line:
            line = line.replace("group_size=6 ", "group_size=6 sizes=6,6,7 ", 1)
        lines[i] = line
        got += 1
    if got != 1:
        raise SystemExit("ccup %d not found" % REG)

    regs = bytearray(
        pesdb.wesys_unpack((DB / "CompetitionRegulation.bin").read_bytes())
    )
    heads = (DB / "CompetitionRegulation.bin").read_bytes()[:3]
    for rid, teams in ((REG, 19), (REG + 1024, 6), (REG + 2048, 7)):
        o = next(
            (
                x
                for x in range(0, len(regs), M.REG)
                if int.from_bytes(regs[x + M.R_ID : x + M.R_ID + 2], "little") == rid
            ),
            None,
        )
        if o is None:
            raise SystemExit("reg %d not found" % rid)
        regs[o + M.R_TEAMS] = (regs[o + M.R_TEAMS] & 0xC0) | teams

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("uefa-nl-c19-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    shutil.copy2(WF, bak / "fl26world.txt")
    shutil.copy2(DB / "CompetitionRegulation.bin", bak / "CompetitionRegulation.bin")
    (DB / "CompetitionRegulation.bin").write_bytes(pesdb.wesys_pack(bytes(regs), heads))
    WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    MOD_WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    print("C19", C)
    print("backup", bak)


if __name__ == "__main__":
    main()
