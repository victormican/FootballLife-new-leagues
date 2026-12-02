"""Reserve room for more leagues in a built world.

50 leagues x 20 clubs x 30 players = 1,000 clubs and 30,000 players.
The team rows are reused from game clubs no competition entry uses, so Team.bin
stays; the player cap grows to the largest value the mode copy accepts.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M
import playeredit as E

TEAM_CAP = 32764
PLAYER_CAP = 3639985
REG_CAP = 4096
CID_CAP = 4095
SLOT_CAP = 2048


def report(world, leagues=50, clubs=20, squad=30, log=print):
    db = os.path.join(world, "common", "etc", "pesdb")
    team = M.load(db, "Team.bin")
    ents = M.load(db, "CompetitionEntry.bin")
    player = M.load(db, "Player.bin")
    comp = M.load(db, "Competition.bin")
    regs = M.load(db, "CompetitionRegulation.bin")
    team_ids = {
        int.from_bytes(team[o + E.T_ID : o + E.T_ID + 4], "little")
        for o in range(0, len(team), E.T_REC)
    }
    ent_teams = {
        int.from_bytes(ents[o + M.E_TEAM : o + M.E_TEAM + 4], "little")
        for o in range(0, len(ents), M.ENT)
    }
    pids = {
        int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little")
        for o in range(0, len(player), E.P_REC)
    }
    cids = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    rids = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), M.REG)
    }
    slots = set()
    for line in open(os.path.join(world, "fl26world.txt"), encoding="utf-8-sig"):
        if line.startswith("league "):
            m = re.search(r"\bslot=(\d+)", line)
            if m:
                slots.add(int(m.group(1)))
    unused = []
    for o in range(0, len(team), E.T_REC):
        tid = int.from_bytes(team[o + E.T_ID : o + E.T_ID + 4], "little")
        if tid not in ent_teams and not (team[o + 0x53] & 0x80):
            unused.append(tid)
    need_teams = leagues * clubs
    need_players = need_teams * squad
    reserve = []
    free_slots = set(range(22, SLOT_CAP)) - slots
    out = {
        "leagues": leagues,
        "clubs_per_league": clubs,
        "squad": squad,
        "need_teams": need_teams,
        "need_players": need_players,
        "team_rows": len(team_ids),
        "team_cap": TEAM_CAP,
        "team_rows_free": TEAM_CAP - len(team_ids),
        "unused_club_rows": len(unused),
        "new_rows_needed": need_teams,
        "reserved_team_ids": reserve,
        "team_fits": len(team_ids) + need_teams <= TEAM_CAP,
        "player_rows": len(pids),
        "player_cap": PLAYER_CAP,
        "player_free_after": PLAYER_CAP - len(pids) - need_players,
        "player_fits": len(pids) + need_players <= PLAYER_CAP,
        "cid_free": CID_CAP - len(cids),
        "reg_free": REG_CAP - len(rids),
        "slot_free": len(free_slots),
        "cid_fits": CID_CAP - len(cids) >= leagues,
        "reg_fits": REG_CAP - len(rids) >= leagues,
        "slot_fits": len(free_slots) >= leagues,
    }
    path = os.path.join(world, "space-reserve.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    ok = all(
        out[k]
        for k in ("team_fits", "player_fits", "cid_fits", "reg_fits", "slot_fits")
    )
    log(
        "space: %d leagues / %d teams / %d players -- %d unused club rows, %d player free, cids %d, regs %d, slots %d -> %s"
        % (
            leagues,
            need_teams,
            need_players,
            len(unused),
            out["player_free_after"],
            out["cid_free"],
            out["reg_free"],
            out["slot_free"],
            "OK" if ok else "SHORT",
        )
    )
    return out


if __name__ == "__main__":
    world = (
        sys.argv[1]
        if len(sys.argv) > 1
        else r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
    )
    report(world)
