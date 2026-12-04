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
T_COUNTRY = 0x46
R_BACK, R_GROUP, R_GROUPS = 0x06, 0x0A, 0x10
TAB = 0x10000000
WIN = 0x20000000

# cid, reg, size, groups, group_size, rounds, name, feed, rule, gdays, fill, template
CUPS = [
    (
        3313,
        58162,
        16,
        4,
        4,
        3,
        "CAF U17 Africa Cup of Nations",
        3,
        2,
        (130, 135, 140),
        125,
        3229,
    ),
    (
        3314,
        58163,
        16,
        4,
        4,
        3,
        "Concacaf U17 Championship",
        4,
        2,
        (130, 135, 140),
        125,
        3229,
    ),
    (
        3315,
        58164,
        10,
        2,
        5,
        4,
        "CONMEBOL U17 Championship",
        5,
        4,
        (130, 135, 140, 145),
        125,
        3229,
    ),
    (3316, 58165, 8, 2, 4, 3, "OFC U17 Championship", 0, 0, (130, 135, 140), 125, 3229),
    (
        3317,
        58166,
        16,
        4,
        4,
        3,
        "CAF U20 Africa Cup of Nations",
        0,
        0,
        (170, 175, 180),
        165,
        3230,
    ),
    (
        3318,
        58167,
        16,
        4,
        4,
        3,
        "Concacaf U20 Championship",
        0,
        0,
        (170, 175, 180),
        165,
        3230,
    ),
    (
        3319,
        58168,
        10,
        2,
        5,
        4,
        "CONMEBOL U20 Championship",
        15,
        6,
        (170, 175, 180, 185),
        165,
        3230,
    ),
    (
        3320,
        58169,
        8,
        2,
        4,
        3,
        "OFC U19 Championship",
        16,
        8,
        (170, 175, 180),
        165,
        3230,
    ),
]
U20_KOS = [
    (3312, 58173, "AFC U20 Asian Cup", [59185, 60209, 61233, 62257]),
    (3317, 58174, "CAF U20 Africa Cup of Nations", [59190, 60214, 61238, 62262]),
    (3318, 58175, "Concacaf U20 Championship", [59191, 60215, 61239, 62263]),
]
U17_HOST = 80799
U20_HOSTS = [81500, 81324]
INTER_REG = 58171
INTER_CID = 3230
OFC_FINAL_REG = 58172
RANK, LOSE = 0x40000000, 0x30000000
AFC_U20_GROUPS = [59185, 60209, 61233, 62257]  # 4 groups of 4
CONMEBOL_U20_GROUPS = [59192, 60216]  # 2 groups of 5
UEFA_U19_GROUPS = [59184, 60208]  # 2 groups of 4
OFC_U19_GROUPS = [59193, 60217]  # 2 groups of 4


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


def tab(reg, pos):
    return TAB | (reg << 8) | pos


def win(reg, tie):
    return WIN | (reg << 8) | tie


def lose(reg, tie):
    return LOSE | (reg << 8) | tie


def rank(g, n=1):
    return RANK | (g << 8) | n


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
    info = {}
    for o in range(0, len(raw), 1532):
        tid = int.from_bytes(raw[o + 8 : o + 12], "little")
        info[tid] = (
            raw[o + 368 : o + 368 + 70].split(b"\0")[0].decode("utf-8", "ignore")
        )
    text = WF.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    conf = {}
    for l in lines:
        if l.startswith("league ") and " Sub-" not in l:
            m = re.search(r"\bcountry=(\d+)", l)
            c = re.search(r"\bconf=(\d+)", l)
            if m and c and int(c.group(1)):
                conf[int(m.group(1))] = int(c.group(1))

    def tconf(tid):
        o = next(
            (
                o
                for o in range(0, len(raw), 1532)
                if int.from_bytes(raw[o + 8 : o + 12], "little") == tid
            ),
            None,
        )
        if o is None:
            return 0
        c = (
            int.from_bytes(raw[o + T_COUNTRY : o + T_COUNTRY + 2], "little") >> 2
        ) & 0x1FF
        return conf.get(c, 0)

    def current(key):
        l = next(x for x in lines if x.startswith(key))
        return [
            int(x) for x in re.search(r"clubs=([\d,]+)", l).group(1).split(",") if x
        ]

    u17 = current("ccup 1928 ")
    u20 = current("ccup 1927 ")
    pool17 = [t for t in info if info[t].endswith(" Sub-17")]
    pool20 = [t for t in info if info[t].endswith(" Sub-20")]

    def pick(cur, pool, cf, n):
        out = [t for t in cur if tconf(t) == cf]
        for t in sorted(pool):
            if len(out) >= n:
                break
            if t not in out and tconf(t) == cf:
                out.append(t)
        return out[:n]

    teams = {
        3313: pick(u17, pool17, 5, 16),
        3314: pick(u17, pool17, 6, 16),
        3315: pick(u17, pool17, 4, 10),
        3316: pick(u17, pool17, 7, 8),
        3317: pick(u20, pool20, 5, 16),
        3318: pick(u20, pool20, 6, 16),
        3319: pick(u20, pool20, 4, 10),
        3320: pick(u20, pool20, 7, 8),
    }
    for cid, v in teams.items():
        assert len(v) == next(c[2] for c in CUPS if c[0] == cid), (cid, len(v))

    comp17 = find_comp(comp, 3229)
    comp20 = find_comp(comp, 3230)
    master_tpl = bytearray(regs[find_reg(regs, 34) : find_reg(regs, 34) + M.REG])
    tpl4 = bytearray(regs[find_reg(regs, 2104) : find_reg(regs, 2104) + M.REG])
    eid = max(
        int.from_bytes(ents[o : o + 4], "little")
        for o in range(0, len(ents), M.ENT)
        if int.from_bytes(ents[o : o + 4], "little") != 0xFFFFFFFF
    )
    existing = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    for (
        cid,
        reg,
        size,
        groups,
        gsize,
        rounds,
        name,
        feed,
        rule,
        gdays,
        fill,
        template,
    ) in CUPS:
        if cid in existing:
            continue
        src = comp17 if template == 3229 else comp20
        c = bytearray(comp[src : src + M.COMP])
        M.set_comp_cid(c, cid)
        M.put(c, M.CODE_OFF, "FL_%s" % name.replace(" ", "_")[:24], M.COMP - M.CODE_OFF)
        comp.extend(c)
        regs.extend(tag(master_tpl, cid, reg, name, size, groups=groups))
        for g in range(groups):
            regs.extend(
                tag(
                    master_tpl,
                    cid,
                    reg + 1024 * (g + 1),
                    name,
                    gsize,
                    back=reg,
                    group=g,
                )
            )
        order = 0
        for team in teams[cid]:
            order += 1
            eid += 1
            ents.extend(pesdb.entry_pack(team, eid, cid, order))
        feedpart = " feed=%d:%d" % (feed, rule) if feed else ""
        line = (
            "ccup %d ko=0 groups=%d group_size=%d qual=0 entry=%s clubs=%s national=1 "
            "order=1 rounds=%d gdays=%s fill=%d from=2026 until=2026%s name=%s"
            % (
                reg,
                groups,
                gsize,
                ",".join("0:0" for _ in teams[cid]),
                ",".join(map(str, teams[cid])),
                rounds,
                ",".join(map(str, gdays)),
                fill,
                feedpart,
                name,
            )
        )
        lines.append(line)
        print(line)

    # U20 continental knockout: four quarter-finals from the group tables, then the semi-finals and final
    for cid, ko_reg, name, groups in U20_KOS:
        o = next(
            (
                o
                for o in range(0, len(regs), M.REG)
                if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == ko_reg
            ),
            None,
        )
        if o is None:
            regs.extend(tag(tpl4, cid, ko_reg, name, 8))
        ties = [
            (0, tab(groups[0], 1), tab(groups[1], 2)),
            (0, tab(groups[1], 1), tab(groups[0], 2)),
            (0, tab(groups[2], 1), tab(groups[3], 2)),
            (0, tab(groups[3], 1), tab(groups[2], 2)),
            (1, win(ko_reg, 0), win(ko_reg, 1)),
            (1, win(ko_reg, 2), win(ko_reg, 3)),
            (2, win(ko_reg, 4), win(ko_reg, 5)),
        ]
        v = [
            ko_reg,
            182,
            2049 | (2026 << 16),
            3,
            1 | (2026 << 16),
            190,
            190,
            1,
            194,
            194,
            1,
            198,
            198,
            len(ties),
        ]
        for r, a, b in ties:
            v += [r, a, b]
        v.append(0)
        line = "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)
        lines = [
            l for l in lines if not l.startswith("sline fl26_swiss_tcup %d " % ko_reg)
        ]
        lines.append(line)
        print(line)

    # the group cups no longer feed the World Cup directly: their quarter-final winners do
    for i, l in enumerate(lines):
        if l.startswith(("ccup 58161 ", "ccup 58166 ", "ccup 58167 ")):
            lines[i] = re.sub(r" feed=\d+:\d+", "", l)

    # U17: the CAF play-offs of the third-placed teams and the OFC semi-finals, final and third place
    caf_play = 58179
    o = next(
        (
            o
            for o in range(0, len(regs), M.REG)
            if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == caf_play
        ),
        None,
    )
    if o is None:
        regs.extend(tag(tpl4, 3313, caf_play, "CAF U17 Africa Cup of Nations", 4))
    caf_ties = [
        (0, tab(59186, 3), tab(60210, 3)),
        (0, tab(61234, 3), tab(62258, 3)),
    ]
    v = [
        caf_play,
        147,
        2049 | (2026 << 16),
        1,
        1 | (2026 << 16),
        150,
        150,
        len(caf_ties),
    ]
    for r, a, b in caf_ties:
        v += [r, a, b]
    v.append(0)
    line = "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)
    lines = [
        l for l in lines if not l.startswith("sline fl26_swiss_tcup %d " % caf_play)
    ]
    lines.append(line)
    print(line)

    ofc_semi, ofc_final, ofc_third = 58176, 58177, 58178
    for ko_reg, teams in ((ofc_semi, 4), (ofc_final, 2), (ofc_third, 2)):
        o = next(
            (
                o
                for o in range(0, len(regs), M.REG)
                if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == ko_reg
            ),
            None,
        )
        if o is None:
            regs.extend(tag(tpl4, 3316, ko_reg, "OFC U17 Championship", teams))
    ofc_lines = [
        (
            ofc_semi,
            [
                (0, tab(59189, 1), tab(60213, 2)),
                (0, tab(60213, 1), tab(59189, 2)),
            ],
            150,
        ),
        (ofc_final, [(0, win(ofc_semi, 0), win(ofc_semi, 1))], 154),
        (ofc_third, [(0, lose(ofc_semi, 0), lose(ofc_semi, 1))], 154),
    ]
    for ko_reg, ties, day in ofc_lines:
        v = [
            ko_reg,
            day - 3,
            2049 | (2026 << 16),
            1,
            1 | (2026 << 16),
            day,
            day,
            len(ties),
        ]
        for r, a, b in ties:
            v += [r, a, b]
        v.append(0)
        line = "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)
        lines = [
            l for l in lines if not l.startswith("sline fl26_swiss_tcup %d " % ko_reg)
        ]
        lines.append(line)
        print(line)

    for i, l in enumerate(lines):
        if l.startswith("ccup 58162 "):
            lines[i] = l.replace(" feed=3:3", " feed=3:2")
        elif l.startswith("ccup 58165 "):
            lines[i] = re.sub(r" feed=\d+:\d+", "", l)

    # intercontinental U20 play-off: four group A runners-up -> one leg semi-finals and final
    inter_off = next(
        (
            o
            for o in range(0, len(regs), M.REG)
            if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == INTER_REG
        ),
        None,
    )
    if inter_off is None:
        regs.extend(
            tag(tpl4, INTER_CID, INTER_REG, "Repechaje intercontinental Sub-20", 4)
        )
    # OFC U19 final: the two group winners; the winner goes to the World Cup, the loser to the play-off
    ofc_off = next(
        (
            o
            for o in range(0, len(regs), M.REG)
            if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
            == OFC_FINAL_REG
        ),
        None,
    )
    if ofc_off is None:
        regs.extend(tag(tpl4, 3320, OFC_FINAL_REG, "OFC U19 Championship", 2))
    ofc_v = [
        OFC_FINAL_REG,
        183,
        2049 | (2026 << 16),
        1,
        1 | (2026 << 16),
        185,
        185,
        1,
        0,
        tab(OFC_U19_GROUPS[0], 1),
        tab(OFC_U19_GROUPS[1], 1),
        0,
    ]
    ofc_line = "sline fl26_swiss_tcup " + " ".join(str(x) for x in ofc_v)
    lines = [
        l
        for l in lines
        if not l.startswith("sline fl26_swiss_tcup %d " % OFC_FINAL_REG)
    ]
    lines.append(ofc_line)
    print(ofc_line)

    # intercontinental U20 play-off: the best non-qualified of AFC/CONMEBOL/UEFA and the OFC final loser
    ties = [
        (0, rank(0), rank(1)),
        (0, lose(OFC_FINAL_REG, 0), rank(2)),
        (1, win(INTER_REG, 0), win(INTER_REG, 1)),
    ]
    v = [
        INTER_REG,
        187,
        2049 | (2026 << 16),
        2,
        1 | (2026 << 16),
        190,
        190,
        1,
        193,
        193,
        len(ties),
    ]
    for r, a, b in ties:
        v += [r, a, b]
    groups = [
        [tab(r, 2) for r in AFC_U20_GROUPS],
        [tab(r, 3) for r in CONMEBOL_U20_GROUPS],
        [tab(r, 3) for r in UEFA_U19_GROUPS],
    ]
    v.append(len(groups))
    for g in groups:
        v.append(len(g))
        v += g
    inter_line = "sline fl26_swiss_tcup " + " ".join(str(x) for x in v)
    lines = [
        l for l in lines if not l.startswith("sline fl26_swiss_tcup %d " % INTER_REG)
    ]
    lines.append(inter_line)
    print(inter_line)

    # the OFC champion now comes from the final, not from the group feed
    for i, l in enumerate(lines):
        if l.startswith("ccup 58169 "):
            lines[i] = re.sub(r" feed=\d+:\d+", "", l)

    # World Cups from the feeds
    def feed_from(fid, n):
        return ["%d:254:%d:l" % (0xE000 + fid, p) for p in range(n)]

    u17_from = []
    u17_from += feed_from(1, 11)
    u17_from += feed_from(2, 8)
    u17_from += feed_from(3, 8)
    u17_from += ["58179:52:0:w", "58179:52:1:w"]
    u17_from += feed_from(4, 8)
    u17_from += feed_from(5, 7)
    u17_from += ["58177:53:0:w", "58177:53:0:l", "58178:53:0:w"]
    u20_from = []
    u20_from += feed_from(11, 4)
    for _cid, ko, _name, _groups in U20_KOS:
        u20_from += ["%d:51:%d:w" % (ko, p) for p in range(4)]
    u20_from += feed_from(15, 4)
    u20_from.append("%d:53:0:w" % OFC_FINAL_REG)
    u20_from.append("%d:53:0:w" % INTER_REG)
    assert len(u17_from) == 47 and len(u20_from) == 22

    for i, l in enumerate(lines):
        if l.startswith("ccup 1928 "):
            lines[i] = (
                "ccup 1928 ko=58076 groups=12 group_size=4 qual=8 entry=%s clubs=%d from=%s "
                "national=1 order=1 rounds=3 gdays=308,311,314 days=319,323,327,331,335 "
                "fill=301 from=2027 until=2027 name=Mundial Sub-17"
                % (",".join("0:0" for _ in range(48)), U17_HOST, ",".join(u17_from))
            )
        elif l.startswith("ccup 1927 "):
            lines[i] = (
                "ccup 1927 ko=58074 groups=6 group_size=4 qual=11 entry=%s clubs=%s from=%s "
                "national=1 order=1 rounds=3 gdays=260,263,266 days=270,274,278,282 "
                "fill=253 from=2027 until=2027 name=Mundial Sub-20"
                % (
                    ",".join("0:0" for _ in range(24)),
                    ",".join(map(str, U20_HOSTS)),
                    ",".join(u20_from),
                )
            )

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("youth-feeds-all-" + stamp)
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
    WF.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    MOD_WF.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    print("u17 from", len(u17_from), "u20 from", len(u20_from))
    print("backup", bak)


if __name__ == "__main__":
    main()
