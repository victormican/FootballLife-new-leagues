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

T_COUNTRY = 0x46
R_BACK, R_GROUP, R_GROUPS = 0x06, 0x0A, 0x10
TAB = 0x10000000
CLOSE = 0xC0000000

# cid, master reg, knockout, third-place, name, group days, knockout days, fill, third fill/match
TOURNAMENTS = [
    (
        3229,
        1927,
        58074,
        58077,
        "Mundial Sub-20",
        (267, 270, 273),
        (278, 282, 286, 290, 294),
        260,
        291,
        293,
    ),
    (
        3230,
        1928,
        58076,
        58078,
        "Mundial Sub-17",
        (308, 311, 314),
        (319, 323, 327, 331, 335),
        301,
        332,
        334,
    ),
]
CATEGORY = {3229: "Sub-20", 3230: "Sub-17"}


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

    raw = pesdb.wesys_unpack((DB / "Team.bin").read_bytes())
    names, country = {}, {}
    for o in range(0, len(raw), 1532):
        tid = int.from_bytes(raw[o + 8 : o + 12], "little")
        names[tid] = (
            raw[o + 368 : o + 368 + 70].split(b"\0")[0].decode("utf-8", "ignore")
        )
        country[tid] = (
            int.from_bytes(raw[o + T_COUNTRY : o + T_COUNTRY + 2], "little") >> 2
        ) & 0x1FF
    by_name = {}
    by_country = {}
    for tid, n in names.items():
        by_name[n] = tid
        by_country.setdefault(country.get(tid), []).append(tid)

    senior = []
    for o in range(0, len(ents), M.ENT):
        if M.ent_cid(ents, o) == 27:
            tid = int.from_bytes(ents[o : o + 4], "little")
            if tid not in (0, 0xFFFFFFFF):
                senior.append(tid)
    if len(senior) != 48:
        raise SystemExit("senior World Cup entries %d, not 48" % len(senior))

    def youth(team, cat):
        n = names.get(team, "")
        tid = by_name.get(n + " " + cat)
        if tid:
            return tid
        c = country.get(team)
        cand = [
            x for x in by_country.get(c, []) if names.get(x, "").endswith(" " + cat)
        ]
        if len(cand) == 1:
            return cand[0]
        raise SystemExit("no %s team for %s (%s, country %s)" % (cat, team, n, c))

    src_comp = find_comp(comp, 27)
    comp_tpl = bytearray(comp[src_comp : src_comp + M.COMP])
    master_tpl = bytearray(regs[find_reg(regs, 34) : find_reg(regs, 34) + M.REG])
    ko_tpl = bytearray(regs[find_reg(regs, 35) : find_reg(regs, 35) + M.REG])

    existing = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    if any(t[0] in existing for t in TOURNAMENTS):
        raise SystemExit("cid 3229 or 3230 already exists")

    eid = max(
        int.from_bytes(ents[o : o + 4], "little")
        for o in range(0, len(ents), M.ENT)
        if int.from_bytes(ents[o : o + 4], "little") != 0xFFFFFFFF
    )
    text = WF.read_text(encoding="utf-8-sig")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()

    for (
        cid,
        master,
        ko,
        third,
        name,
        gdays,
        days,
        fill,
        third_fill,
        third_day,
    ) in TOURNAMENTS:
        cat = CATEGORY[cid]
        teams = [youth(t, cat) for t in senior]
        groups = [teams[i : i + 4] for i in range(0, 48, 4)]
        assert len(groups) == 12 and all(len(g) == 4 for g in groups)

        c = bytearray(comp_tpl)
        M.set_comp_cid(c, cid)
        M.put(
            c,
            M.CODE_OFF,
            "FL_U%s_WC" % ("20" if cat == "Sub-20" else "17"),
            M.COMP - M.CODE_OFF,
        )
        comp.extend(c)

        regs.extend(tag(master_tpl, cid, master, name, 48, groups=12))
        for g in range(12):
            regs.extend(
                tag(
                    master_tpl,
                    cid,
                    master + 1024 * (g + 1),
                    name,
                    4,
                    back=master,
                    group=g,
                )
            )
        regs.extend(tag(ko_tpl, cid, ko, name, 32))
        regs.extend(tag(ko_tpl, cid, third, name + " Third Place", 2))

        order = 0
        for group in groups:
            for team in group:
                eid += 1
                order += 1
                ents.extend(pesdb.entry_pack(team, eid, cid, order))

        lines.append(
            "ccup %d ko=%d groups=12 group_size=4 qual=8 entry=%s clubs=%s "
            "national=1 order=1 rounds=3 gdays=%s days=%s fill=%d "
            "from=2026 until=2026 name=%s"
            % (
                master,
                ko,
                ",".join("0:0" for _ in teams),
                ",".join(map(str, teams)),
                ",".join(map(str, gdays)),
                ",".join(map(str, days)),
                fill,
                name,
            )
        )
        src_a = CLOSE | (ko << 8) | (0x34 << 4) | 0
        src_b = CLOSE | (ko << 8) | (0x34 << 4) | 1
        until_2026 = 1 | (8 << 8) | (2026 << 16)
        from_2026_one_leg = 1 | (2026 << 16)
        lines.append(
            "sline fl26_swiss_tcup %d %d %d 1 %d %d %d 1 0 %d %d 0"
            % (
                third,
                third_fill,
                until_2026,
                from_2026_one_leg,
                third_day,
                third_day,
                src_a,
                src_b,
            )
        )
        print(name, "teams", len(teams), "groups", len(groups), "first", teams[:4])

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("u17-u20-" + stamp)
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
    print("backup", bak)


if __name__ == "__main__":
    main()
