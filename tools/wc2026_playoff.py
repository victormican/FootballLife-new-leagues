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
WC_REG = 34
PLAY_CID = 3321
SEMI, FINAL_A, FINAL_B = 58180, 58181, 58182
FIXED = 0x50000000
WIN = 0x20000000
NEW_CALEDONIA, JAMAICA, BOLIVIA, SURINAME = 6123, 41, 1128, 6118
DR_CONGO, IRAQ = 1050, 1010
PLAYOFF = [
    (NEW_CALEDONIA, 1),
    (JAMAICA, 2),
    (BOLIVIA, 3),
    (SURINAME, 4),
    (DR_CONGO, 5),
    (IRAQ, 6),
]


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


def tag(row, cid, rid, name, teams):
    row = bytearray(row)
    row[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
    M.set_reg_cid(row, cid)
    row[M.R_TEAMS] = (row[M.R_TEAMS] & 0xC0) | teams
    M.put_names(row, 0, name)
    return row


def fixed(team):
    return FIXED | team


def win(reg, tie):
    return WIN | (reg << 8) | tie


def tcup_line(reg, fill, day, ties, until=2026):
    v = [reg, fill, 2049 | (until << 16), 1, 1 | (until << 16), day, day, len(ties)]
    for r, a, b in ties:
        v += [r, a, b]
    v.append(0)
    return "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)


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

    if find_comp(comp, PLAY_CID) is None:
        src = find_comp(comp, 27)
        c = bytearray(comp[src : src + M.COMP])
        M.set_comp_cid(c, PLAY_CID)
        M.put(c, M.CODE_OFF, "FL_REPECHONTE", M.COMP - M.CODE_OFF)
        comp.extend(c)

    for rid, teams in ((SEMI, 4), (FINAL_A, 2), (FINAL_B, 2)):
        if find_reg(regs, rid) is None:
            regs.extend(
                tag(tpl4, PLAY_CID, rid, "Repechaje intercontinental 2026", teams)
            )

    existing = {(e["comp"], e["team"]) for e in pesdb.entry_rows(ents)}
    eid = max(
        int.from_bytes(ents[o : o + 4], "little")
        for o in range(0, len(ents), M.ENT)
        if int.from_bytes(ents[o : o + 4], "little") != 0xFFFFFFFF
    )
    for team, slot in PLAYOFF:
        if (PLAY_CID, team) in existing:
            continue
        eid += 1
        ents.extend(pesdb.entry_pack(team, eid, PLAY_CID, slot))

    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    lines = [
        l
        for l in lines
        if not l.startswith(
            (
                "sline fl26_swiss_tcup %d " % SEMI,
                "sline fl26_swiss_tcup %d " % FINAL_A,
                "sline fl26_swiss_tcup %d " % FINAL_B,
            )
        )
    ]
    lines.append(
        tcup_line(
            SEMI,
            80,
            85,
            [
                (0, fixed(NEW_CALEDONIA), fixed(JAMAICA)),
                (0, fixed(BOLIVIA), fixed(SURINAME)),
            ],
        )
    )
    lines.append(tcup_line(FINAL_A, 88, 90, [(0, fixed(DR_CONGO), win(SEMI, 0))]))
    lines.append(tcup_line(FINAL_B, 88, 90, [(0, fixed(IRAQ), win(SEMI, 1))]))

    # the World Cup's last two places now come from the two play-off finals
    wc = next(l for l in lines if l.startswith("ccup %d " % WC_REG))
    field = [e for e in pesdb.entry_rows(ents) if e["comp"] == 27]
    teams = [
        e["team"]
        for e in sorted(field, key=lambda e: e["slot"])
        if e["team"] not in (DR_CONGO, IRAQ)
    ]
    if len(teams) != 46:
        raise SystemExit(
            "the native World Cup has %d direct teams, not 46" % len(teams)
        )
    new_wc = (
        "ccup %d ko=35 groups=12 group_size=4 qual=8 entry=%s clubs=%s "
        "from=%d:53:0:w,%d:53:0:w national=1 rounds=3 gdays=162,168,174 "
        "days=178,184,189,194,199 fill=160 from=2026 until=2026 name=Mundial 2026"
        % (
            WC_REG,
            ",".join("0:0" for _ in range(48)),
            ",".join(map(str, teams)),
            FINAL_A,
            FINAL_B,
        )
    )
    lines = [l if not l.startswith("ccup %d " % WC_REG) else new_wc for l in lines]

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("wc2026-playoff-" + stamp)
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
    for l in lines:
        if l.startswith("sline fl26_swiss_tcup %d " % (SEMI,)) or l.startswith(
            (
                "sline fl26_swiss_tcup %d " % FINAL_A,
                "sline fl26_swiss_tcup %d " % FINAL_B,
            )
        ):
            print(l)
    print(new_wc)
    print("backup", bak)


if __name__ == "__main__":
    main()
