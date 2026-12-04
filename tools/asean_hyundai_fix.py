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

CID = 3190
REG, KO = 58008, 58009

# ASEAN Hyundai Cup 2026: the real draw (AFF, 15 January 2026).
# A: Vietnam, Singapore, Indonesia, Cambodia, Timor-Leste.
# B: Thailand, Malaysia, Philippines, Myanmar, Laos.
TEAMS = [1033, 1027, 5750, 1006, 6068, 1031, 1017, 1025, 1020, 5988]


def main():
    comp = bytearray(pesdb.wesys_unpack((DB / "Competition.bin").read_bytes()))
    regs = bytearray(
        pesdb.wesys_unpack((DB / "CompetitionRegulation.bin").read_bytes())
    )
    ents = bytearray(pesdb.wesys_unpack((DB / "CompetitionEntry.bin").read_bytes()))
    heads = {
        n: (DB / (n + ".bin")).read_bytes()[:3]
        for n in ("Competition", "CompetitionRegulation", "CompetitionEntry")
    }

    if not any(M.comp_cid(comp, o) == CID for o in range(0, len(comp), M.COMP)):
        raise SystemExit("cid 3190 not found")

    rows = [o for o in range(0, len(ents), M.ENT) if M.ent_cid(ents, o) == CID]
    if not rows:
        eid = max(
            int.from_bytes(ents[o : o + 4], "little")
            for o in range(0, len(ents), M.ENT)
            if int.from_bytes(ents[o : o + 4], "little") != 0xFFFFFFFF
        )
        for order, team in enumerate(TEAMS, 1):
            eid += 1
            ents.extend(pesdb.entry_pack(team, eid, CID, order))

    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    done = False
    for i, line in enumerate(lines):
        if line.startswith("ccup %d " % REG):
            lines[i] = (
                "ccup %d ko=%d groups=2 group_size=5 qual=2 entry=%s clubs=%s "
                "order=1 rounds=4 gdays=205,208,211,214 days=227,230,235,238 fill=200 "
                "national=1 from=2026 until=2026 name=ASEAN Hyundai Cup"
                % (REG, KO, ",".join("0:0" for _ in TEAMS), ",".join(map(str, TEAMS)))
            )
            done = True
        elif line.startswith("ccup 58006 ") and "rounds=" not in line:
            lines[i] = line.replace(" name=Shopee Cup", " rounds=5 name=Shopee Cup")
    if not done:
        raise SystemExit("ccup 58008 not found")

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("asean-hyundai-fix-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    for n in ("Competition", "CompetitionRegulation", "CompetitionEntry"):
        shutil.copy2(DB / (n + ".bin"), bak / (n + ".bin"))
    shutil.copy2(WF, bak / "fl26world.txt")
    (DB / "Competition.bin").write_bytes(
        pesdb.wesys_pack(bytes(comp), heads["Competition"])
    )
    (DB / "CompetitionRegulation.bin").write_bytes(
        pesdb.wesys_pack(bytes(regs), heads["CompetitionRegulation"])
    )
    (DB / "CompetitionEntry.bin").write_bytes(
        pesdb.wesys_pack(bytes(ents), heads["CompetitionEntry"])
    )
    WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    MOD_WF.write_text(ending.join(lines) + ending, encoding="utf-8")
    print("ASEAN Hyundai fixed", TEAMS)
    print("backup", bak)


if __name__ == "__main__":
    main()
