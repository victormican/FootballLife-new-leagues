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

CUP_CID, CUP_MASTER, CUP_KO, CUP_THIRD = 3227, 58064, 58067, 58068
CHA_CID, CHA_MASTER, CHA_KO = 3228, 58069, 58072

# 2026 FIFA ASEAN Cup: the real groups of the inaugural edition.
D1 = [
    (5750, 1003, 1017, 1027),  # A: Indonesia, Bangladesh, Malaysia, Singapore
    (1033, 1023, 1031, 1025),  # B: Vietnam, Pakistan, Thailand, Philippines
]
D2 = [
    (1007, 5988, 6051),  # A: Hong Kong, Laos, Brunei
    (1006, 1020, 6068),  # B: Cambodia, Myanmar, Timor-Leste
]

TAB = 0x10000000


def find_reg(regs, rid):
    for o in range(0, len(regs), M.REG):
        if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == rid:
            return o
    raise SystemExit("reg %d not found" % rid)


def find_comp(comp, cid):
    for o in range(0, len(comp), M.COMP):
        if M.comp_cid(comp, o) == cid:
            return o
    raise SystemExit("cid %d not found" % cid)


def add_reg(regs, src, rid, cid, teams, name):
    r = bytearray(regs[src : src + M.REG])
    r[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
    M.set_reg_cid(r, cid)
    r[M.R_TEAMS] = (r[M.R_TEAMS] & 0xC0) | teams
    M.put_names(r, 0, name)
    regs.extend(r)
    return r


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

    existing_cids = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    if CUP_CID in existing_cids or CHA_CID in existing_cids:
        raise SystemExit("cids 3227/3228 already exist")

    src_group = find_reg(regs, 41)  # EURO group stage: 4-club single round-robin
    src_ko = find_reg(regs, 42)  # EURO knockout: type 3
    tpl_comp = bytearray(comp[find_comp(comp, 3190) : find_comp(comp, 3190) + M.COMP])

    add_reg(regs, src_group, CUP_MASTER, CUP_CID, 8, "FIFA ASEAN Cup")
    add_reg(regs, src_group, CUP_MASTER + 1024, CUP_CID, 4, "FIFA ASEAN Cup")
    add_reg(regs, src_group, CUP_MASTER + 2048, CUP_CID, 4, "FIFA ASEAN Cup")
    add_reg(regs, src_ko, CUP_KO, CUP_CID, 2, "FIFA ASEAN Cup")
    add_reg(regs, src_ko, CUP_THIRD, CUP_CID, 2, "FIFA ASEAN Cup Third Place")
    add_reg(regs, src_group, CHA_MASTER, CHA_CID, 6, "FIFA ASEAN Challenge Cup")
    add_reg(regs, src_group, CHA_MASTER + 1024, CHA_CID, 3, "FIFA ASEAN Challenge Cup")
    add_reg(regs, src_group, CHA_MASTER + 2048, CHA_CID, 3, "FIFA ASEAN Challenge Cup")
    add_reg(regs, src_ko, CHA_KO, CHA_CID, 2, "FIFA ASEAN Challenge Cup")

    for cid, code, name in (
        (CUP_CID, "FIFA_ASEAN_CUP", "FIFA ASEAN Cup"),
        (CHA_CID, "FIFA_ASEAN_CHALLENGE", "FIFA ASEAN Challenge Cup"),
    ):
        c = bytearray(tpl_comp)
        M.set_comp_cid(c, cid)
        M.put(c, M.CODE_OFF, code, M.COMP - M.CODE_OFF)
        comp.extend(c)

    eid = max(
        int.from_bytes(ents[o : o + 4], "little")
        for o in range(0, len(ents), M.ENT)
        if int.from_bytes(ents[o : o + 4], "little") != 0xFFFFFFFF
    )
    for cid, groups in ((CUP_CID, D1), (CHA_CID, D2)):
        order = 0
        for group in groups:
            for team in group:
                eid += 1
                order += 1
                ents.extend(pesdb.entry_pack(team, eid, cid, order))

    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    lines = [
        l
        for l in lines
        if not (
            l.startswith("ccup %d " % CUP_MASTER)
            or l.startswith("ccup %d " % CHA_MASTER)
            or l.startswith("sline fl26_swiss_tcup %d " % CUP_THIRD)
        )
    ]

    d1 = [t for g in D1 for t in g]
    d2 = [t for g in D2 for t in g]
    lines.append(
        "ccup %d ko=%d groups=2 group_size=4 qual=1 entry=%s clubs=%s order=1 rounds=3 "
        "gdays=267,270,273 days=278 fill=260 national=1 from=2026 until=2026 name=FIFA ASEAN Cup"
        % (CUP_MASTER, CUP_KO, ",".join("0:0" for _ in d1), ",".join(map(str, d1)))
    )
    lines.append(
        "ccup %d ko=%d groups=2 group_size=3 qual=1 entry=%s clubs=%s order=1 rounds=3 "
        "gdays=267,270,273 days=276 fill=260 national=1 from=2026 until=2026 name=FIFA ASEAN Challenge Cup"
        % (CHA_MASTER, CHA_KO, ",".join("0:0" for _ in d2), ",".join(map(str, d2)))
    )
    src_a = TAB | (CUP_MASTER + 1024 << 8) | 2
    src_b = TAB | (CUP_MASTER + 2048 << 8) | 2
    until_2026 = 1 | (8 << 8) | (2026 << 16)
    from_2026_one_leg = 1 | (2026 << 16)
    lines.append(
        "sline fl26_swiss_tcup %d 274 %d 1 %d 277 277 1 0 %d %d 0"
        % (CUP_THIRD, until_2026, from_2026_one_leg, src_a, src_b)
    )

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("fifa-asean-" + stamp)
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
    print(
        "FIFA ASEAN Cup cid",
        CUP_CID,
        "reg",
        CUP_MASTER,
        "ko",
        CUP_KO,
        "third",
        CUP_THIRD,
    )
    print("FIFA ASEAN Challenge cid", CHA_CID, "reg", CHA_MASTER, "ko", CHA_KO)
    print("D1", d1)
    print("D2", d2)
    print("third place source", src_a, src_b)
    print("backup", bak)


if __name__ == "__main__":
    main()
