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
REG, CID = 58183, 3322
FEED = 20
WC_REG = 34
CONMEBOL = [50, 51, 44, 49, 45, 48, 1128, 1129, 46, 47]
DIRECT = [50, 51, 44, 49, 45, 48]
R_BACK, R_GROUP, R_GROUPS = 0x06, 0x0A, 0x10


def find_reg(regs, rid):
    for o in range(0, len(regs), M.REG):
        if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == rid:
            return o
    return None


def find_comp(comp, cid):
    for o in range(0, len(comp), M.COMP):
        if M.comp_cid(comp, o) == cid:
            return o
    return None


def tag(row, cid, rid, name, teams, groups=None, back=None, group=None):
    row = bytearray(row)
    row[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
    M.set_reg_cid(row, cid)
    row[M.R_TEAMS] = (row[M.R_TEAMS] & 0xC0) | teams
    if back is not None:
        row[R_BACK : R_BACK + 2] = back.to_bytes(2, "little")
    if group is not None:
        row[R_GROUP] = group
    if groups is not None:
        row[R_GROUPS] = (row[R_GROUPS] & ~0x1F) | groups
    M.put_names(row, 0, name)
    return row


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
    tpl4 = bytearray(regs[find_reg(regs, 2104) : find_reg(regs, 2104) + M.REG])

    if find_comp(comp, CID) is None:
        src = find_comp(comp, 27)
        c = bytearray(comp[src : src + M.COMP])
        M.set_comp_cid(c, CID)
        M.put(c, M.CODE_OFF, "FL_CONMEBOLQ", M.COMP - M.CODE_OFF)
        comp.extend(c)
    if find_reg(regs, REG) is None:
        regs.extend(tag(tpl4, CID, REG, "Clasificatorias CONMEBOL 2026", 10, groups=2))
        for g in range(2):
            regs.extend(
                tag(
                    tpl4,
                    CID,
                    REG + 1024 * (g + 1),
                    "Clasificatorias CONMEBOL 2026",
                    5,
                    back=REG,
                    group=g,
                )
            )

    existing = {(e["comp"], e["team"]) for e in pesdb.entry_rows(ents)}
    eid = max(
        int.from_bytes(ents[o : o + 4], "little")
        for o in range(0, len(ents), M.ENT)
        if int.from_bytes(ents[o : o + 4], "little") != 0xFFFFFFFF
    )
    for slot, team in enumerate(CONMEBOL, 1):
        if (CID, team) in existing:
            continue
        eid += 1
        ents.extend(pesdb.entry_pack(team, eid, CID, slot))

    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    lines = [l for l in lines if not l.startswith("ccup %d " % REG)]
    line = (
        "ccup %d ko=0 groups=2 group_size=5 qual=0 entry=%s clubs=%s national=1 "
        "order=1 rounds=4 gdays=250,255,260,265 fill=245 from=2026 until=2026 "
        "feed=%d:10 name=Clasificatorias CONMEBOL 2026"
        % (REG, ",".join("0:0" for _ in CONMEBOL), ",".join(map(str, CONMEBOL)), FEED)
    )
    lines.append(line)

    wc = next(l for l in lines if l.startswith("ccup %d " % WC_REG))
    clubs = [int(x) for x in re.search(r"clubs=([\d,]+)", wc).group(1).split(",") if x]
    clubs = [c for c in clubs if c not in DIRECT]
    feed = ["%d:254:%d:l" % (0xE000 + FEED, p) for p in range(6)]
    finals = ["58181:53:0:w", "58182:53:0:w"]
    new_wc = (
        "ccup %d ko=35 groups=12 group_size=4 qual=8 entry=%s clubs=%s from=%s "
        "national=1 rounds=3 gdays=162,168,174 days=178,184,189,194,199 fill=160 "
        "from=2026 until=2026 name=Mundial 2026"
        % (
            WC_REG,
            ",".join("0:0" for _ in range(48)),
            ",".join(map(str, clubs)),
            ",".join(feed + finals),
        )
    )
    lines = [new_wc if l.startswith("ccup %d " % WC_REG) else l for l in lines]

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("wc2026-conmebol-" + stamp)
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
    print(new_wc)
    print("clubs", len(clubs), "from", len(feed) + len(finals))
    print("backup", bak)


if __name__ == "__main__":
    main()
