import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, "tools")
import pesdb

WORLD = Path(
    r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
)
DB = WORLD / "common/etc/pesdb"
WF = WORLD / "fl26world.txt"
MOD_WF = WORLD.parent.parent / "modules" / "fl26world.txt"
REG, KO, CID = 34, 35, 27


def main():
    entries = pesdb.wesys_unpack((DB / "CompetitionEntry.bin").read_bytes())
    teams = [
        e["team"]
        for e in sorted(
            (e for e in pesdb.entry_rows(entries) if e["comp"] == CID),
            key=lambda e: e["slot"],
        )
    ]
    if len(teams) != 48:
        raise SystemExit("the native World Cup has %d teams, not 48" % len(teams))
    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = [l for l in text.splitlines() if not l.startswith("ccup %d " % REG)]
    line = (
        "ccup %d ko=%d groups=12 group_size=4 qual=8 entry=%s clubs=%s national=1 "
        "rounds=3 gdays=162,168,174 days=178,184,189,194,199 fill=160 "
        "from=2026 until=2026 name=Mundial 2026"
        % (REG, KO, ",".join("0:0" for _ in teams), ",".join(map(str, teams)))
    )
    lines.append(line)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("wc2026-takeover-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    shutil.copy2(WF, bak / "fl26world.txt")
    WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    MOD_WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    print(line)
    print("backup", bak)


if __name__ == "__main__":
    main()
