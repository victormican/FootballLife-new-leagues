"""Recover everything the stable world had that the built world lost.

    python tools/recover_missing.py --target <staging root> --stable <stable world root> [--apply]

Surgical post-build recovery (like conifa_expand/transplant_cups): clones from the stable
tables every team whose name is missing in the target (skipping name variants of teams
already there, matched by country id + similar name), transplants the stable cups whose
names are missing (entry/clubs/from remapped by league name and country id), and transplants
the stable leagues whose names are missing and whose clubs are mostly missing (majority
rule), with above/cup references remapped. Classic leagues keep menu group 12.
Dry run by default.
"""

import argparse
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb
import playeredit as E
import mkleague as M

WORLD = "_FL26SouthAmerica"
M.CID_WIDE = True


def norm(s):
    s = (
        unicodedata.normalize("NFKD", s or "")
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return re.sub(r"[^a-z0-9 ]", " ", s).strip()


def age_of(name):
    n = norm(name)
    m = re.search(r"(?:sub |u)(15|17|20|23)$", n)
    return int(m.group(1)) if m else None


def load_tables(world_dir):
    db = world_dir / "common/etc/pesdb"
    out = {}
    for name in (
        "Team.bin",
        "Player.bin",
        "PlayerAssignment.bin",
        "Competition.bin",
        "CompetitionRegulation.bin",
        "CompetitionEntry.bin",
    ):
        out[name] = bytearray(pesdb.wesys_unpack((db / name).read_bytes()))
    return db, out


def team_rows(team):
    for o in range(0, len(team), E.T_REC):
        nm = (
            team[o + 0x170 : o + 0x170 + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
        tid = int.from_bytes(team[o + 0x08 : o + 0x0C], "little")
        fid = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
        yield o, tid, nm, fid, bool(team[o + 0x53] & 0x80)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--target", required=True)
    ap.add_argument("--stable", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    tw = Path(args.target) / "SiderAddons/livecpk" / WORLD
    if not tw.exists():
        tw = Path(args.target)
    sw = Path(args.stable) / "SiderAddons/livecpk" / WORLD
    if not sw.exists():
        sw = Path(args.stable)
    tlines = (
        (tw / "fl26world.txt")
        .read_text(encoding="utf-8", errors="replace")
        .splitlines()
    )
    slines = (
        (sw / "fl26world.txt")
        .read_text(encoding="utf-8", errors="replace")
        .splitlines()
    )
    tdb, T = load_tables(tw)
    sdb, S = load_tables(sw)
    team = T["Team.bin"]
    steam = S["Team.bin"]

    def league_maps(lines):
        by_rid, by_name = {}, {}
        for L in lines:
            if L.startswith("league "):
                m = re.match(r"league (\d+)", L)
                n = re.search(r"name=(.*)$", L)
                if m and n:
                    by_rid[int(m.group(1))] = n.group(1)
                    by_name.setdefault(norm(n.group(1)), int(m.group(1)))
        return by_rid, by_name

    s_rid_name, _sbn = league_maps(slines)
    t_rid_name, t_name_rid = league_maps(tlines)

    # ---- teams missing in target (by name, with variant guard by fid+similar name)
    t_rows = list(team_rows(team))
    t_names = {norm(nm) for _o, _t, nm, _f, _nat in t_rows if nm}

    def jacc(a, b):
        A, B = set(norm(a).split()), set(norm(b).split())
        return len(A & B) / len(A | B) if A and B else 0.0

    t_by_fid = {}
    for _o, _t, nm, fid, _nat in t_rows:
        if nm:
            t_by_fid.setdefault(fid, []).append(nm)

    def variant_present(nm, fid):
        if norm(nm) in t_names:
            return True
        for cand in t_by_fid.get(fid, []):
            if jacc(nm, cand) >= 0.8:
                return True
        return False

    s_rows = [r for r in team_rows(steam) if r[2] and r[1]]
    missing_teams = [r for r in s_rows if not variant_present(r[2], r[3])]
    print("teams to clone:", len(missing_teams))

    # stable entry rows per cid (for league club lists)
    def entries_by_cid(ents):
        out = {}
        for o in range(0, len(ents), M.ENT):
            r = pesdb.entry_rows(ents[o : o + M.ENT])[0]
            out.setdefault(r["comp"], []).append(r["team"])
        return out

    s_ents_by_cid = entries_by_cid(S["CompetitionEntry.bin"])
    s_team_name = {tid: nm for _o, tid, nm, _f, _n in s_rows}

    def league_clubs_missing_frac(L):
        m = re.search(r"\bcid=(\d+)", L)
        if not m:
            return 0.0, 0
        clubs = [t for t in s_ents_by_cid.get(int(m.group(1)), []) if t != 0xFFFFFFFF]
        if not clubs:
            return 0.0, 0
        miss = sum(1 for t in clubs if norm(s_team_name.get(t, "")) not in t_names)
        return miss / len(clubs), len(clubs)

    missing_league_lines = []
    for L in slines:
        if not L.startswith("league "):
            continue
        nm = re.search(r"name=(.*)$", L).group(1)
        if norm(nm) in t_name_rid:
            continue
        frac, nclubs = league_clubs_missing_frac(L)
        if frac >= 0.5 or "classic" in norm(nm):
            missing_league_lines.append((L, nm, frac, nclubs))
    print(
        "leagues to transplant (majority clubs missing or Classic):",
        len(missing_league_lines),
    )
    for _L, nm, frac, nc in missing_league_lines[:24]:
        print("   %-40s clubs=%s missing=%.0f%%" % (nm[:40], nc, frac * 100))

    # stable ccups not in target by name
    def ccup_name(L):
        m = re.search(r"name=(.*)$", L)
        return m.group(1) if m else ""

    t_ccup_names = {norm(ccup_name(L)) for L in tlines if L.startswith("ccup ")}
    missing_ccups = [
        L
        for L in slines
        if L.startswith("ccup ") and norm(ccup_name(L)) not in t_ccup_names
    ]
    print("ccups to transplant:", len(missing_ccups))
    for L in missing_ccups[:24]:
        print("   CUP", ccup_name(L)[:70])

    if not args.apply:
        print("dry run done (no files written)")
        return

    # ---------------- apply
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = tw.parent / ("recover-backup-" + stamp)
    backup.mkdir(exist_ok=True)
    for name in (
        "Team.bin",
        "Player.bin",
        "PlayerAssignment.bin",
        "Competition.bin",
        "CompetitionRegulation.bin",
        "CompetitionEntry.bin",
    ):
        shutil.copy2(tdb / name, backup / name)
    shutil.copy2(tw / "fl26world.txt", backup / "fl26world.txt")
    print("backup:", backup)

    steam, splayer, sassign = S["Team.bin"], S["Player.bin"], S["PlayerAssignment.bin"]
    spids = {}
    for o in range(0, len(splayer), E.P_REC):
        spids[int.from_bytes(splayer[o + E.P_ID : o + E.P_ID + 4], "little")] = o
    smoves = {}
    for i2 in range(0, len(sassign), 16):
        smoves.setdefault(
            int.from_bytes(sassign[i2 + 8 : i2 + 12], "little"), []
        ).append(i2)

    used_tids = {tid for _o, tid, _n, _f, _nat in team_rows(team) if tid}
    used_alts = {
        int.from_bytes(team[o : o + 4], "little") for o in range(0, len(team), E.T_REC)
    }
    tid_next = [max(used_tids) + 1]
    alt_next = [max(used_alts) + 1]
    used_pids = {
        int.from_bytes(T["Player.bin"][o + E.P_ID : o + E.P_ID + 4], "little")
        for o in range(0, len(T["Player.bin"]), E.P_REC)
    }
    pid_next = [max(used_pids) + 1]
    eid_next = [
        max(
            int.from_bytes(T["PlayerAssignment.bin"][i2 : i2 + 4], "little")
            for i2 in range(0, len(T["PlayerAssignment.bin"]), 16)
        )
    ]

    def next_id(counter, used):
        while counter[0] in used:
            counter[0] += 1
        got = counter[0]
        used.add(got)
        counter[0] += 1
        return got

    # built tid by (fid, age) and by exact name for fallbacks
    built_tid_by_name = {}
    built_tid_by_fid_age = {}
    for o, tid, nm, fid, nat in team_rows(team):
        if nm and tid:
            built_tid_by_name.setdefault(norm(nm), tid)
            built_tid_by_fid_age.setdefault((fid, age_of(nm)), tid)

    # 1) clone missing teams (stable rows + rosters verbatim)
    tid_map = {}
    s_row_off = {tid: o for o, tid, nm, fid, nat in team_rows(steam) if tid}
    for o, stid, nm, fid, nat in missing_teams:
        tid = next_id(tid_next, used_tids)
        tid_map[stid] = tid
        row = bytearray(steam[o : o + E.T_REC])
        row[E.T_ID : E.T_ID + 4] = tid.to_bytes(4, "little")
        row[0x0C:0x10] = next_id(alt_next, used_alts).to_bytes(4, "little")
        team.extend(row)
        for ai in smoves.get(stid, []):
            pid = next_id(pid_next, used_pids)
            old_pid = int.from_bytes(sassign[ai + 4 : ai + 8], "little")
            src = spids[old_pid]
            a = bytearray(sassign[ai : ai + 16])
            eid_next[0] += 1
            a[0:4] = eid_next[0].to_bytes(4, "little")
            a[4:8] = pid.to_bytes(4, "little")
            a[8:12] = tid.to_bytes(4, "little")
            T["PlayerAssignment.bin"].extend(a)
            pr = bytearray(splayer[src : src + E.P_REC])
            pr[E.P_ID : E.P_ID + 4] = pid.to_bytes(4, "little")
            T["Player.bin"].extend(pr)
    print("teams cloned:", len(tid_map))

    def target_tid(stid):
        if stid in tid_map:
            return tid_map[stid]
        # stable team already in target: by (fid, age) then by exact name
        soff = s_row_off.get(stid)
        if soff is None:
            return None
        snm = (
            steam[soff + 0x170 : soff + 0x170 + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
        sfid = (int.from_bytes(steam[soff + 0x46 : soff + 0x48], "little") >> 2) & 0x1FF
        hit = built_tid_by_fid_age.get((sfid, age_of(snm)))
        if hit is not None:
            return hit
        return built_tid_by_name.get(norm(snm))

    comp = T["Competition.bin"]
    regs = T["CompetitionRegulation.bin"]
    ents = T["CompetitionEntry.bin"]
    scomp = S["Competition.bin"]
    sregs = S["CompetitionRegulation.bin"]
    sents = S["CompetitionEntry.bin"]
    taken_cids = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    taken_regs = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), M.REG)
    }

    # 09/12/2026: keep out of the game's own competition band (ids 1..255); see transplant_cups.
    def free_cid():
        c = 256
        while c in taken_cids:
            c += 1
        taken_cids.add(c)
        return c

    def free_rid():
        r = 300
        while r in taken_regs:
            r += 1
        taken_regs.add(r)
        return r

    def comp_off(blob, cid):
        for o in range(0, len(blob), M.COMP):
            if M.comp_cid(blob, o) == cid:
                return o
        return None

    def reg_off(blob, rid):
        for o in range(0, len(blob), M.REG):
            if int.from_bytes(blob[o + M.R_ID : o + M.R_ID + 2], "little") == rid:
                return o
        return None

    s_reg_cid = {}
    for o in range(0, len(sregs), M.REG):
        s_reg_cid[int.from_bytes(sregs[o + M.R_ID : o + M.R_ID + 2], "little")] = (
            M.reg_cid(sregs, o)
        )

    # target region per conf (most common in target league lines)
    from collections import Counter as _Counter

    _cr = {}
    for L in tlines:
        if L.startswith("league "):
            mf = re.search(r"\bconf=(\d+)", L)
            mr = re.search(r"\bregion=(\d+)", L)
            if mf and mr:
                _cr.setdefault(int(mf.group(1)), _Counter())[int(mr.group(1))] += 1
    conf_region = {k: v.most_common(1)[0][0] for k, v in _cr.items()}

    # 2) preallocate ids: ccups first (feeders), then leagues
    ccup_plan = []  # (stable_line, name, s_rid, s_cid, new_rid, new_cid, conf)
    for L in missing_ccups:
        nm = ccup_name(L)
        mreg = re.match(r"ccup (\d+)", L)
        if not mreg:
            continue
        s_rid = int(mreg.group(1))
        s_cid = s_reg_cid.get(s_rid)
        conf_code = None
        low = nm.lower()
        for pref, code in (
            ("uefa", 2),
            ("afc", 3),
            ("concacaf", 6),
            ("caf", 5),
            ("conmebol", 4),
            ("ofc", 7),
        ):
            if low.startswith(pref):
                conf_code = code
                break
        ccup_plan.append([L, nm, s_rid, s_cid, free_rid(), free_cid(), conf_code])
    reg_remap = {s_rid: new_rid for _L, _n, s_rid, _sc, new_rid, _nc, _cf in ccup_plan}
    # league rid map: existing by name + transplanted allocations
    league_rid_map = {}
    for s_rid2, sname in s_rid_name.items():
        if norm(sname) in t_name_rid:
            league_rid_map[s_rid2] = t_name_rid[norm(sname)]
    league_plan = []  # (stable_line, name, s_rid, s_cid, new_rid, new_cid, new_slot)
    used_slots = set()
    for L in tlines:
        m = re.search(r"\bslot=(\d+)", L)
        if L.startswith("league ") and m:
            used_slots.add(int(m.group(1)))
    free_slots = iter([s0 for s0 in range(362, 2048) if s0 not in used_slots])
    for L, nm, _frac, _nc in missing_league_lines:
        mreg = re.match(r"league (\d+)", L)
        mc = re.search(r"\bcid=(\d+)", L)
        if not mreg or not mc:
            continue
        s_rid = int(mreg.group(1))
        new_rid = free_rid()
        new_cid = free_cid()
        try:
            new_slot = next(free_slots)
        except StopIteration:
            print("no free slots left; league skipped:", nm)
            continue
        league_plan.append([L, nm, s_rid, int(mc.group(1)), new_rid, new_cid, new_slot])
        league_rid_map[s_rid] = new_rid
    print("ccups planned:", len(ccup_plan), "| leagues planned:", len(league_plan))

    def remap_rid_token(tok):
        parts = tok.split(":")
        if not parts or not parts[0].isdigit():
            return tok
        src = int(parts[0])
        if src == 0:
            return tok
        if src in reg_remap:
            parts[0] = str(reg_remap[src])
            return ":".join(parts)
        if src in league_rid_map:
            parts[0] = str(league_rid_map[src])
            return ":".join(parts)
        return tok

    # 3) write ccup records + lines
    new_ccup_lines = []
    for L, nm, s_rid, s_cid, new_rid, new_cid, conf_code in ccup_plan:
        sro = reg_off(sregs, s_rid)
        if sro is None:
            continue
        grow = bytearray(sregs[sro : sro + M.REG])
        grow[M.R_ID : M.R_ID + 2] = new_rid.to_bytes(2, "little")
        M.set_reg_cid(grow, new_cid)
        regs.extend(grow)
        if s_cid is not None:
            sco = comp_off(scomp, s_cid)
            if sco is not None:
                crow = bytearray(scomp[sco : sco + M.COMP])
                M.set_comp_cid(crow, new_cid)
                region = conf_region.get(conf_code) if conf_code else None
                if region is not None:
                    crow[M.REGION_OFF] = M.enc_region(region)
                comp.extend(crow)
                for eo in range(0, len(sents), M.ENT):
                    r = pesdb.entry_rows(sents[eo : eo + M.ENT])[0]
                    if r["comp"] != s_cid:
                        continue
                    team_id = r["team"]
                    if team_id != 0xFFFFFFFF:
                        nt = target_tid(team_id)
                        if nt is not None:
                            team_id = nt
                    ents.extend(pesdb.entry_pack(team_id, r["rowid"], new_cid, 0))
        newline = re.sub(r"^ccup \d+", "ccup %d" % new_rid, L)
        for key in ("entry", "from"):
            mm = re.search(r"\b%s=([^\s]+)" % key, newline)
            if mm:
                toks = [remap_rid_token(tok) for tok in mm.group(1).split(",")]
                newline = newline[: mm.start(1)] + ",".join(toks) + newline[mm.end(1) :]
        mc2 = re.search(r"\bclubs=([0-9,]+)", newline)
        if mc2:
            tids = []
            for x in mc2.group(1).split(","):
                if x.isdigit():
                    nt = target_tid(int(x))
                    tids.append(str(nt) if nt is not None else x)
                else:
                    tids.append(x)
            newline = newline[: mc2.start(1)] + ",".join(tids) + newline[mc2.end(1) :]
        mk = re.search(r"\bko=(\d+)", newline)
        if mk and int(mk.group(1)) != 0:
            newline = newline[: mk.start(1)] + str(new_cid) + newline[mk.end(1) :]
        new_ccup_lines.append(newline)
    print("ccups written:", len(new_ccup_lines))

    # 4) write league records + lines
    new_league_lines = []
    classic_slots = []
    for L, nm, s_rid, s_cid, new_rid, new_cid, new_slot in league_plan:
        sro = reg_off(sregs, s_rid)
        sco = comp_off(scomp, s_cid)
        if sro is None or sco is None:
            continue
        grow = bytearray(sregs[sro : sro + M.REG])
        grow[M.R_ID : M.R_ID + 2] = new_rid.to_bytes(2, "little")
        M.set_reg_cid(grow, new_cid)
        regs.extend(grow)
        crow = bytearray(scomp[sco : sco + M.COMP])
        M.set_comp_cid(crow, new_cid)
        comp.extend(crow)
        for eo in range(0, len(sents), M.ENT):
            r = pesdb.entry_rows(sents[eo : eo + M.ENT])[0]
            if r["comp"] != s_cid:
                continue
            team_id = r["team"]
            if team_id != 0xFFFFFFFF:
                nt = target_tid(team_id)
                if nt is not None:
                    team_id = nt
            ents.extend(pesdb.entry_pack(team_id, r["rowid"], new_cid, 0))
        newline = re.sub(r"^league \d+", "league %d" % new_rid, L)
        newline = re.sub(r"\bcid=\d+", "cid=%d" % new_cid, newline, count=1)
        newline = re.sub(r"\bslot=\d+", "slot=%d" % new_slot, newline, count=1)
        for key in ("above", "cup", "scup", "lcup"):
            mm = re.search(r"\b%s=(\d+)" % key, newline)
            if mm:
                v = int(mm.group(1))
                nv = league_rid_map.get(v) or reg_remap.get(v) or 0
                newline = newline[: mm.start(1)] + str(nv) + newline[mm.end(1) :]
        # drop builder group-set reference (host not transplanted)
        newline = re.sub(r"\bgroup=\d+\s*", "", newline)
        if "classic" in norm(nm):
            newline = re.sub(r"\bcountry=\d+", "country=0", newline, count=1)
            classic_slots.append(new_slot)
        new_league_lines.append(newline)
    print(
        "leagues written:",
        len(new_league_lines),
        "| classic league slots:",
        len(classic_slots),
    )

    out_lines = tlines + new_ccup_lines + new_league_lines
    # confgroups: slots/countries pairs for transplanted leagues (group by region mapping; classics -> 12)
    conf_i = next(i2 for i2, L in enumerate(out_lines) if L.startswith("confgroups "))
    conf = out_lines[conf_i]

    def pairs_of(line, key):
        mm = re.search(r"\b%s=(\S*)" % key, line)
        return (
            [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", mm.group(1))]
            if mm
            else []
        )

    regions_map = dict(pairs_of(conf, "regions"))
    slot_pairs, country_pairs = [], []
    for L0, nm, s_rid, s_cid, new_rid, new_cid, new_slot in league_plan:
        if new_slot in classic_slots:
            g = 12
        else:
            mr = re.search(r"\bregion=(\d+)", L0)
            g = regions_map.get(int(mr.group(1)), 0) if mr else 0
        slot_pairs.append((new_slot, g))
        mc0 = re.search(r"\bcountry=(\d+)", L0)
        if mc0 and "classic" not in norm(nm):
            country_pairs.append((new_slot, int(mc0.group(1))))
    for key, newpairs in (("slots", slot_pairs), ("countries", country_pairs)):
        mm = re.search(r"\b%s=(\S*)" % key, conf)
        pairs = [p for p in pairs_of(conf, key) if p[0] not in {n[0] for n in newpairs}]
        value = ",".join("%d:%d" % p for p in sorted(pairs + newpairs))
        conf = conf[: mm.start(1)] + value + conf[mm.end(1) :]
    out_lines[conf_i] = conf

    # flags for cloned teams: copy stable flag files by old tid name to new tid name
    flag_dir = tw / "common/render/symbol/flag"
    flag_dir.mkdir(parents=True, exist_ok=True)
    sflag_dir = sw / "common/render/symbol/flag"
    copied_flags = 0
    for stid, ntid in tid_map.items():
        for suf in ("_r.png", "_r_l.png", "_r_ll.png"):
            src = sflag_dir / ("e_%06d%s" % (stid, suf))
            if src.exists():
                shutil.copy2(src, flag_dir / ("e_%06d%s" % (ntid, suf)))
                copied_flags += 1
    print("flag files copied:", copied_flags)

    for name, blob in (
        ("Team.bin", team),
        ("Competition.bin", comp),
        ("CompetitionRegulation.bin", regs),
        ("CompetitionEntry.bin", ents),
    ):
        head = (tdb / name).read_bytes()[:3]
        (tdb / name).write_bytes(pesdb.wesys_pack(bytes(blob), head))
    player = T["Player.bin"]
    order = sorted(
        range(0, len(player), E.P_REC),
        key=lambda o: int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little"),
    )
    T["Player.bin"] = bytearray(b"".join(bytes(player[o : o + E.P_REC]) for o in order))
    (tdb / "Player.bin").write_bytes(pesdb.wesys_pack(bytes(T["Player.bin"])))
    (tdb / "PlayerAssignment.bin").write_bytes(
        pesdb.wesys_pack(bytes(T["PlayerAssignment.bin"]))
    )
    (tw / "fl26world.txt").write_text(
        chr(10).join(out_lines) + chr(10), encoding="utf-8"
    )
    print(
        "applied: teams +%d, leagues +%d, ccups +%d; backup %s"
        % (len(tid_map), len(new_league_lines), len(new_ccup_lines), backup)
    )


if __name__ == "__main__":
    main()
