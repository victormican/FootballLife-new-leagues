"""Turn a native cup slot into one of our cups, with its own entries and name.

The game builds a phase object for every shipped competition at boot.  A competition
with a new cid (3035+, 3060+) has no such object, so Kick Off > Cup opens its hub with
no draw.  This keeps a shipped cid/slot and replaces its entries and regulation name,
which is the only path that has produced a drawn bracket.

    python tools/clone_native_cup.py --db <pesdb> --cid 70 --name "Copa Acre" \
        --teams 66362,66353,66355,66356 --apply
"""

import argparse
import datetime
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mkleague as M
import pesdb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True, type=Path)
    ap.add_argument("--cid", required=True, type=int)
    ap.add_argument("--name", required=True)
    ap.add_argument("--teams", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument(
        "--replace", action="store_true", help="replace the cid's existing entries"
    )
    args = ap.parse_args()

    teams = [int(x) for x in args.teams.split(",") if x.strip()]
    regs = M.load(str(args.db), "CompetitionRegulation.bin")
    ents = M.load(str(args.db), "CompetitionEntry.bin")
    cup_regs = []
    for o in range(0, len(regs), M.REG):
        if M.reg_cid(regs, o) != args.cid:
            continue
        kind, count = regs[o + M.R_TYPE], regs[o + M.R_TEAMS]
        if kind == 3:
            cup_regs.append((o, count))
    if len(cup_regs) != 1:
        raise SystemExit(
            "cid %d has %d knockout regulations, expected one"
            % (args.cid, len(cup_regs))
        )
    ro, count = cup_regs[0]
    if count != len(teams):
        raise SystemExit(
            "cid %d regulation expects %d teams, %d given"
            % (args.cid, count, len(teams))
        )
    if len(set(teams)) != len(teams):
        raise SystemExit("repeated team")
    old = [o for o in range(0, len(ents), M.ENT) if M.ent_cid(ents, o) == args.cid]
    if old and not args.replace:
        raise SystemExit(
            "cid %d already has %d entries (pass --replace)" % (args.cid, len(old))
        )
    max_eid = max(
        int.from_bytes(ents[o + M.E_EID : o + M.E_EID + 4], "little")
        for o in range(0, len(ents), M.ENT)
    )
    if old:
        keep = bytearray()
        for o in range(0, len(ents), M.ENT):
            if M.ent_cid(ents, o) != args.cid:
                keep += ents[o : o + M.ENT]
        ents = keep
    if not args.apply:
        print(
            "cid %d reg %d: %d teams -> %s"
            % (
                args.cid,
                int.from_bytes(regs[ro + M.R_ID : ro + M.R_ID + 2], "little"),
                count,
                teams,
            )
        )
        print("dry run: pass --apply to write")
        return 0
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("clone-native-cup-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(args.db / n, backup / n)
    for slot in range(M.NAME_SLOTS):
        off = (
            M.R_NAME + slot * M.NAME_SLOT
            if slot < 10
            else M.NAME_RUN2 + (slot - 10) * M.NAME_SLOT
        )
        M.put(regs, ro + off, args.name, M.NAME_SLOT)
    eid = max_eid + 1
    for order, team in enumerate(teams, 1):
        row = bytearray(M.ENT)
        row[M.E_TEAM : M.E_TEAM + 4] = team.to_bytes(4, "little")
        row[M.E_EID : M.E_EID + 4] = eid.to_bytes(4, "little")
        M.set_ent_cid(row, args.cid)
        row[M.E_ORDER] = order
        ents += row
        eid += 1
    for n, b in (("CompetitionRegulation.bin", regs), ("CompetitionEntry.bin", ents)):
        (args.db / n).write_bytes(pesdb.wesys_pack(bytes(b)))
    print(
        "cloned cid %d as %s, %d entries; backup %s"
        % (args.cid, args.name, len(teams), backup)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
