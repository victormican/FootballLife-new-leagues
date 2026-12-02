"""Build a test world whose team row 16,384 is referenced by a real league.

The team handle is `team_id << 14 | row`; row 16,384 is the first row that needs
the 15th bit.  This appends 334 records (333 pads + the test team) to Team.bin and
puts the test team's id in the first entrant of a 20-team league.  The test root is
a second livecpk root; the rest of the world falls back to _FL26SouthAmerica.
"""

import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkleague as M
import pesdb

SRC = r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
DST = r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26TeamwideTest"
WORLD = r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"
REC, NAME, ABBR, FLAG = 1532, 0x170, 0x372, 0x53
TEST_ID = 200000
PADS = 333


def cstr(raw):
    return raw.split(b"\0", 1)[0].decode("utf-8", "replace").strip()


def fit(text, n):
    b = text.encode("utf-8")[: n - 1]
    return b + bytes(n - len(b))


def main():
    db = os.path.join(SRC, "common", "etc", "pesdb")
    out = os.path.join(DST, "common", "etc", "pesdb")
    os.makedirs(out, exist_ok=True)
    team = bytearray(
        pesdb.wesys_unpack(open(os.path.join(db, "Team.bin"), "rb").read())
    )
    before = len(team) // REC
    template = None
    for o in range(0, len(team), REC):
        row = team[o : o + REC]
        if row[FLAG] & 0x80:
            continue
        if cstr(row[NAME : NAME + 70]):
            template = bytes(row)
            break
    if template is None:
        raise SystemExit("no club template")

    def clone(team_id, name, abbr):
        row = bytearray(template)
        row[8:12] = team_id.to_bytes(4, "little")
        row[0x0C:0x10] = (team_id + 1000000).to_bytes(4, "little")
        row[NAME : NAME + 70] = fit(name, 70)
        row[ABBR : ABBR + 3] = abbr.encode("ascii")[:3].ljust(3, b"\0")
        row[ABBR + 3] = 0
        row[FLAG] &= ~0x80
        return bytes(row)

    for k in range(PADS):
        team.extend(clone(TEST_ID + 1 + k, "TW PAD %03d" % k, "P%02d" % (k % 100)))
    team.extend(clone(TEST_ID, "TEAMWIDE TEST", "TWT"))
    row = len(team) // REC - 1
    open(os.path.join(out, "Team.bin"), "wb").write(pesdb.wesys_pack(bytes(team)))

    ents = bytearray(M.load(db, "CompetitionEntry.bin"))
    counts = {}
    for o in range(0, len(ents), M.ENT):
        counts[M.ent_cid(ents, o)] = counts.get(M.ent_cid(ents, o), 0) + 1
    cid = next((c for c, n in sorted(counts.items()) if n >= 20 and c > 0), None)
    if cid is None:
        raise SystemExit("no 20-team competition")
    first = next(o for o in range(0, len(ents), M.ENT) if M.ent_cid(ents, o) == cid)
    ents[first + M.E_TEAM : first + M.E_TEAM + 4] = TEST_ID.to_bytes(4, "little")
    open(os.path.join(out, "CompetitionEntry.bin"), "wb").write(
        pesdb.wesys_pack(bytes(ents))
    )
    name = ""
    for line in open(WORLD, encoding="utf-8-sig", errors="replace"):
        if line.startswith("league ") and ("cid=%d " % cid) in line:
            m = re.search(r"\bname=(.*)$", line)
            name = m.group(1).strip() if m else ""
            break
    print("test team id %d row %d (was %d records)" % (TEST_ID, row, before))
    print("competition cid %d (%d entries) name=%s" % (cid, counts[cid], name))
    print("test root", DST)


if __name__ == "__main__":
    main()
