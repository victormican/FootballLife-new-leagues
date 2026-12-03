"""Drop the tactics (and their formations) of teams that no longer exist.

    python tools/merge_cleanup_tactics.py --world <world> [--deleted out/deleted-team-ids.txt]
                                          [--apply] [--staging <dir>]

`Tactics.bin` (key, club, strategy) and `TacticsFormation.bin` (key, role, depth/width/place,
33 rows per key) are keyed by the club at +0x04.  When a team row is deleted from `Team.bin`,
its tactics rows and their formation rows have no owner left; this removes them and checks that
every surviving tactics row names a team that still exists and every formation key still has
its tactics row.
"""

import argparse
import os
import sys
import shutil
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb

T_REC = F_REC = 12


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--deleted", default="out/deleted-team-ids.txt")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--staging", default="")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    deleted = {int(x) for x in Path(args.deleted).read_text().split()}
    teams = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    tids = {
        int.from_bytes(teams[o + 8 : o + 12], "little")
        for o in range(0, len(teams), 1532)
    }
    tactics = pesdb.wesys_unpack((db / "Tactics.bin").read_bytes())
    forms = pesdb.wesys_unpack((db / "TacticsFormation.bin").read_bytes())
    keys, kept, dropped = set(), [], 0
    for o in range(0, len(tactics), T_REC):
        club = int.from_bytes(tactics[o + 4 : o + 8], "little")
        if club in deleted:
            keys.add(int.from_bytes(tactics[o : o + 4], "little"))
            dropped += 1
        else:
            kept.append(bytes(tactics[o : o + T_REC]))
    kept_forms = [
        bytes(forms[o : o + F_REC])
        for o in range(0, len(forms), F_REC)
        if int.from_bytes(forms[o : o + 4], "little") not in keys
    ]
    print(
        "deleted teams:",
        len(deleted),
        "| tactics keys dropped:",
        len(keys),
        "| tactics rows dropped:",
        dropped,
        "| formation rows dropped:",
        (len(forms) // F_REC) - len(kept_forms),
    )
    print(
        "tactics",
        len(tactics) // T_REC,
        "->",
        len(kept),
        "| formation",
        len(forms) // F_REC,
        "->",
        len(kept_forms),
    )
    kept_teams = {int.from_bytes(r[4:8], "little") for r in kept}
    kept_keys = {int.from_bytes(r[0:4], "little") for r in kept}
    form_keys = {int.from_bytes(r[0:4], "little") for r in kept_forms}
    print("surviving tactics naming a missing team:", len(kept_teams - tids))
    print("formation keys without a tactics row:", len(form_keys - kept_keys))
    print("tactics keys without formation rows:", len(kept_keys - form_keys))
    if not args.apply:
        print("dry run: no file written")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    staging = (
        Path(args.staging)
        if args.staging
        else world.parent / ("tactics-cleanup-" + stamp)
    )
    (staging / "common/etc/pesdb").mkdir(parents=True, exist_ok=True)
    for name, rows in (("Tactics.bin", kept), ("TacticsFormation.bin", kept_forms)):
        header = (db / name).read_bytes()[:3]
        shutil.copy2(db / name, staging / "common/etc/pesdb" / name)
        (staging / "common/etc/pesdb" / name).write_bytes(
            pesdb.wesys_pack(b"".join(rows), header)
        )
    print("staging:", staging)


if __name__ == "__main__":
    main()
