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

CUPS = [
    dict(
        cid=3309,
        reg=58158,
        size=16,
        groups=4,
        name="UEFA U17 Championship",
        feed=1,
        rule=1,
        gdays=(130, 135, 140),
        fill=125,
        template=3229,
    ),
    dict(
        cid=3310,
        reg=58159,
        size=16,
        groups=4,
        name="AFC U17 Asian Cup",
        feed=2,
        rule=2,
        gdays=(130, 135, 140),
        fill=125,
        template=3229,
    ),
    dict(
        cid=3311,
        reg=58160,
        size=8,
        groups=2,
        name="UEFA U19 Championship",
        feed=11,
        rule=6,
        gdays=(170, 175, 180),
        fill=165,
        template=3230,
    ),
    dict(
        cid=3312,
        reg=58161,
        size=16,
        groups=4,
        name="AFC U20 Asian Cup",
        feed=0,
        rule=0,
        gdays=(170, 175, 180),
        fill=165,
        template=3230,
    ),
]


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

    def pick(cur, pool, cf, n, exclude=()):
        out = [t for t in cur if tconf(t) == cf and t not in exclude]
        for t in sorted(pool):
            if len(out) >= n:
                break
            if t not in out and t not in exclude and tconf(t) == cf:
                out.append(t)
        return out[:n]

    teams = {
        3309: pick(u17, pool17, 2, 16),
        3310: pick(u17, pool17, 3, 16, exclude=(80799,)),
        3311: pick(u20, pool20, 2, 8, exclude=(81324,)),
        3312: pick(u20, pool20, 3, 16, exclude=(81500,)),
    }
    for k, v in teams.items():
        assert len(v) == next(c["size"] for c in CUPS if c["cid"] == k), (k, len(v))

    src_comp17 = find_comp(comp, 3229)
    src_comp20 = find_comp(comp, 3230)
    master_tpl = bytearray(regs[find_reg(regs, 34) : find_reg(regs, 34) + M.REG])
    eid = max(
        int.from_bytes(ents[o : o + 4], "little")
        for o in range(0, len(ents), M.ENT)
        if int.from_bytes(ents[o : o + 4], "little") != 0xFFFFFFFF
    )
    for cdef in CUPS:
        cid, reg, size, groups = cdef["cid"], cdef["reg"], cdef["size"], cdef["groups"]
        if cid in {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}:
            continue
        c = bytearray(
            comp[
                src_comp17 if cdef["template"] == 3229 else src_comp20 : (
                    src_comp17 if cdef["template"] == 3229 else src_comp20
                )
                + M.COMP
            ]
        )
        M.set_comp_cid(c, cid)
        M.put(
            c,
            M.CODE_OFF,
            "FL_%s" % cdef["name"].replace(" ", "_")[:24],
            M.COMP - M.CODE_OFF,
        )
        comp.extend(c)
        regs.extend(tag(master_tpl, cid, reg, cdef["name"], size, groups=groups))
        for g in range(groups):
            regs.extend(
                tag(
                    master_tpl,
                    cid,
                    reg + 1024 * (g + 1),
                    cdef["name"],
                    4,
                    back=reg,
                    group=g,
                )
            )
        order = 0
        for team in teams[cid]:
            order += 1
            eid += 1
            ents.extend(pesdb.entry_pack(team, eid, cid, order))
        feedpart = " feed=%d:%d" % (cdef["feed"], cdef["rule"]) if cdef["feed"] else ""
        line = (
            "ccup %d ko=0 groups=%d group_size=4 qual=0 entry=%s clubs=%s national=1 "
            "order=1 rounds=3 gdays=%s fill=%d from=2026 until=2026%s name=%s"
            % (
                reg,
                groups,
                ",".join("0:0" for _ in teams[cid]),
                ",".join(map(str, teams[cid])),
                ",".join(map(str, cdef["gdays"])),
                cdef["fill"],
                feedpart,
                cdef["name"],
            )
        )
        lines.append(line)
        print(line)

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:\FL27-backups") / ("youth-feed-uefa-afc-" + stamp)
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
    print("backup", bak)


if __name__ == "__main__":
    main()
