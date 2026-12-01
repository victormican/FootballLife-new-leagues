"""Normalise the three-letter team abbreviation in Team.bin.

The game copies a team's abbreviation with strcpy_s(dest, 4, src): it reads from
the 3-byte field until a terminator and expects that terminator within the four
bytes it owns.  A national youth team written with a fourth character (CEN5,
SAO7, ...) makes strcpy_s report ERANGE, which the release CRT turns into
__fastfail(5) and the game dies while it builds the team lists.  This pass copies
each youth team's parent national code (repeats are fine: the name and the id
differ) and makes sure every record terminates inside its field.

    python tools/fix_team_abbr.py <Team.bin> [<Team.bin> ...]
    python tools/fix_team_abbr.py --check <Team.bin> [...]
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pesdb

REC, NAME, ABBR, ABBR_LEN, FLAG, CTY = 1532, 0x170, 0x372, 3, 0x53, 0x46
YOUTH = re.compile(r" U(?:15|17|20|23)$")


def cstr(raw):
    return raw.split(b"\0", 1)[0].decode("utf-8", "replace").strip()


def ok(field):
    """field: the 4 bytes the game may read. A terminator and alnum before it."""
    if b"\0" not in field:
        return False
    code = field.split(b"\0", 1)[0]
    return bool(code) and all(48 <= b <= 57 or 65 <= b <= 90 for b in code)


def fid_of(row):
    return (int.from_bytes(row[CTY : CTY + 2], "little") >> 2) & 0x1FF


def name_of(row):
    return cstr(row[NAME : NAME + 70])


def scan(data):
    bad = []
    for i in range(len(data) // REC):
        row = data[i * REC : (i + 1) * REC]
        if not ok(row[ABBR : ABBR + 4]):
            bad.append((i, fid_of(row), name_of(row), bytes(row[ABBR : ABBR + 4])))
    return bad


def repair(data, log=print):
    parents = {}
    for i in range(len(data) // REC):
        row = data[i * REC : (i + 1) * REC]
        if not row[FLAG] & 0x80 or YOUTH.search(name_of(row)):
            continue
        code = row[ABBR : ABBR + 4].split(b"\0", 1)[0]
        if ok(row[ABBR : ABBR + 4]):
            parents.setdefault(fid_of(row), code)

    changed, youth = 0, 0
    for i in range(len(data) // REC):
        o = i * REC
        row = data[o : o + REC]
        field = bytes(data[o + ABBR : o + ABBR + 4])
        if ok(field):
            continue
        if YOUTH.search(name_of(row)):
            youth += 1
        target = parents.get(fid_of(row)) if YOUTH.search(name_of(row)) else None
        if target is None:
            code = field.split(b"\0", 1)[0]
            target = (
                code
                if code and all(48 <= b <= 57 or 65 <= b <= 90 for b in code)
                else b"CLB"
            )
        new = target[:ABBR_LEN].ljust(ABBR_LEN, b"\0")
        data[o + ABBR : o + ABBR + ABBR_LEN] = new
        data[o + ABBR + ABBR_LEN] = 0
        changed += 1
    log("team abbreviations: %d youth teams, %d records rewritten" % (youth, changed))
    return changed


def normalise(path, log=print):
    """Repair a Team.bin in place; raise instead of leaving a bad record behind."""
    data = bytearray(pesdb.wesys_unpack(open(path, "rb").read()))
    bad = scan(data)
    if not bad:
        log(
            "team abbreviations: all %d records terminate in the field"
            % (len(data) // REC)
        )
        return 0
    repair(data, log=log)
    after = scan(data)
    if after:
        raise SystemExit("team abbreviations still bad: %r" % (after[:6],))
    with open(path, "wb") as f:
        f.write(pesdb.wesys_pack(bytes(data)))
    log("team abbreviations: wrote %s (%d bad before)" % (path, len(bad)))
    return len(bad)


def main(argv):
    check = "--check" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if not paths:
        raise SystemExit(__doc__)
    failed = 0
    for path in paths:
        data = bytearray(pesdb.wesys_unpack(open(path, "rb").read()))
        bad = scan(data)
        print("%s: %d bad of %d" % (path, len(bad), len(data) // REC))
        for item in bad[:12]:
            print("   ", item)
        if check:
            failed += len(bad)
            continue
        if not bad:
            continue
        repair(data, log=print)
        after = scan(data)
        if after:
            print("   STILL BAD:", after[:6])
            failed += len(after)
            continue
        tmp = path + ".abbr-tmp"
        with open(tmp, "wb") as f:
            f.write(pesdb.wesys_pack(bytes(data)))
        os.replace(tmp, path)
        print("   written")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
