"""Finish the Classics layer: all classics live in the Classic Teams group, never among the
FIFA national teams, and prove the layer is sound before it goes to the game."""

import os, sys, collections, math

sys.path.insert(0, r"C:\Users\viarm\test-carpeta\footballlife-next\tools")
import pesdb, playeredit as E, mkworld as W

LAYER = r"C:\Users\viarm\test-carpeta\footballlife-next\out\classics-layer\_FL26Classics\common\etc\pesdb"
WORLD = r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica\common\etc\pesdb"
T_POOL, T_NATIONAL = 0x4F, 0x53
T = 1532

data = open(os.path.join(LAYER, "Team.bin"), "rb").read()
hdr = data[:3]
teams = bytearray(pesdb.wesys_unpack(data))
n = len(teams) // T
base_ids = set()
wraw = pesdb.wesys_unpack(open(os.path.join(WORLD, "Team.bin"), "rb").read())
for i in range(len(wraw) // T):
    base_ids.add(int.from_bytes(wraw[i * T + 8 : i * T + 12], "little"))

cleared = 0
for i in range(n):
    o = i * T
    tid = int.from_bytes(teams[o + 8 : o + 12], "little")
    if tid in base_ids:
        continue
    if teams[o + T_NATIONAL] & 0x80:
        teams[o + T_NATIONAL] &= 0x7F
        cleared += 1
    teams[o + T_POOL] = (teams[o + T_POOL] & 0x0F) | 0x10
open(os.path.join(LAYER, "Team.bin"), "wb").write(pesdb.wesys_pack(bytes(teams), hdr))
print("national flag cleared on", cleared, "classics; pool = Classic Teams")


def tname(r):
    return (
        r[W.T_NAME : W.T_NAME + W.T_NAME_LEN].split(b"\0")[0].decode("utf-8", "replace")
    )


new_rows = [
    (i, int.from_bytes(teams[i * T + 8 : i * T + 12], "little"))
    for i in range(n)
    if int.from_bytes(teams[i * T + 8 : i * T + 12], "little") not in base_ids
]
print("teams", n, "rows | new", len(new_rows), "| world rows", len(wraw) // T)
print(
    "first new",
    [(i, tid, tname(teams[i * T : (i + 1) * T])) for i, tid in new_rows[:3]],
)
print(
    "last new ",
    [(i, tid, tname(teams[i * T : (i + 1) * T])) for i, tid in new_rows[-3:]],
)
natives = [
    tname(teams[i * T : (i + 1) * T])
    for i in range(n)
    if int.from_bytes(teams[i * T + 8 : i * T + 12], "little") in (900, 905, 910)
]
print("native classics still there:", natives)
print(
    "utf8 check:",
    tname(teams[new_rows[120][0] * T : (new_rows[120][0] + 1) * T])
    .encode("unicode_escape")
    .decode(),
)

# assignments
adata = open(os.path.join(LAYER, "PlayerAssignment.bin"), "rb").read()
ar = pesdb.wesys_unpack(adata)
rows = len(ar) // E.A_REC
per = collections.Counter()
orders = collections.Counter()
for o in range(0, len(ar), E.A_REC):
    t = int.from_bytes(ar[o + E.A_TID : o + E.A_TID + 4], "little")
    per[t] += 1
    orders[
        (
            t,
            (
                int.from_bytes(ar[o + E.A_PACK : o + E.A_PACK + 4], "little")
                & E.ORDER_MASK
            )
            >> E.ORDER_SHIFT,
        )
    ] += 1
bad = [k for k, v in per.items() if k not in base_ids and v != 30]
print("assignments", rows, "| new teams with a squad != 30:", bad[:5], len(bad))
print("duplicate (team, order):", sum(1 for v in orders.values() if v > 1))
print(
    "world assignments",
    len(
        pesdb.wesys_unpack(
            open(os.path.join(WORLD, "PlayerAssignment.bin"), "rb").read()
        )
    )
    // E.A_REC,
)

# players: ids of the appended block
pdata = open(os.path.join(LAYER, "Player.bin"), "rb").read()
import struct, zlib

c_len, raw_len = struct.unpack("<II", pdata[8:16])
print(
    "players",
    raw_len // E.P_REC,
    "rows | world",
    len(pesdb.wesys_unpack(open(os.path.join(WORLD, "Player.bin"), "rb").read()))
    // E.P_REC,
)
