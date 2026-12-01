"""test_team_abbr.py -- the 3-byte team abbreviation must terminate inside the
four bytes the game's strcpy_s(dest, 4, src) owns (tools/fix_team_abbr.py).

A fourth character in the field made strcpy_s report ERANGE; the release CRT
turns that into __fastfail(5) and the game died building the team lists.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fix_team_abbr as F

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def record(name, fid, abbr, flag=True):
    row = bytearray(F.REC)
    row[0x08:0x0C] = (1000 + fid).to_bytes(4, "little")
    row[F.CTY : F.CTY + 2] = ((fid & 0x1FF) << 2).to_bytes(2, "little")
    row[F.FLAG] = 0x80 if flag else 0
    raw = name.encode("utf-8")[:69]
    row[F.NAME : F.NAME + 70] = raw + bytes(70 - len(raw))
    row[F.ABBR : F.ABBR + 4] = abbr.ljust(4, b"\0")[:4]
    return row


parent = record("CENTRAL AFRICAN REPUBLIC", 52, b"CAF")
youth = record("CENTRAL AFRICAN REPUBLIC U15", 52, b"CEN5")
club = record("Olympique Marseille", 208, b"OM", flag=False)
data = bytearray(parent + youth + club)

ok("a clean 3-letter code terminates", F.ok(b"CAF\0"))
ok("a two-letter code with padding terminates", F.ok(b"OM\0\0"))
ok("a fourth character is not accepted", not F.ok(b"CEN5"))
ok(
    "scan finds only the youth record",
    [b[2] for b in F.scan(data)] == ["CENTRAL AFRICAN REPUBLIC U15"],
)
F.repair(data, log=lambda s: None)
ok(
    "youth copies the parent three letters",
    data[F.REC + F.ABBR : F.REC + F.ABBR + 3] == b"CAF",
)
ok("youth terminates at once", data[F.REC + F.ABBR + 3] == 0)
ok("the parent keeps its code", data[F.ABBR : F.ABBR + 3] == b"CAF")
ok(
    "an unrelated club keeps its two letters",
    data[2 * F.REC + F.ABBR : 2 * F.REC + F.ABBR + 4] == b"OM\0\0",
)
ok("nothing is left to scan", F.scan(data) == [])

print("all passed (%d)" % N)
