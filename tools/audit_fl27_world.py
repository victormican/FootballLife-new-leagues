"""Full offline review of the FL27 world after the Hito 5 merge and its cleanup.

    python tools/audit_fl27_world.py --world <livecpk world> [--map out/merge-map.json]

It checks the tables, the references between them, the world file, the duplicates, the crests
and the country rows, and (when the backups of the merge are present) that the installed tables
are exactly the pre-merge ones with the announced rows changed or removed.  Read only.
"""

import argparse
import collections
import hashlib
import json
import os
import re
import struct
import sys
import unicodedata
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb
import verify_world_share as VWS

T_REC, A_REC, P_REC, TACT_REC, FORM_REC = 1532, 16, 312, 12, 12
FAIL = []


def check(label, ok, detail=""):
    print(
        ("PASS  " if ok else "FAIL  ") + label + (("  | " + detail) if detail else "")
    )
    if not ok:
        FAIL.append(label)


def norm(text):
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.casefold().split())


def read_rows(path, rec):
    raw = pesdb.wesys_unpack(Path(path).read_bytes())
    return raw, [raw[o : o + rec] for o in range(0, len(raw), rec)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--map", default="out/merge-map.json")
    ap.add_argument(
        "--merge-before",
        default=r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\merge-before-20261202-213009",
    )
    ap.add_argument(
        "--team-before",
        default=r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\cleanup-before-20261202-213546",
    )
    ap.add_argument(
        "--tactics-before",
        default=r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\tactics-before-20261202-214111",
    )
    ap.add_argument("--deleted", default="out/deleted-team-ids.txt")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"

    print("== tables ==")
    team_raw, team_rows = read_rows(db / "Team.bin", T_REC)
    player_raw, player_rows = read_rows(db / "Player.bin", P_REC)
    ass_raw, ass_rows = read_rows(db / "PlayerAssignment.bin", A_REC)
    tact_raw, tact_rows = read_rows(db / "Tactics.bin", TACT_REC)
    form_raw, form_rows = read_rows(db / "TacticsFormation.bin", FORM_REC)
    comps = pesdb.comp_rows(pesdb.wesys_unpack((db / "Competition.bin").read_bytes()))
    regs = pesdb.reg_rows(
        pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    )
    ents = pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    )
    country_raw = pesdb.wesys_unpack((db / "Country.bin").read_bytes())
    teams = []
    for r in team_rows:
        teams.append(
            dict(
                id=int.from_bytes(r[8:12], "little"),
                name=r[0x170 : 0x170 + 70]
                .split(b"\0")[0]
                .decode("utf-8", "replace")
                .strip(),
                country=(int.from_bytes(r[0x46:0x48], "little") >> 2) & 0x1FF,
                classic=(r[0x4F] >> 4) == 1,
                row=r,
            )
        )
    tids = {t["id"] for t in teams}
    names = {t["id"]: t["name"] for t in teams}
    print(
        "teams=%d players=%d assignments=%d entries=%d competitions=%d regulations=%d country=%d"
        % (
            len(teams),
            len(player_rows),
            len(ass_rows),
            len(ents),
            len(comps),
            len(regs),
            len(country_raw) // 1420,
        )
    )
    print("tactics=%d formation=%d" % (len(tact_rows), len(form_rows)))
    caps = VWS.caps_of(str(world.parent.parent / "modules" / "fl26caps.lua"))
    print("caps=%s" % caps)
    check("team ids are unique", len(tids) == len(teams))
    check(
        "team table below the caps and the 16,380-row format ceiling",
        len(teams) <= caps.get("teams", 0) and len(teams) <= 16380,
        "%d <= %d, 16380" % (len(teams), caps.get("teams", 0)),
    )
    check(
        "player table below the caps",
        len(player_rows) <= caps.get("players", 0),
        "%d <= %d" % (len(player_rows), caps.get("players", 0)),
    )
    check(
        "regulation table below the caps",
        len(regs) <= caps.get("regulations", 0),
        "%d <= %d" % (len(regs), caps.get("regulations", 0)),
    )

    print("\n== references ==")
    missing_entry_teams = {
        e["team"]
        for e in ents
        if e["team"] not in (0, 0xFFFFFFFF) and e["team"] not in tids
    }
    check(
        "every CompetitionEntry names an existing team",
        not missing_entry_teams,
        str(sorted(missing_entry_teams)[:8]),
    )
    comp_ids = {c["id"] for c in comps}
    placeholders = [e for e in ents if e["team"] in (0, 0xFFFFFFFF)]
    missing_entry_comps = {
        e["comp"]
        for e in ents
        if e["team"] not in (0, 0xFFFFFFFF) and e["comp"] not in comp_ids
    }
    check(
        "every CompetitionEntry with a team names an existing competition",
        not missing_entry_comps,
        str(sorted(missing_entry_comps)[:8]),
    )
    print(
        "placeholder entry rows: %d (comps %s)"
        % (
            len(placeholders),
            dict(collections.Counter(e["comp"] for e in placeholders)),
        )
    )
    missing_reg_comps = {r["comp"] for r in regs if r["comp"] not in comp_ids}
    check(
        "every regulation names an existing competition",
        not missing_reg_comps,
        str(sorted(missing_reg_comps)[:8]),
    )
    assigned_pids = {int.from_bytes(r[4:8], "little") for r in ass_rows}
    assigned_tids = {int.from_bytes(r[8:12], "little") for r in ass_rows}
    player_ids = {int.from_bytes(r[8:12], "little") for r in player_rows}
    check(
        "every assignment names an existing player",
        not (assigned_pids - player_ids),
        str(sorted(assigned_pids - player_ids)[:8]),
    )
    check(
        "every assignment names an existing team",
        not (assigned_tids - tids),
        str(sorted(assigned_tids - tids)[:8]),
    )
    check("no assignment uses the 0xFFFFFFFF sentinel", 0xFFFFFFFF not in assigned_tids)
    tact_keys = {int.from_bytes(r[0:4], "little") for r in tact_rows}
    tact_clubs = {int.from_bytes(r[4:8], "little") for r in tact_rows}
    form_keys = {int.from_bytes(r[0:4], "little") for r in form_rows}
    check(
        "every tactics row names an existing team",
        not (tact_clubs - tids),
        str(sorted(tact_clubs - tids)[:8]),
    )
    check(
        "tactics keys and formation keys match",
        tact_keys == form_keys,
        "%d keys, %d without formation, %d orphans"
        % (len(tact_keys), len(tact_keys - form_keys), len(form_keys - tact_keys)),
    )
    free = player_ids - assigned_pids
    print(
        "free agents: %d (players %d, assigned %d distinct)"
        % (len(free), len(player_ids), len(assigned_pids))
    )
    multi = collections.Counter(int.from_bytes(r[4:8], "little") for r in ass_rows)
    print(
        "players with more than one assignment row: %d"
        % sum(1 for v in multi.values() if v > 1)
    )

    print("\n== world file ==")
    lines = (
        (world / "fl26world.txt")
        .read_text(encoding="utf-8-sig", errors="replace")
        .splitlines()
    )
    leagues = []
    for l in lines:
        if not l.startswith("league "):
            continue
        cid = int(re.search(r"\bcid=(\d+)", l).group(1))
        clubs = int(re.search(r"\bclubs=(\d+)", l).group(1)) if "clubs=" in l else None
        leagues.append(
            dict(cid=cid, clubs=clubs, name=l.split("name=", 1)[-1].strip(), line=l)
        )
    per_comp = collections.Counter(e["comp"] for e in ents)
    check("league count is 1,799", len(leagues) == 1799, str(len(leagues)))
    check(
        "every league cid exists in Competition.bin",
        not ({l["cid"] for l in leagues} - comp_ids),
        str(sorted({l["cid"] for l in leagues} - comp_ids)[:8]),
    )
    bad_clubs = [
        l
        for l in leagues
        if l["clubs"] is not None and l["clubs"] != per_comp.get(l["cid"], 0)
    ]
    check(
        "every league's clubs= equals its entries",
        not bad_clubs,
        str(
            [
                (l["cid"], l["name"], l["clubs"], per_comp.get(l["cid"], 0))
                for l in bad_clubs
            ][:6]
        ),
    )
    dup_cids = [
        c for c, n in collections.Counter(l["cid"] for l in leagues).items() if n > 1
    ]
    check("no league cid appears twice", not dup_cids, str(dup_cids[:8]))
    conf = next((l for l in lines if l.startswith("confgroups ")), "")
    m = re.search(r"\bslots=([^ ]*)", conf)
    groups = (
        collections.Counter(int(g) for _s, g in re.findall(r"(\d+):(\d+)", m.group(1)))
        if m
        else {}
    )
    want = {
        0: 305,
        1: 268,
        2: 92,
        3: 67,
        4: 71,
        5: 37,
        6: 11,
        7: 26,
        8: 57,
        9: 15,
        10: 853,
        11: 17,
        12: 7,
    }
    check(
        "group slots are the audited ones",
        dict(groups) == want,
        str(dict(sorted(groups.items()))),
    )
    refs = set()
    for l in lines:
        if l.startswith("nopool "):
            refs |= {int(t) for t in l.split()[1:] if t.isdigit()}
        elif l.startswith("fans "):
            refs |= {int(t) for t in l.split()[3:] if t.isdigit()}
        elif l.startswith("fansx "):
            refs |= {int(t) for t in l.split()[2:] if t.isdigit()}
        elif l.startswith("ghome "):
            rest = l.split(None, 2)[2] if len(l.split(None, 2)) > 2 else ""
            refs |= {int(t) for t in rest.split(",") if t.isdigit()}
    check(
        "every team named by the world file exists",
        not (refs - tids),
        str(sorted(refs - tids)[:8]),
    )
    reg_ids = {r["id"] for r in regs}
    bad_serves = []
    for l in lines:
        if l.startswith("serveslot "):
            slot, rid = map(int, l.split()[1:3])
            if rid not in reg_ids:
                bad_serves.append((slot, rid))
    check(
        "every serveslot names an existing regulation",
        not bad_serves,
        str(bad_serves[:6]),
    )
    bad_nat = []
    for l in lines:
        if l.startswith("nationals "):
            m = re.search(r"\bslot=(\d+)", l)
            teams_tok = re.search(r"\bteams=([^ ]*)", l)
            if m and int(m.group(1)) >= 2048:
                bad_nat.append(("slot", m.group(1)))
            if teams_tok:
                for t in teams_tok.group(1).split(","):
                    if t.isdigit() and int(t) not in tids:
                        bad_nat.append(("team", t))
    check(
        "every nationals line names existing teams and a valid slot",
        not bad_nat,
        str(bad_nat[:6]),
    )
    module_copy = Path(world).parent.parent / "modules" / "fl26world.txt"
    same = (
        module_copy.exists()
        and hashlib.sha256(module_copy.read_bytes()).hexdigest()
        == hashlib.sha256((world / "fl26world.txt").read_bytes()).hexdigest()
    )
    check("the module copy of fl26world.txt is identical", same)

    print("\n== exact scope of the changes ==")
    deleted = {int(x) for x in Path(args.deleted).read_text().split()}
    before_team_raw, before_team_rows = read_rows(
        Path(args.team_before) / "Team.bin", T_REC
    )
    want_team = [
        r for r in before_team_rows if int.from_bytes(r[8:12], "little") not in deleted
    ]
    check(
        "Team.bin is the previous table minus the 1,212 deleted rows",
        want_team == team_rows,
        "%d -> %d" % (len(before_team_rows), len(team_rows)),
    )
    mapping = {}
    for p in json.loads(Path(args.map).read_text(encoding="utf8"))["pairs"]:
        for n, w in p["map"].items():
            if int(n) != int(w):
                mapping[int(n)] = int(w)
    before_ent_raw, before_ent_rows = read_rows(
        Path(args.merge_before) / "CompetitionEntry.bin", 12
    )
    want_ent = []
    for r in before_ent_rows:
        team = int.from_bytes(r[0:4], "little")
        want_ent.append(mapping.get(team, team).to_bytes(4, "little") + r[4:])
    check(
        "CompetitionEntry is the previous table with only the 1,210 clubs repointed",
        want_ent == [e["raw"] for e in ents],
        "mapping %d" % len(mapping),
    )
    before_ass_raw, before_ass_rows = read_rows(
        Path(args.merge_before) / "PlayerAssignment.bin", A_REC
    )
    want_ass = [
        r for r in before_ass_rows if int.from_bytes(r[8:12], "little") not in mapping
    ]
    check(
        "PlayerAssignment is the previous table minus the rows of those clubs",
        want_ass == ass_rows,
        "%d -> %d" % (len(before_ass_rows), len(ass_rows)),
    )
    before_tact_raw, before_tact_rows = read_rows(
        Path(args.tactics_before) / "Tactics.bin", TACT_REC
    )
    want_tact = [
        r for r in before_tact_rows if int.from_bytes(r[4:8], "little") not in deleted
    ]
    dropped_keys = {
        int.from_bytes(r[0:4], "little")
        for r in before_tact_rows
        if int.from_bytes(r[4:8], "little") in deleted
    }
    check(
        "Tactics is the previous table minus the rows of the deleted clubs",
        want_tact == tact_rows,
        "%d -> %d" % (len(before_tact_rows), len(tact_rows)),
    )
    before_form_raw, before_form_rows = read_rows(
        Path(args.tactics_before) / "TacticsFormation.bin", FORM_REC
    )
    want_form = [
        r
        for r in before_form_rows
        if int.from_bytes(r[0:4], "little") not in dropped_keys
    ]
    check(
        "TacticsFormation is the previous table minus the dropped keys",
        want_form == form_rows,
        "%d -> %d" % (len(before_form_rows), len(form_rows)),
    )

    print("\n== duplicates ==")
    comp_team = {e["team"] for e in ents if e["team"] not in (0, 0xFFFFFFFF)}
    comp_of = collections.defaultdict(set)
    per_comp_names = collections.defaultdict(list)
    for e in ents:
        if e["team"] not in (0, 0xFFFFFFFF):
            comp_of[e["team"]].add(e["comp"])
            per_comp_names[e["comp"]].append(norm(names.get(e["team"], "")))
    dup_comps = {}
    for comp, ns in per_comp_names.items():
        c = collections.Counter(ns)
        dup = [(n, v) for n, v in c.items() if v > 1]
        if dup:
            dup_comps[comp] = dup
    before_names = {
        int.from_bytes(r[8:12], "little"): r[0x170 : 0x170 + 70]
        .split(b"\0")[0]
        .decode("utf-8", "replace")
        .strip()
        for r in before_team_rows
    }
    before_per = collections.defaultdict(list)
    for r in before_ent_rows:
        team = int.from_bytes(r[0:4], "little")
        if team in (0, 0xFFFFFFFF):
            continue
        cs = int.from_bytes(r[8:12], "little")
        before_per[(cs & 0xFF) | (cs >> 24) << 8].append(
            norm(before_names.get(team, ""))
        )
    before_dups = {}
    for comp, ns in before_per.items():
        c = collections.Counter(ns)
        dup = [(n, v) for n, v in c.items() if v > 1]
        if dup:
            before_dups[comp] = dup
    check(
        "no competition repeats a club name that it did not repeat before the merge",
        set(dup_comps) == set(before_dups),
        "%d now, %d before: %s"
        % (
            len(dup_comps),
            len(before_dups),
            [(c, dup_comps[c]) for c in sorted(dup_comps)][:6],
        ),
    )
    print(
        "competitions with a repeated club name: %d (all pre-existing)" % len(dup_comps)
    )
    by_name = collections.defaultdict(list)
    for t in teams:
        by_name[norm(t["name"])].append(t)
    groups = {n: v for n, v in by_name.items() if len(v) > 1}
    used_groups = {
        n: v
        for n, v in groups.items()
        if sum(1 for t in v if t["id"] in comp_team) >= 2
    }
    one_used = {
        n: v
        for n, v in groups.items()
        if sum(1 for t in v if t["id"] in comp_team) == 1
    }
    print(
        "teams: %d; repeated names: %d groups, %d teams"
        % (len(teams), len(groups), sum(len(v) for v in groups.values()))
    )
    print(
        "  2+ copies used in competitions: %d groups, %d teams"
        % (len(used_groups), sum(len(v) for v in used_groups.values()))
    )
    print(
        "  1 copy used + unused copies: %d groups, %d teams"
        % (len(one_used), sum(len(v) for v in one_used.values()))
    )
    for n, v in sorted(used_groups.items(), key=lambda kv: -len(kv[1]))[:8]:
        tag = ", ".join(
            "%d[%s]" % (t["id"], "/".join(map(str, sorted(comp_of[t["id"]])[:3])))
            for t in v[:5]
        )
        print("   %-30s %s" % (n[:30], tag))
    league_names = collections.defaultdict(list)
    for l in leagues:
        league_names[norm(l["name"])].append(l["cid"])
    dup_leagues = {n: c for n, c in league_names.items() if len(c) > 1}
    print(
        "league lines: %d; repeated league names: %d" % (len(leagues), len(dup_leagues))
    )
    for n, c in list(dup_leagues.items())[:5]:
        print("   %-38s %s" % (n[:38], c[:6]))

    print("\n== crests ==")
    flagdir = world / "common/render/symbol/flag"
    classic_ids = {
        e["team"]
        for e in ents
        if e["comp"] in (2900, 2901, 2902) and e["team"] not in (0, 0xFFFFFFFF)
    }
    brand_ids = {
        e["team"]
        for e in ents
        if e["comp"] == 2906 and e["team"] not in (0, 0xFFFFFFFF)
    }

    def has_crest(tid):
        for suffix in ("_r.png", "_r_l.png"):
            p = flagdir / ("e_%06d%s" % (tid, suffix))
            if not p.exists() or p.stat().st_size == 0:
                return False
        return True

    missing = sorted(t for t in comp_team if not has_crest(t))
    base_missing = [t for t in missing if t < 71578]
    classic_missing = [t for t in missing if t in classic_ids]
    brand_missing = [t for t in missing if t in brand_ids]
    ours_missing = [
        t for t in missing if t >= 71578 and t not in classic_ids and t not in brand_ids
    ]
    check(
        "every added club that is not a Classic or a brand has both crest sizes",
        not ours_missing,
        str([(t, names.get(t, "")) for t in ours_missing]),
    )
    print(
        "teams in competitions: %d; missing crests: %d = base %d (CPK) + Classics %d"
        " + brands %d + other added %d"
        % (
            len(comp_team),
            len(missing),
            len(base_missing),
            len(classic_missing),
            len(brand_missing),
            len(ours_missing),
        )
    )
    print(
        "Classics 2900-2902: %d; brands 2906: %d; crest files in the world: %d"
        % (len(classic_ids), len(brand_ids), len(list(flagdir.glob("e_*_r.png"))))
    )

    print("\n== countries ==")
    country_ids = set()
    for o in range(0, len(country_raw), 1420):
        country_ids.add(
            (int.from_bytes(country_raw[o : o + 4], "little") >> 10) & 0x1FF
        )
    team_countries = {t["country"] for t in teams}
    no_row = sorted(team_countries - country_ids)
    print(
        "country rows: %d; ids used by teams without a row: %d %s"
        % (len(country_ids), len(no_row), no_row[:20])
    )
    print("country ids with a row and no team: %d" % len(country_ids - team_countries))

    print("\n== result ==")
    if FAIL:
        print("FAIL: %d check(s): %s" % (len(FAIL), FAIL))
        return 1
    print("PASS: all checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
