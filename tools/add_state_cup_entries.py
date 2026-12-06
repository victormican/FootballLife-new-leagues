"""Add the missing CompetitionEntry rows of the Brazilian state cups.

The state cups 3035-3058 were created with their competition and regulation rows and a
ccup line (entry=<state league>:1..8), but with no CompetitionEntry rows.  Kick Off >
Cup reads CompetitionEntry, so those cups opened with no teams.  This copies the top
eight clubs of each state league into the cup, and the sixteen Copa Verde entries.

    python tools/add_state_cup_entries.py --db <world>/common/etc/pesdb --apply
"""

import argparse
import collections
import datetime
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mkleague as M
import pesdb
from add_brazil_state_cups import STATES, VERDE_ENTRY

STATE_CUP_FIRST = 3035
VERDE_CUP = 3059


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True, type=Path)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    regs = M.load(str(args.db), "CompetitionRegulation.bin")
    ents = M.load(str(args.db), "CompetitionEntry.bin")
    regcid = {}
    for o in range(0, len(regs), M.REG):
        rid = int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        if rid:
            regcid[rid] = M.reg_cid(regs, o)

    by_cid = collections.defaultdict(dict)
    counts = collections.Counter()
    max_eid = 0
    for o in range(0, len(ents), M.ENT):
        cid = M.ent_cid(ents, o)
        team = int.from_bytes(ents[o + M.E_TEAM : o + M.E_TEAM + 4], "little")
        eid = int.from_bytes(ents[o + M.E_EID : o + M.E_EID + 4], "little")
        order = ents[o + M.E_ORDER]
        max_eid = max(max_eid, eid)
        counts[cid] += 1
        by_cid[cid][order] = team

    def league_team(reg_id, position):
        cid = regcid.get(reg_id)
        return by_cid.get(cid, {}).get(position)

    additions = []
    for i, (name, league_reg, _code) in enumerate(STATES):
        cid = STATE_CUP_FIRST + i
        if counts[cid]:
            print("skip %d %s: %d entries already" % (cid, name, counts[cid]))
            continue
        teams = [league_team(league_reg, p) for p in range(1, 9)]
        if any(t is None for t in teams) or len(set(teams)) != 8:
            print(
                "skip %d %s: state league %d gives only %d clubs"
                % (cid, name, league_reg, len([t for t in teams if t is not None]))
            )
            continue
        additions.append((cid, name, teams))

    if not counts[VERDE_CUP]:
        verde = []
        for item in VERDE_ENTRY.split(","):
            reg_id, position = (int(x) for x in item.split(":"))
            team = league_team(reg_id, position)
            if team is None:
                print("REFUSE Copa Verde: %s gives no club" % item)
                return 2
            verde.append(team)
        if len(set(verde)) != 16:
            print("REFUSE Copa Verde: repeated clubs %s" % verde)
            return 2
        additions.append((VERDE_CUP, "Copa Verde", verde))

    for cid, name, teams in additions:
        print("%d %-28s %2d clubs" % (cid, name, len(teams)))
    if not args.apply:
        print("dry run: pass --apply to write")
        return 0
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("state-cup-entries-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.db / "CompetitionEntry.bin", backup / "CompetitionEntry.bin")

    eid = max_eid + 1
    for cid, _name, teams in additions:
        for order, team in enumerate(teams, 1):
            row = bytearray(M.ENT)
            row[M.E_TEAM : M.E_TEAM + 4] = team.to_bytes(4, "little")
            row[M.E_EID : M.E_EID + 4] = eid.to_bytes(4, "little")
            M.set_ent_cid(row, cid)
            row[M.E_ORDER] = order
            ents += row
            eid += 1
    (args.db / "CompetitionEntry.bin").write_bytes(pesdb.wesys_pack(bytes(ents)))
    print(
        "wrote %d entries; backup %s" % (sum(len(t) for _, _, t in additions), backup)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
