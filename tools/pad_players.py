"""python pad_players.py --db <livecpk world's pesdb dir> [--target 3598840]

Grow Player.bin to the ten-times world: every id of the current world is kept byte for byte,
and the ids that are free below PID_MAX are filled with unassigned reserve records, in id
order, until the table holds `target` records.  No PlayerAssignment.bin row is written, so the
reserves never enter a squad.

The table is streamed through zlib: a 3.6M-record Player.bin is over a gigabyte unpacked, so
building it as one bytearray (and zlib.compress on the whole thing) would need several GB of
RAM.  Only the original table and a dict of its ids are held in memory.  A rebuild sees the
unpacked size in the WESYS header and leaves an already-padded table alone.
"""

import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lbplayers as P
import pesdb

TARGET = 3598840  # the 359884 players of the FL27 world's stamp, times ten
P_REC, P_ID = P.P_REC, P.P_ID
P_NAME = 0x44
P_NAME_BYTES = 0x3D * 4  # playeredit's four name slots fill the rest of the record


def record_count(path):
    with open(path, "rb") as f:
        head = f.read(16)
    if len(head) == 16 and head[3:8] == b"WESYS":
        return struct.unpack("<II", head[8:16])[1] // P_REC
    return os.path.getsize(path) // P_REC


def apply(db, target=TARGET, pid_max=P.PID_MAX, log=print):
    path = os.path.join(db, "Player.bin")
    have = record_count(path)
    if have >= target:
        log("player records: already %d (target %d)" % (have, target))
        return have

    raw = pesdb.wesys_unpack(open(path, "rb").read())
    by_id = {
        int.from_bytes(raw[o + P_ID : o + P_ID + 4], "little"): o
        for o in range(0, len(raw), P_REC)
    }
    assert len(by_id) == len(raw) // P_REC, "Player.bin has duplicate ids"
    assert max(by_id) <= pid_max, "a player id is past PID_MAX"
    need = target - len(by_id)
    free = pid_max - len(by_id)
    if need > free:
        raise SystemExit(
            "only %d free ids below %d, cannot add %d reserve players"
            % (free, pid_max, need)
        )

    template = bytearray(raw[:P_REC])
    template[P_NAME : P_NAME + P_NAME_BYTES] = bytes(P_NAME_BYTES)
    pid_bytes = lambda pid: pid.to_bytes(4, "little")

    tmp = path + ".pad"
    comp = zlib.compressobj(9)
    added = 0
    written = 0
    with open(tmp, "wb") as out:
        out.write(
            bytes(16)
        )  # the WESYS header is filled in once the compressed size is known
        for pid in range(1, pid_max + 1):
            o = by_id.get(pid)
            if o is None:
                if added == need:
                    continue
                rec = bytearray(template)
                rec[P_ID : P_ID + 4] = pid_bytes(pid)
                added += 1
            else:
                rec = raw[o : o + P_REC]
            out.write(comp.compress(rec))
            written += 1
        out.write(comp.flush())
        csz = out.tell() - 16
        out.seek(0)
        out.write(b"\x00\x01\x01" + b"WESYS" + struct.pack("<II", csz, written * P_REC))
    os.replace(tmp, path)
    log(
        "player records: %d + %d unassigned reserves -> %d (max id %d)"
        % (len(by_id), added, written, pid_max)
    )
    return written


def main():
    a = sys.argv[1:]
    db = a[a.index("--db") + 1] if "--db" in a else None
    if not db:
        print(__doc__)
        return 1
    target = int(a[a.index("--target") + 1]) if "--target" in a else TARGET
    apply(db, target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
