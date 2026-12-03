"""Experiment: add 254 generic teams to the game's native Classic Teams menu.

    python tools/add_native_classic_extras.py --world <world> [--apply] [--count 254]

A team with the high nibble 1 at Team.bin +0x4f is picked up by the game's own "Classic Teams"
menu without a competition entry.  Here 254 extra teams are cloned from a shipped classic
team, with their own 40-player squads and generic names, so we can see in the game whether the
native menu lists them as additional rows and where it stops.  Nothing else in the world
changes; everything is backed up before writing.

To undo, copy the backup files back (or use the world backup made before the experiment).
"""

import argparse
import shutil
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb
import playeredit as E

T_REC, A_REC, P_REC = 1532, 16, 312
T_ID, T_POOL, T_NAME_ES, T_NAME = 0x08, 0x4F, 0x09E, 0x170
TEMPLATE = 900  # Rainmakers Classics, a shipped native classic team


def put_text(rec, off, text, length=70):
    b = text.encode("utf-8")[: length - 1]
    rec[off : off + length] = b + bytes(length - len(b))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--count", type=int, default=254)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    heads = {
        n: (db / (n + ".bin")).read_bytes()[:3]
        for n in ("Team", "Player", "PlayerAssignment")
    }
    team = bytearray(pesdb.wesys_unpack((db / "Team.bin").read_bytes()))
    player = bytearray(pesdb.wesys_unpack((db / "Player.bin").read_bytes()))
    assign = bytearray(pesdb.wesys_unpack((db / "PlayerAssignment.bin").read_bytes()))

    tpl_o = next(
        o
        for o in range(0, len(team), T_REC)
        if struct.unpack_from("<I", team, o + T_ID)[0] == TEMPLATE
    )
    assert (team[tpl_o + T_POOL] >> 4) == 1, "template is not a classic team"
    tpl_team = bytes(team[tpl_o : tpl_o + T_REC])
    tpl_rows = [
        o
        for o in range(0, len(assign), A_REC)
        if struct.unpack_from("<I", assign, o + 8)[0] == TEMPLATE
    ]
    pid_off = {
        struct.unpack_from("<I", player, o + E.P_ID)[0]: o
        for o in range(0, len(player), P_REC)
    }
    tids = {
        struct.unpack_from("<I", team, o + T_ID)[0] for o in range(0, len(team), T_REC)
    }
    tid_next = max(tids) + 1
    pid_next = max(pid_off) + 1
    eid_next = (
        max(
            struct.unpack_from("<I", assign, o)[0] for o in range(0, len(assign), A_REC)
        )
        + 1
    )
    print(
        "template",
        TEMPLATE,
        "squad",
        len(tpl_rows),
        "| new ids",
        tid_next,
        "..",
        tid_next + args.count - 1,
        "| players",
        pid_next,
        "..",
        pid_next + args.count * len(tpl_rows) - 1,
    )

    if not args.apply:
        print("dry run: no files written")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("native-classic-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Team", "Player", "PlayerAssignment"):
        shutil.copy2(db / (n + ".bin"), backup / (n + ".bin"))

    for i in range(args.count):
        tid = tid_next + i
        name = "CLASSIC EXTRA %03d" % (i + 1)
        row = bytearray(tpl_team)
        row[T_ID : T_ID + 4] = tid.to_bytes(4, "little")
        # a fresh secondary id, like every other cloned team
        row[0x0C:0x10] = (tid + 700000).to_bytes(4, "little")
        row[T_POOL] = (row[T_POOL] & 0x0F) | 0x10
        put_text(row, T_NAME_ES, name)
        put_text(row, T_NAME, name)
        for s in range(1, (T_REC - T_NAME) // 70):
            put_text(row, T_NAME + s * 70, name)
        team.extend(row)
        for j, o in enumerate(tpl_rows):
            src_pid = struct.unpack_from("<I", assign, o + 4)[0]
            src_o = pid_off[src_pid]
            rec = bytearray(player[src_o : src_o + P_REC])
            pid = pid_next
            pid_next += 1
            rec[E.P_ID : E.P_ID + 4] = pid.to_bytes(4, "little")
            rec[E.P_NAME : E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(
                "%s %02d" % (name, j + 1)
            )
            player.extend(rec)
            a = bytearray(A_REC)
            eid_next += 1
            a[0:4] = eid_next.to_bytes(4, "little")
            a[4:8] = pid.to_bytes(4, "little")
            a[8:12] = tid.to_bytes(4, "little")
            a[12:16] = assign[o + 12 : o + 16]
            assign.extend(a)

    for n, raw in (("Team", team), ("Player", player), ("PlayerAssignment", assign)):
        (db / (n + ".bin")).write_bytes(pesdb.wesys_pack(bytes(raw), heads[n]))
    print(
        "written:",
        args.count,
        "classic teams,",
        args.count * len(tpl_rows),
        "players; backup",
        backup,
    )


if __name__ == "__main__":
    main()
