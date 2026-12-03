"""Replace the six No-FIFA selections' squads with their real `.ted` players.

The first pass copied `.ted` player records straight into `Player.bin`.  Those two record
layouts are different (the `.ted` name starts at +54, Player.bin's at +68), so the six
squads ended up with broken player records.  Here those 138 assignments are freed -- a free
agent is a player with no PlayerAssignment row -- the bad appended records are dropped, and
138 NEW players are built from proper Player.bin templates with the names, numbers and
ratings of the `.ted` files.

    python tools/rebuild_zip_nation_players.py --zip <zip> --world <world> [--apply]
"""

import argparse
import io
import json
import os
import shutil
import struct
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb
import playeredit as E
from add_zip_nations import NATIONS, decrypt, read_ted

P_REC, A_REC = 312, 16
TID_FIRST = 81776

# .ted field -> playeredit field.  `.ted` ratings are 0..127, Player.bin stores value-40.
STATS = [
    ((12, 16, 7), "Offensive Awareness"),
    ((12, 23, 7), "Ball Control"),
    ((16, 0, 7), "Tight Possession"),
    ((16, 7, 7), "Low Pass"),
    ((16, 14, 7), "Lofted Pass"),
    ((16, 21, 7), "Finishing"),
    ((20, 0, 7), "Place Kicking"),
    ((20, 7, 7), "Curl"),
    ((20, 14, 7), "Speed"),
    ((20, 21, 7), "Acceleration"),
    ((24, 0, 7), "Jump"),
    ((24, 7, 7), "Physical Contact"),
    ((24, 14, 7), "Balance"),
    ((24, 21, 7), "Stamina"),
    ((28, 0, 7), "Ball Winning"),
    ((28, 7, 7), "Aggression"),
    ((28, 14, 7), "GK Awareness"),
    ((28, 21, 7), "GK Catching"),
    ((32, 0, 7), "GK Reach"),
    ((36, 0, 7), "Defensive Awareness"),
    ((36, 7, 7), "GK Clearing"),
    ((36, 14, 7), "Heading"),
    ((40, 0, 7), "Dribbling"),
    ((44, 6, 7), "GK Reflexes"),
    ((44, 13, 7), "Kicking Power"),
]
POSITIONS = [
    ((40, 13, 2), "GK"),
    ((40, 15, 2), "CB"),
    ((40, 17, 2), "LB"),
    ((40, 19, 2), "RB"),
    ((40, 21, 2), "DMF"),
    ((40, 23, 2), "CMF"),
    ((40, 25, 2), "LMF"),
    ((40, 27, 2), "RMF"),
    ((40, 29, 2), "AMF"),
    ((44, 0, 2), "RWF"),
    ((44, 2, 2), "SS"),
    ((44, 4, 2), "CF"),
    ((44, 20, 2), "LWF"),
]


def bits(rec, byte, bit, width):
    v = 0
    for i in range(width):
        idx = byte + (bit + i) // 8
        shift = (bit + i) % 8
        v |= ((rec[idx] >> shift) & 1) << i
    return v


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--zip", required=True)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    heads = {
        n: (db / (n + ".bin")).read_bytes()[:3] for n in ("Player", "PlayerAssignment")
    }
    player = bytearray(pesdb.wesys_unpack((db / "Player.bin").read_bytes()))
    assign = bytearray(pesdb.wesys_unpack((db / "PlayerAssignment.bin").read_bytes()))

    tids = {TID_FIRST + i: NATIONS[i] for i in range(6)}
    rows_of = {}
    for o in range(0, len(assign), A_REC):
        tid = int.from_bytes(assign[o + 8 : o + 12], "little")
        if tid in tids:
            rows_of.setdefault(tid, []).append(o)
    count = sum(len(v) for v in rows_of.values())
    print("current squad rows:", count, "in", len(rows_of), "teams")
    assert sorted(len(v) for v in rows_of.values()) == [23] * 6

    # The old bad records were appended at the end of Player.bin, 6 * 23 of them.
    bad = len(player) - 23 * 6 * P_REC
    assert bad >= 0
    print("dropping", (len(player) - bad) // P_REC, "broken player records")
    player = player[:bad]

    pids = {
        int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little")
        for o in range(0, len(player), P_REC)
    }
    next_pid = max(pids) + 1
    eid = (
        max(
            int.from_bytes(assign[o : o + 4], "little")
            for o in range(0, len(assign), A_REC)
        )
        + 1
    )
    # A clean national-team player record to clone for each new player.
    niue_rows = [
        o
        for o in range(0, len(assign), A_REC)
        if int.from_bytes(assign[o + 8 : o + 12], "little") == 80587
    ]
    assert niue_rows, "no template squad"
    template_pid = int.from_bytes(assign[niue_rows[0] + 4 : niue_rows[0] + 8], "little")
    tpl_o = next(
        o
        for o in range(0, len(player), P_REC)
        if int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little") == template_pid
    )
    template = bytes(player[tpl_o : tpl_o + P_REC])

    new_players = bytearray()
    new_assign = bytearray()
    with zipfile.ZipFile(args.zip) as z:
        for i, (key, es, en, fid, _slot, ted, folder) in enumerate(NATIONS):
            path = next(n for n in z.namelist() if n.endswith("/" + ted))
            _name, _short, squad = read_ted(z.read(path))
            tid = TID_FIRST + i
            for j, (ted_rec, shirt, place) in enumerate(squad):
                name = (
                    ted_rec[0x36 : 0x36 + 61]
                    .split(b"\0")[0]
                    .decode("utf-8", "replace")
                    .strip()
                )
                if not name:
                    continue
                rec = bytearray(template)
                pid = next_pid
                next_pid += 1
                rec[E.P_ID : E.P_ID + 4] = pid.to_bytes(4, "little")
                rec[E.P_NAME : E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(
                    name
                )
                for (byte, bit, width), field in STATS:
                    value = bits(ted_rec, byte, bit, width)
                    if value:
                        E.setf(rec, field, value)
                for (byte, bit, width), field in POSITIONS:
                    E.setf(rec, field, bits(ted_rec, byte, bit, width))
                E.setf(rec, "Nationality", fid)
                new_players.extend(rec)
                a = bytearray(A_REC)
                eid += 1
                a[0:4] = eid.to_bytes(4, "little")
                a[4:8] = pid.to_bytes(4, "little")
                a[8:12] = tid.to_bytes(4, "little")
                pack = (pid & ~E.SHIRT_MASK) | ((shirt - 1) & E.SHIRT_MASK)
                pack |= (j << 10) & E.ORDER_MASK
                a[12:16] = pack.to_bytes(4, "little")
                new_assign.extend(a)
            filled = sum(
                1 for r in squad if r[0][0x36 : 0x36 + 61].split(b"\0")[0].strip()
            )
            print("%-24s %2d nuevos jugadores" % (es, filled))

    if not args.apply:
        print(
            "dry run: %d nuevos jugadores, %d filas"
            % (len(new_players) // P_REC, len(new_assign) // A_REC)
        )
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("squad-rebuild-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    shutil.copy2(db / "Player.bin", backup / "Player.bin")
    shutil.copy2(db / "PlayerAssignment.bin", backup / "PlayerAssignment.bin")

    # Free the 138 current players: a free agent is a player with no assignment row.
    freed = {o for v in rows_of.values() for o in v}
    kept = bytearray(
        b"".join(
            bytes(assign[o : o + A_REC])
            for o in range(0, len(assign), A_REC)
            if o not in freed
        )
    )
    player.extend(new_players)
    kept.extend(new_assign)
    (db / "Player.bin").write_bytes(pesdb.wesys_pack(bytes(player), heads["Player"]))
    (db / "PlayerAssignment.bin").write_bytes(
        pesdb.wesys_pack(bytes(kept), heads["PlayerAssignment"])
    )
    print(
        "written: %d liberados, %d nuevos; backup %s"
        % (len(freed), len(new_assign) // A_REC, backup)
    )


if __name__ == "__main__":
    main()
