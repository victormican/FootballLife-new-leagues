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
U20_MASTER, U20_KO, U17_MASTER = 1927, 58074, 1928


def main():
    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()

    u20 = next((l for l in lines if l.startswith("ccup %d " % U20_MASTER)), None)
    if not u20:
        raise SystemExit("U20 cup not found")
    clubs = [
        int(x) for x in re.search(r"\bclubs=([\d,]+)", u20).group(1).split(",") if x
    ]
    clubs = clubs[:24]
    assert len(clubs) == 24
    new20 = (
        "ccup %d ko=%d groups=6 group_size=4 qual=11 entry=%s clubs=%s national=1 "
        "order=1 rounds=3 gdays=260,263,266 days=270,274,278,282 fill=253 "
        "from=2027 until=2027 name=Mundial Sub-20"
        % (
            U20_MASTER,
            U20_KO,
            ",".join("0:0" for _ in clubs),
            ",".join(map(str, clubs)),
        )
    )
    idx = lines.index(u20)
    lines[idx] = new20

    for i, l in enumerate(lines):
        if l.startswith("ccup %d " % U17_MASTER):
            l = re.sub(r"from=2026", "from=2027", l)
            l = re.sub(r"until=2026", "until=2027", l)
            lines[i] = l
            break

    comp = bytearray(pesdb.wesys_unpack((DB / "Competition.bin").read_bytes()))
    regs = bytearray(
        pesdb.wesys_unpack((DB / "CompetitionRegulation.bin").read_bytes())
    )
    ents = bytearray(pesdb.wesys_unpack((DB / "CompetitionEntry.bin").read_bytes()))
    heads = {
        n: (DB / (n + ".bin")).read_bytes()[:3]
        for n in ("Competition", "CompetitionRegulation", "CompetitionEntry")
    }

    def regoff(rid):
        return next(
            (
                o
                for o in range(0, len(regs), M.REG)
                if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == rid
            ),
            None,
        )

    for rid, teams in [(U20_MASTER, 24), (U20_KO, 16)] + [
        (U20_MASTER + 1024 * (g + 1), 4) for g in range(6)
    ]:
        o = regoff(rid)
        if o is None:
            raise SystemExit("reg %d not found" % rid)
        regs[o + M.R_TEAMS] = (regs[o + M.R_TEAMS] & 0xC0) | teams

    # replace the U20 entries (cid 3229) with the 24 finalists
    rows = [o for o in range(0, len(ents), M.ENT) if M.ent_cid(ents, o) == 3229]
    eid = max(
        int.from_bytes(ents[o : o + 4], "little")
        for o in range(0, len(ents), M.ENT)
        if int.from_bytes(ents[o : o + 4], "little") != 0xFFFFFFFF
    )
    for o in reversed(rows):
        del ents[o : o + M.ENT]
    for order, team in enumerate(clubs, 1):
        eid += 1
        ents.extend(pesdb.entry_pack(team, eid, 3229, order))

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("u20-24-u17-2027-" + stamp)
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
    print(new20)
    print(
        "U17 2027 line", [l for l in lines if l.startswith("ccup %d " % U17_MASTER)][0]
    )
    print("backup", bak)


if __name__ == "__main__":
    main()
