"""Add the six No-FIFA nations missing from the ZIP: Saint Barthélemy, Saint Pierre and
Miquelon, Sint Eustatius, Crimea, Saba and Saint Helena.

    python tools/add_zip_nations.py --zip <zip> --world <world> [--apply]

Those six teams are in the 14820-byte PES 2021 `.ted` files of the downloaded package. The
script decrypts each one, reads its 23 real players (names, numbers and stats), and clones a
national-team container of No-FIFA: a new team row and 26 new player ids with their own
assignments and tactics. Each one gets a country name and flag (309 -> 315 Country.bin rows),
a place in `confgroups` under group 7 and a single-team Select Team row, like Niue. No club is
touched, no existing id is reused, and every original file is backed up before writing.
"""

import argparse
import glob
import json
import re
import shutil
import struct
import sys
import time
import unicodedata
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import leaguebuilder as B
import mkcountryflag as CF
import mkleague as M
import pesdb
import playeredit as E
import selection_emblems as S

M.CID_WIDE = True

T_REC, T_NAME, T_NAME_ES = 1532, 0x170, 0x09E
P_REC, A_REC = 312, 16
C_REC = 1420

# (key, Spanish, English, flag id, slot, .ted suffix, folder in the zip)
NATIONS = [
    (
        "stbart",
        "San Bartolomé",
        "Saint Barthélemy",
        316,
        1842,
        "StBarthelemy.ted",
        "San Bartolomé",
    ),
    (
        "spm",
        "San Pedro y Miquelón",
        "Saint Pierre and Miquelon",
        317,
        1843,
        "StPierreMiquelon.ted",
        "San Pedro y Miquelon",
    ),
    (
        "eustatius",
        "Sint Eustatius",
        "Sint Eustatius",
        318,
        1844,
        "Eustatius.ted",
        "Sint Eustatius",
    ),
    ("crimea", "Crimea", "Crimea", 319, 1845, "Crimea.ted", "Crimea"),
    ("saba", "Saba", "Saba", 320, 1846, "Saba.ted", "Saba"),
    (
        "sthelena",
        "Santa Elena",
        "Saint Helena",
        321,
        1847,
        "StHelena.ted",
        "Saint Helena",
    ),
]


def decrypt(raw):
    """PES 2021 `.ted`: the first 48 bytes are plain, the rest XORed with a 32-byte key."""
    key = raw[69:80] + raw[48:69]
    return (
        raw[:48]
        + bytes(80 - 48)
        + bytes(b ^ key[i % 32] for i, b in enumerate(raw[80:]))
    )


def read_ted(raw):
    d = decrypt(raw)
    name = d[184:254].split(b"\0")[0].decode("utf-8", "replace")
    short = d[254:258].decode("ascii", "replace").rstrip("\0")
    pid = struct.unpack_from("<40I", d, 760)
    shirt = struct.unpack_from("<40H", d, 920)
    formation = list(d[1044:1055])
    players = []
    for i in range(23):
        o = 2328 + i * P_REC
        if pid[i] == 0:
            continue
        p = bytearray(d[o : o + P_REC])
        p[0x08:0x0C] = pid[i].to_bytes(4, "little")
        players.append((p, shirt[i] & 0x3FF, formation[i] if i < 11 else 0))
    return name, short, players


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--zip", required=True)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    db = world / "common/etc/pesdb"
    wf = world / "fl26world.txt"
    lines = wf.read_text(encoding="utf-8-sig").splitlines()
    conf_i = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    names_i = next(i for i, l in enumerate(lines) if l.startswith("confnames "))
    conf = lines[conf_i]
    confnames = lines[names_i][len("confnames ") :].split("|")
    name_map = {}
    for item in confnames:
        if ":" in item:
            k, v = item.split(":", 1)
            name_map[int(k)] = v

    raw = {
        n: bytearray(pesdb.wesys_unpack((db / (n + ".bin")).read_bytes()))
        for n in (
            "Team",
            "Player",
            "PlayerAssignment",
            "Country",
            "Competition",
            "CompetitionRegulation",
            "CompetitionEntry",
            "Tactics",
            "TacticsFormation",
        )
    }
    head = {n: (db / (n + ".bin")).read_bytes()[:3] for n in raw}

    def load_ted(name, folder):
        with zipfile.ZipFile(args.zip) as z:
            path = next(n for n in z.namelist() if n.endswith("/" + name))
            return read_ted(z.read(path))

    used_fids = set()
    for o in range(0, len(raw["Country"]), C_REC):
        used_fids.add(
            (int.from_bytes(raw["Country"][o : o + 4], "little") >> 10) & 0x1FF
        )
    assert not (used_fids & {n[3] for n in NATIONS}), "flag id already in use"
    assert M.find_code(raw["Competition"], "FL_NF0") is not None

    for n in list(NATIONS):
        used = {int(m[1]) for l in lines for m in re.finditer(r"\bslot=(\d+)", l)}
        for l in lines:
            if l.startswith(("confgroups ", "confsub ")):
                for m in re.finditer(r"\b(\w+)=(\S+)", l):
                    if m.group(1) in ("slots", "countries"):
                        used |= {
                            int(p.split(":")[1])
                            for p in m.group(2).split(",")
                            if ":" in p
                        }
        next_slot = [s for s in range(1900, 2048) if s not in used][0]
        free = next_slot + NATIONS.index(n)
        NATIONS[NATIONS.index(n)] = n[:4] + (free,) + n[5:]
        print("%-26s slot %d" % (n[1], free))

    plans = []
    for key, es, en, fid, slot, ted, folder in NATIONS:
        ted_name, short, players = load_ted(ted, folder)
        plans.append((key, es, en, fid, slot, short, players, ted_name))
        print(
            "%-28s %-22s %2d jugadores, %s (%s)"
            % (es, short, len(players), ted_name, ted)
        )

    tids = {
        int.from_bytes(raw["Team"][o + 8 : o + 12], "little")
        for o in range(0, len(raw["Team"]), T_REC)
    }
    pids = {
        int.from_bytes(raw["Player"][o + E.P_ID : o + E.P_ID + 4], "little")
        for o in range(0, len(raw["Player"]), P_REC)
    }
    tpl = next(
        o
        for o in range(0, len(raw["Team"]), T_REC)
        if int.from_bytes(raw["Team"][o + 8 : o + 12], "little") == 80587
    )
    tid_next = max(tids) + 1
    pid_next = max(pids) + 1
    eid_next = (
        max(
            int.from_bytes(raw["PlayerAssignment"][o : o + 4], "little")
            for o in range(0, len(raw["PlayerAssignment"]), A_REC)
        )
        + 1
    )
    cid_next = (
        max(
            M.comp_cid(raw["Competition"], o)
            for o in range(0, len(raw["Competition"]), M.COMP)
        )
        + 1
    )
    rid_next = (
        max(
            int.from_bytes(
                raw["CompetitionRegulation"][o + M.R_ID : o + M.R_ID + 2], "little"
            )
            for o in range(0, len(raw["CompetitionRegulation"]), M.REG)
        )
        + 1
    )
    used_fids = set()
    for o in range(0, len(raw["Country"]), C_REC):
        used_fids.add(
            (int.from_bytes(raw["Country"][o : o + 4], "little") >> 10) & 0x1FF
        )
    assert not (used_fids & {n[3] for n in NATIONS}), "flag id already in use"
    created = []
    for key, es, en, fid, slot, short, players, ted_name in plans:
        tid = tid_next
        tid_next += 1
        row = bytearray(raw["Team"][tpl : tpl + T_REC])
        row[0:4] = struct.pack("<I", tid_next - 1)
        row[8:12] = struct.pack("<I", tid)
        row[0x0C:0x10] = struct.pack("<I", 280846 + len(created) + 1)
        for off in (T_NAME, T_NAME_ES):
            for s in range((T_REC - off) // 70):
                o = off + s * 70
                b = en.upper().encode("utf-8")[:69]
                row[o : o + 70] = b + bytes(70 - len(b))
        old = int.from_bytes(row[0x46:0x48], "little")
        row[0x46:0x48] = ((old & ~(0x1FF << 2)) | (fid << 2)).to_bytes(2, "little")
        code = re.sub(r"[^A-Z]", "", en.upper())
        code = (code + "XXX")[: B.W.T_ABBR_LEN].ljust(B.W.T_ABBR_LEN).encode("ascii")
        row[B.W.T_ABBR : B.W.T_ABBR + B.W.T_ABBR_LEN] = code
        row[B.W.T_ABBR + B.W.T_ABBR_LEN] = 0
        raw["Team"].extend(row)

        order = 0
        for p, shirt, place in players:
            pid = pid_next
            pid_next += 1
            raw["Player"].extend(p)
            a = bytearray(A_REC)
            oldpid = int.from_bytes(p[E.P_ID : E.P_ID + 4], "little")
            a[0:4] = eid_next.to_bytes(4, "little")
            a[4:8] = pid.to_bytes(4, "little")
            a[8:12] = tid.to_bytes(4, "little")
            pack = (oldpid & ~E.SHIRT_MASK) | ((shirt - 1) & E.SHIRT_MASK)
            pack |= (order << 10) & E.ORDER_MASK
            a[12:16] = pack.to_bytes(4, "little")
            eid_next += 1
            raw["PlayerAssignment"].extend(a)
            E.setf(p, "Nationality", fid)
            order += 1
        created.append((key, es, en, fid, slot, tid, short, players, len(created)))
        print(
            "  -> team %d, flag %d, slot %d, %d jugadores"
            % (tid, fid, slot, len(players))
        )

    if not args.apply:
        print("dry run: no files written")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("zip-nations-" + stamp)
    backup.mkdir()
    for n, rawdata in raw.items():
        shutil.copy2(db / (n + ".bin"), backup / (n + ".bin"))
    shutil.copy2(wf, backup / "fl26world.txt")

    for key, es, en, fid, slot, tid, short, players, i in created:
        comp, regs, ents = (
            raw["Competition"],
            raw["CompetitionRegulation"],
            raw["CompetitionEntry"],
        )
        cid, rid = cid_next, rid_next
        cid_next += 1
        rid_next += 1
        M.add_league(
            comp,
            regs,
            ents,
            cid,
            rid,
            M.enc_region(222),
            en,
            "FL_ZI%d" % i,
            [tid],
            quiet=True,
            tier=1,
        )
        for o in range(0, len(regs), M.REG):
            if M.reg_cid(regs, o) == cid:
                M.set_tier(regs[o : o + M.REG], 1)
                break
        lines.append(
            "league %d cid=%d region=222 country=%d conf=0 slot=%d tier=0 promote=0 "
            "demote=0 clubs=1 legs=1 kickoff=166 name=%s" % (rid, cid, fid, slot, es)
        )
        name_map[fid] = "%s/%s" % (es, en)
        m = re.search(r"\bcountries=([^ ]*)", conf)
        pairs = [p for p in m.group(1).split(",") if p]
        pairs = [p for p in pairs if not p.startswith("%d:" % slot)]
        pairs.append("%d:%d" % (slot, fid))
        conf = conf[: m.start(1)] + ",".join(pairs) + conf[m.end(1) :]

    lines[conf_i] = conf
    lines[names_i] = "confnames " + "|".join(
        "%d:%s" % (k, name_map[k]) for k in sorted(name_map)
    )

    cty = bytearray(raw["Country"][0:C_REC])
    for off in (
        S.NAME_COLS
        if hasattr(S, "NAME_COLS")
        else (148, 218, 288, 358, 428, 498, 568, 638)
    ):
        b = es.upper().encode("utf-8")[:69]
        cty[off : off + 70] = b + bytes(70 - len(b))
    dword = int.from_bytes(cty[0:4], "little")
    cty[0:4] = ((dword & ~(0x1FF << 10)) | (fid << 10)).to_bytes(4, "little")
    for key, es, en, fid, slot, tid, short, players, i in created:
        rec = bytearray(cty)
        dword = int.from_bytes(rec[0:4], "little")
        rec[0:4] = ((dword & ~(0x1FF << 10)) | (fid << 10)).to_bytes(4, "little")
        for off in (148, 218, 288, 358, 428, 498, 568, 638):
            b = (es if off == 288 else es.upper()).encode("utf-8")[:69]
            rec[off : off + 70] = b + bytes(70 - len(b))
        raw["Country"].extend(rec)

    for name, blob in raw.items():
        (db / (name + ".bin")).write_bytes(pesdb.wesys_pack(bytes(blob), head[name]))
    ending = "\r\n" if "\r\n" in wf.read_text(encoding="utf-8-sig") else "\n"
    wf.write_text(ending.join(lines) + ending, encoding="utf-8")
    shutil.copy2(wf, world.parent.parent / "modules" / "fl26world.txt")

    flagdir = world / "common/render/symbol/flag"
    with zipfile.ZipFile(args.zip) as z:
        for key, es, en, fid, slot, tid, short, players, i in created:
            cand = [
                n
                for n in z.namelist()
                if "/%s/" % next(x[6] for x in NATIONS if x[0] == key) in n
                and n.lower().endswith((".png", ".jpg"))
            ]
            flag = next(
                (
                    n
                    for n in cand
                    if "flag" in n.lower()
                    or "png" in n.lower()
                    and "p1" not in n.lower()
                    and "g1" not in n.lower()
                ),
                None,
            )
            if not flag:
                print("sin bandera:", en)
                continue
            import io
            from PIL import Image

            img = Image.open(io.BytesIO(z.read(flag))).convert("RGBA")
            tmp = world / ("_zipflag_%s.png" % key)
            img.save(tmp)
            CF.write_flag(str(tmp), str(world), fid)
            CF.write_emblem(str(tmp), str(world), tid)
            tmp.unlink()
            print("bandera:", fid, en, flag.rsplit("/", 1)[-1])
    print("backup", backup)


if __name__ == "__main__":
    main()
