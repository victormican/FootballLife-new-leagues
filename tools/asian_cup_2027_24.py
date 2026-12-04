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
CID = 35
MASTER, KO = 44, 45
REGS = [44, 1068, 2092, 3116, 4140, 5164, 6188]  # master + six groups
TEAMS = [
    56,
    1013,
    1022,
    5757,
    1184,
    1002,
    1012,
    1011,
    55,
    1029,
    5751,
    54,
    57,
    1036,
    1010,
    1027,
    53,
    1032,
    1033,
    1034,
    52,
    1026,
    1031,
    5750,
]


def find_reg(regs, rid):
    return next(
        (
            o
            for o in range(0, len(regs), M.REG)
            if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == rid
        ),
        None,
    )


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
        raise SystemExit("cid 35 not found")

    # master + six group regs; the native group seasons give the template
    tpl = bytearray(regs[find_reg(regs, 44) : find_reg(regs, 44) + M.REG])
    for i, rid in enumerate(REGS):
        o = find_reg(regs, rid)
        if o is None:
            r = bytearray(tpl)
            r[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
            M.set_reg_cid(r, CID)
            M.put_names(r, 0, "AFC Asian Cup")
            regs.extend(r)
            o = len(regs) - M.REG
        teams = 24 if i == 0 else 4
        regs[o + M.R_TEAMS] = (regs[o + M.R_TEAMS] & 0xC0) | teams
    o = find_reg(regs, KO)
    if o is None:
        raise SystemExit("KO 45 not found")
    regs[o + M.R_TEAMS] = (regs[o + M.R_TEAMS] & 0xC0) | 16

    # replace the native 16 entries of cid 35 with the 24 finalists
    rows = [o for o in range(0, len(ents), M.ENT) if M.ent_cid(ents, o) == CID]
    eid = max(
        int.from_bytes(ents[o : o + 4], "little")
        for o in range(0, len(ents), M.ENT)
        if int.from_bytes(ents[o : o + 4], "little") != 0xFFFFFFFF
    )
    for o in reversed(rows):
        del ents[o : o + M.ENT]
    for order, team in enumerate(TEAMS, 1):
        eid += 1
        ents.extend(pesdb.entry_pack(team, eid, CID, order))

    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    lines = [l for l in lines if not l.startswith("ccup %d " % MASTER)]
    line = (
        "ccup %d ko=%d groups=6 group_size=4 qual=11 entry=%s clubs=%s national=1 "
        "order=1 rounds=3 gdays=357,360,363 days=1,5,10,16 fill=350 "
        "from=2027 until=2027 comp=35 name=AFC Asian Cup"
        % (MASTER, KO, ",".join("0:0" for _ in TEAMS), ",".join(map(str, TEAMS)))
    )
    lines.append(line)

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("asian-cup-24-" + stamp)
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
    print(line)
    print("backup", bak)


if __name__ == "__main__":
    main()
