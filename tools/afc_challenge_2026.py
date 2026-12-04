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
REG, KO = 2067, 2068


def main():
    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    got = 0
    for i, line in enumerate(lines):
        if not line.startswith("ccup %d " % REG):
            continue
        entries = re.search(r"\bentry=([^ ]*)", line).group(1).split(",")
        alt = re.search(r"\balt=([^ ]*)", line).group(1) if " alt=" in line else ""
        entries = entries[:20]
        alts = []
        for a in alt.split(","):
            if not a:
                continue
            pos = int(a.split(":")[0])
            if pos <= len(entries):
                alts.append(a)
        line = (
            "ccup %d ko=%d groups=5 group_size=4 qual=8 entry=%s order=1 rounds=3 "
            "gdays=295,298,301 alt=%s comp=15 name=AFC Challenge League"
            % (REG, KO, ",".join(entries), ",".join(alts))
        )
        lines[i] = line
        got += 1
    if got != 1:
        raise SystemExit("ccup 2067 not found")

    regs = bytearray(
        pesdb.wesys_unpack((DB / "CompetitionRegulation.bin").read_bytes())
    )
    heads = (DB / "CompetitionRegulation.bin").read_bytes()[:3]
    for rid, teams in (
        (REG, 20),
        (KO, 8),
        (REG + 1024, 4),
        (REG + 2048, 4),
        (REG + 3072, 4),
        (REG + 4096, 4),
        (REG + 5120, 4),
    ):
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
    # the master says how many groups the competition has (0x10, low five bits)
    o = next(
        x
        for x in range(0, len(regs), M.REG)
        if int.from_bytes(regs[x + M.R_ID : x + M.R_ID + 2], "little") == REG
    )
    regs[o + 0x10] = (regs[o + 0x10] & ~0x1F) | 5

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("afc-challenge-20-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    shutil.copy2(WF, bak / "fl26world.txt")
    shutil.copy2(DB / "CompetitionRegulation.bin", bak / "CompetitionRegulation.bin")
    (DB / "CompetitionRegulation.bin").write_bytes(pesdb.wesys_pack(bytes(regs), heads))
    WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    MOD_WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    print(lines[[i for i, l in enumerate(lines) if l.startswith("ccup 2067")][0]])
    print("backup", bak)


if __name__ == "__main__":
    main()
