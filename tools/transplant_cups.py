"""Transplant aligned cup definitions from the stable world into a built world.

    python tools/transplant_cups.py --target <staging root> --stable <stable world root> [--apply]

Replaces in the target: CONCACAF Champions Cup, Central American Cup, Caribbean Cup,
CFU Club Shield and Leagues Cup (the built versions are misaligned: wrong fields, no
Round One, no Shield->Caribbean link, no Leagues Cup at all). Adds from the stable world:
Shopee Cup, ASEAN Hyundai Cup (+ FIFA ASEAN cups), and every "World Cup 2026" qualifying
ccup of every confederation, with the region of their own confederation (so they list
under CONCACAF/OFC/... in the inventory, not UEFA). League-position sources are remapped
by league name, club tids by country id, feeder-cup references by transplant order.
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
TARGET_NAMES = {
    "concacaf champions cup",
    "central american cup",
    "caribbean cup",
    "caribbean cup third place",
    "cfu club shield",
    "leagues cup",
    "leagues cup third place",
    "shopee cup",
    "asean hyundai cup",
    "fifa asean cup",
    "fifa asean challenge cup",
}
REPLACE_NAMES = {
    "concacaf champions cup",
    "central american cup",
    "caribbean cup",
    "cfu club shield",
}
CONF_OF_NAME = [
    ("uefa", 2),
    ("afc", 3),
    ("concacaf", 6),
    ("caf", 5),
    ("conmebol", 4),
    ("ofc", 7),
]


def norm(s):
    s = (
        unicodedata.normalize("NFKD", s or "")
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return re.sub(r"[^a-z0-9 ]", " ", s).strip()


def load_tables(world_dir):
    db = world_dir / "common/etc/pesdb"
    out = {}
    for name in (
        "Team.bin",
        "Competition.bin",
        "CompetitionRegulation.bin",
        "CompetitionEntry.bin",
    ):
        out[name] = bytearray(pesdb.wesys_unpack((db / name).read_bytes()))
    return db, out


def league_maps(lines):
    by_rid, by_name = {}, {}
    for L in lines:
        if L.startswith("league "):
            m = re.search(r"^league (\d+)", L)
            n = re.search(r"name=(.*)$", L)
            if m and n:
                by_rid[int(m.group(1))] = n.group(1)
                by_name.setdefault(norm(n.group(1)), int(m.group(1)))
    return by_rid, by_name


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--target", required=True, help="staging root (holds SiderAddons/livecpk/...)"
    )
    ap.add_argument(
        "--stable", required=True, help="stable world root (source of the definitions)"
    )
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

    s_rid_name, _ = league_maps(slines)
    t_rid_name, t_name_rid = league_maps(tlines)

    # team id remap by country fid (senior teams only matter for national comps)
    def fid_tid_maps(team):
        by_fid = {}
        for o in range(0, len(team), E.T_REC):
            nm = (
                team[o + 0x170 : o + 0x170 + 70]
                .split(b"\0")[0]
                .decode("utf-8", "replace")
                .strip()
            )
            tid = int.from_bytes(team[o + 0x08 : o + 0x0C], "little")
            fid = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
            if tid:
                by_fid.setdefault(fid, []).append(tid)
        return by_fid

    s_fid_tid = {}
    for o in range(0, len(S["Team.bin"]), E.T_REC):
        tid = int.from_bytes(S["Team.bin"][o + 0x08 : o + 0x0C], "little")
        fid = (
            int.from_bytes(S["Team.bin"][o + 0x46 : o + 0x48], "little") >> 2
        ) & 0x1FF
        if tid:
            s_fid_tid[tid] = fid
    t_fid_tids = fid_tid_maps(T["Team.bin"])

    def remap_tid(stid):
        fid = s_fid_tid.get(stid)
        if fid is None:
            return None
        cands = t_fid_tids.get(fid, [])
        # prefer a national-bit senior team of that fid in target
        return cands[0] if len(cands) == 1 else (cands[0] if cands else None)

    # region per confederation in target (from its own league lines: most common region per conf)
    from collections import Counter

    conf_region = {}
    for L in tlines:
        if L.startswith("league "):
            mf = re.search(r"\bconf=(\d+)", L)
            mr = re.search(r"\bregion=(\d+)", L)
            if mf and mr:
                conf_region.setdefault(int(mf.group(1)), Counter())[
                    int(mr.group(1))
                ] += 1
    conf_region = {k: v.most_common(1)[0][0] for k, v in conf_region.items()}
    print("target regions by conf:", conf_region)

    # select stable ccup lines to transplant
    def conf_of_name(nm):
        low = nm.lower()
        for pref, code in CONF_OF_NAME:
            if low.startswith(pref):
                return code
        return None

    selected = []  # (line, name, confcode or None)
    for L in slines:
        if not L.startswith("ccup "):
            continue
        m = re.search(r"name=(.*)$", L)
        if not m:
            continue
        nm = m.group(1)
        nn = norm(nm)
        if nn in TARGET_NAMES or "world cup 2026" in nn:
            selected.append((L, nm, conf_of_name(nn)))
    print("stable ccups selected:", len(selected))
    for _L, nm, cc in selected:
        print("   conf=%s %s" % (cc, nm))

    # existing target ccups to replace (by name)
    t_ccup_by_name = {}
    for i, L in enumerate(tlines):
        if L.startswith("ccup "):
            m = re.search(r"name=(.*)$", L)
            if m:
                t_ccup_by_name.setdefault(norm(m.group(1)), []).append(i)
    replace_idx = set()
    for nm in REPLACE_NAMES:
        replace_idx.update(t_ccup_by_name.get(nm, []))
    print("target ccup lines to replace:", len(replace_idx))

    if not args.apply:
        # dry-run remap check for entries/clubs of selected lines
        bad = 0
        for L, nm, cc in selected:
            for tok in re.findall(r"(?:entry|from)=([^\s]+)", L):
                for part in tok.split(","):
                    bits = part.split(":")
                    if len(bits) >= 2 and bits[0].isdigit():
                        src = int(bits[0])
                        if (
                            src in s_rid_name
                            and norm(s_rid_name[src]) not in t_name_rid
                            and src >= 10000
                        ):
                            bad += 1
            for tok in re.findall(r"\bclubs=([0-9,]+)", L):
                for x in tok.split(","):
                    if x.isdigit() and remap_tid(int(x)) is None:
                        bad += 1
        print("dry run: unresolved remaps (coded sources excluded):", bad)
        print("dry run done (no files written)")
        return

    M.CID_WIDE = (
        True  # standalone run: cids past 255 (the build sets this via use_game)
    )
    # ---------------- apply: replace misaligned CONCACAF cups, transplant the rest
    import mkleague as Mx

    def conf_for_selected(nm, cc):
        if cc:
            return cc
        low = nm.lower()
        if low.startswith(
            ("central american", "caribbean", "cfu", "leagues cup", "concacaf")
        ):
            return 6
        if low.startswith(("shopee", "asean", "fifa asean")):
            return 3
        return 2

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = tw.parent / ("transplant-backup-" + stamp)
    backup.mkdir(exist_ok=True)
    for name in (
        "Competition.bin",
        "CompetitionRegulation.bin",
        "CompetitionEntry.bin",
    ):
        shutil.copy2(tdb / name, backup / name)
    shutil.copy2(tw / "fl26world.txt", backup / "fl26world.txt")
    print("backup:", backup)

    tcomp = T["Competition.bin"]
    tregs = T["CompetitionRegulation.bin"]
    tents = T["CompetitionEntry.bin"]
    scomp = S["Competition.bin"]
    sregs = S["CompetitionRegulation.bin"]
    sents = S["CompetitionEntry.bin"]

    def reg_offset(regs, rid):
        for o in range(0, len(regs), Mx.REG):
            if int.from_bytes(regs[o + Mx.R_ID : o + Mx.R_ID + 2], "little") == rid:
                return o
        return None

    def comp_offset(comp, cid):
        for o in range(0, len(comp), Mx.COMP):
            if Mx.comp_cid(comp, o) == cid:
                return o
        return None

    # 1) remove target ccups slated for replacement (records zeroed, lines dropped below)
    reg_remap = {}
    taken_cids = {Mx.comp_cid(tcomp, o) for o in range(0, len(tcomp), Mx.COMP)}
    taken_regs = {
        int.from_bytes(tregs[o + Mx.R_ID : o + Mx.R_ID + 2], "little")
        for o in range(0, len(tregs), Mx.REG)
    }
    removed_regs = set()
    for i2 in replace_idx:
        L = tlines[i2]
        m = re.match(r"ccup (\d+)", L)
        if not m:
            continue
        rid = int(m.group(1))
        removed_regs.add(rid)
        ro = reg_offset(tregs, rid)
        if ro is not None:
            cid = Mx.reg_cid(tregs, ro)
            co = comp_offset(tcomp, cid)
            if co is not None:
                tcomp[co : co + Mx.COMP] = bytes(Mx.COMP)
                taken_cids.discard(cid)
            tregs[ro : ro + Mx.REG] = bytes(Mx.REG)
            taken_regs.discard(rid)
            for eo in range(0, len(tents), Mx.ENT):
                r = pesdb.entry_rows(tents[eo : eo + Mx.ENT])[0]
                if r["comp"] == cid:
                    tents[eo : eo + Mx.ENT] = pesdb.entry_pack(
                        0xFFFFFFFF, r["rowid"], cid, 0
                    )
    print("removed target ccups:", len(removed_regs))

    # 09/12/2026: never reuse the game's own competition band (ids 1..255) and hand regulations out
    # above the highest one in use: a cid the builder had removed, brought back with different data,
    # is what the menu's native switch trips on.
    rid_next = [max(taken_regs) + 1 if taken_regs else 300]

    def free_rid():
        r = rid_next[0]
        while r in taken_regs:
            r += 1
        taken_regs.add(r)
        rid_next[0] = r + 1
        return r

    def free_cid():
        c = 256
        while c in taken_cids:
            c += 1
        taken_cids.add(c)
        return c

    # stable reg -> cid
    s_reg_cid = {}
    for o in range(0, len(sregs), Mx.REG):
        s_reg_cid[int.from_bytes(sregs[o + Mx.R_ID : o + Mx.R_ID + 2], "little")] = (
            Mx.reg_cid(sregs, o)
        )

    def remap_entry_token(tok):
        parts = tok.split(":")
        if not parts or not parts[0].isdigit():
            return tok
        src = int(parts[0])
        if src == 0:
            return tok
        if src in reg_remap:
            parts[0] = str(reg_remap[src])
            return ":".join(parts)
        if src in s_rid_name:
            built_rid = t_name_rid.get(norm(s_rid_name[src]))
            if built_rid is None:
                return None
            parts[0] = str(built_rid)
            return ":".join(parts)
        return tok  # coded source: keep as-is

    # transplant order: feeders first (Leagues, Central, Caribbean, CFU, Shopee, ASEAN, WC qualifiers)
    order = {
        "leagues cup": 0,
        "central american cup": 1,
        "caribbean cup": 2,
        "cfu club shield": 3,
    }
    selected_sorted = sorted(selected, key=lambda x: order.get(norm(x[1]), 5))
    new_lines = []
    skipped = []
    for L, nm, cc in selected_sorted:
        conf_code = conf_for_selected(nm, cc)
        mreg = re.match(r"ccup (\d+)", L)
        if not mreg:
            skipped.append((nm, "unparseable"))
            continue
        s_rid = int(mreg.group(1))
        s_cid = s_reg_cid.get(s_rid)
        # remap entry/clubs/from tokens; bail (skip) if a league source is missing in target
        newline = L
        ok = True

        def sub_tokens(pattern, line):
            nonlocal ok
            mm = re.search(pattern, line)
            if not mm:
                return line
            toks = mm.group(1).split(",")
            out = []
            for tok in toks:
                if tok.startswith("clubs=") or pattern.find("clubs") >= 0:
                    pass
                nt = remap_entry_token(tok)
                if nt is None:
                    ok = False
                    nt = tok
                out.append(nt)
            return line[: mm.start(1)] + ",".join(out) + line[mm.end(1) :]

        newline = sub_tokens(r"\bentry=([^\s]+)", newline)
        newline = sub_tokens(r"\bfrom=([^\s]+)", newline)
        # clubs= tids remap by fid
        mc = re.search(r"\bclubs=([0-9,]+)", newline)
        if mc:
            tids = []
            for x in mc.group(1).split(","):
                if not x.isdigit():
                    tids.append(x)
                    continue
                nt = remap_tid(int(x))
                if nt is None:
                    ok = False
                    tids.append(x)
                else:
                    tids.append(str(nt))
            newline = newline[: mc.start(1)] + ",".join(tids) + newline[mc.end(1) :]
        if not ok:
            skipped.append((nm, "unresolved source"))
            continue
        new_rid = free_rid()
        new_cid = free_cid()
        # copy reg record
        sro = reg_offset(sregs, s_rid)
        if sro is None:
            skipped.append((nm, "no stable reg record"))
            continue
        grow = bytearray(sregs[sro : sro + Mx.REG])
        grow[Mx.R_ID : Mx.R_ID + 2] = new_rid.to_bytes(2, "little")
        Mx.set_reg_cid(grow, new_cid)
        tregs.extend(grow)
        reg_remap[s_rid] = new_rid
        # copy comp record (stable cid) with region override to this confederation's target region
        if s_cid is not None:
            sco = comp_offset(scomp, s_cid)
            if sco is not None:
                crow = bytearray(scomp[sco : sco + Mx.COMP])
                Mx.set_comp_cid(crow, new_cid)
                region = conf_region.get(conf_code)
                if region is not None:
                    crow[Mx.REGION_OFF] = Mx.enc_region(region)
                tcomp.extend(crow)
                # entry rows for this comp, tids remapped by fid where known
                for eo in range(0, len(sents), Mx.ENT):
                    r = pesdb.entry_rows(sents[eo : eo + Mx.ENT])[0]
                    if r["comp"] != s_cid:
                        continue
                    team_id = r["team"]
                    if team_id != 0xFFFFFFFF:
                        nt = remap_tid(team_id)
                        if nt is not None:
                            team_id = nt
                    tents.extend(pesdb.entry_pack(team_id, r["rowid"], new_cid, 0))
        # rewrite line header reg/ko
        newline = re.sub(r"^ccup \d+", "ccup %d" % new_rid, newline)
        mk = re.search(r"\bko=(\d+)", newline)
        if mk and int(mk.group(1)) != 0:
            newline = newline[: mk.start(1)] + str(new_cid) + newline[mk.end(1) :]
        new_lines.append(newline)
    print("transplanted:", len(new_lines), "skipped:", len(skipped))
    for nm, why in skipped:
        print("   SKIP", nm, why)

    out_lines = [L for i2, L in enumerate(tlines) if i2 not in replace_idx] + new_lines
    (tw / "fl26world.txt").write_text(
        chr(10).join(out_lines) + chr(10), encoding="utf-8"
    )
    for name, blob in (
        ("Competition.bin", tcomp),
        ("CompetitionRegulation.bin", tregs),
        ("CompetitionEntry.bin", tents),
    ):
        head = (tdb / name).read_bytes()[:3]
        (tdb / name).write_bytes(pesdb.wesys_pack(bytes(blob), head))
    print("written: world file + Competition/Regulation/Entry; backup:", backup)


if __name__ == "__main__":
    main()
