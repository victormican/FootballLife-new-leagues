"""Restore localized Country.bin slots in an already built world.

The earlier build wrote the English name into every language column of
Country.bin, so the game showed "Czech Republic" where its own Spanish row said
"República Checa".  This repair copies the untouched language columns back from
the FL27 base for every country that already existed there, then runs the
normal install_names() pass so the English column and the three-letter tag
still come from the national teams.  Countries added by the world keep their
rows; nothing is deleted.

    python tools/repair_localized_country_names.py <world> [<base>]
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fix_national_teams as FNT
import mkflags
import pesdb

COUNTRY_REC = 1420


def repair(world, base=FNT.BASE, log=print):
    import add_national_groups as NG

    cpath = os.path.join(FNT._db(world), "Country.bin")
    cur = bytearray(pesdb.wesys_unpack(open(cpath, "rb").read()))
    raw = pesdb.wesys_unpack(open(os.path.join(base, "Country.bin"), "rb").read())
    slots = list(mkflags.COUNTRY_NAMES)
    keep_from = (mkflags.COUNTRY_EN, slots[8])

    base_rows = {}
    for o in range(0, len(raw), COUNTRY_REC):
        fid = (int.from_bytes(raw[o : o + 4], "little") >> 10) & 0x1FF
        base_rows[fid] = raw[o : o + COUNTRY_REC]

    restored = 0
    for o in range(0, len(cur), COUNTRY_REC):
        fid = (int.from_bytes(cur[o : o + 4], "little") >> 10) & 0x1FF
        old = base_rows.get(fid)
        if old is None:
            continue
        for off in slots:
            if off in keep_from:
                continue
            cur[o + off : o + off + 70] = old[off : off + 70]
        restored += 1
    open(cpath, "wb").write(pesdb.wesys_pack(bytes(cur)))
    FNT.install_names(world, base=base, log=log)
    log("localized country names restored for %d base countries" % restored)
    return restored


if __name__ == "__main__":
    repair(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else FNT.BASE)
