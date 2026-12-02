"""Integrate a NewLife Classics release into an installed FL27 world as a data layer.

The world's own tables are copied, and the release's teams are appended to Team.bin, its
new players to Player.bin and one PlayerAssignment.bin row per player and team -- exactly
the way the game files its own classic teams: high nibble 1 at Team.bin +0x4f (the
"Classic Teams" group), in no competition, so they are picked in Select Team and play in
Kick Off.

Nothing already in the world changes: every id, row, player and assignment stays byte for
byte.  The layer is written to a folder of its own, to be mounted as a livecpk root after
the world's, so taking the root out puts the world back as it was.

Player.bin is over a gigabyte unpacked, so it is read and written in a stream and never
held whole: only the id list and a few hundred template records stay in memory.

    python classics_layer.py --zip NewLife-....zip --db <world pesdb> --out <layer pesdb>
"""

import argparse
import array
import bisect
import csv
import io
import json
import os
import random
import re
import struct
import sys
import time
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pesdb
import playeredit as E
import mkworld as W
import lbplayers as P

T_COUNTRY = 0x46
T_POOL = 0x4F
T_NATIONAL = 0x53
POOL_CLASSIC = 1
CLUB_ID_MAX = 81919
LEVELS = ("Classic Clubs", "Classic Nations", "Brands")
YOUTH_NAME = re.compile(r"\sU(15|17|20|23)$")
BRAND_COUNTRY = 208  # the pack's own brand country
NATIVE_CLASSICS = (
    11  # the game's own Classic Teams (Rainmakers ... Titans), kept as they are
)
BRAND_SQUAD = 30  # a brand's squad: the pack's own brands have 30
PES_UNITED = "PES United"
# the game's own default squad (Castolo, Minanda, Ordaz ...), the ids that still exist
PES_IDS = (
    3601025,
    3601026,
    3601027,
    3601028,
    3601032,
    3601034,
    93001,
    93002,
    93003,
    93010,
    93011,
    93012,
    93013,
    93016,
    93018,
    93020,
    93022,
)
# the 7 the pack ships, then these, to fill Brands up to 50 next to the game's 11 Classics
BRANDS_FULL = (
    "Umbro Stars",
    "Kappa Stars",
    "Joma Stars",
    "Macron Stars",
    "Castore Stars",
    "Hummel Stars",
    "Le Coq Sportif Stars",
    "Under Armour Stars",
    "Mizuno Stars",
    "Errea Stars",
    "Lotto Stars",
    "Diadora Stars",
    "Kelme Stars",
    "Uhlsport Stars",
    "Mitre Stars",
    "Patrick Stars",
    "Penalty Stars",
    "Topper Stars",
    "Rete Stars",
    "Givova Stars",
    "Erima Stars",
    "Jako Stars",
    "Craft Stars",
    "New Era Stars",
    "BLK Stars",
    "XBlades Stars",
    "Zeus Stars",
    "Saller Stars",
    "Acerbis Stars",
    "Kipsta Stars",
    "Capelli Stars",
    "Valsport Stars",
)
CHUNK = 4 << 20
TEMPLATES = 320


def text(b):
    return b.split(b"\0")[0].decode("utf-8", "replace").strip()


def initials(name):
    words = [w for w in name.replace("-", " ").replace(".", " ").split() if w]
    if not words:
        return "???"
    if len(words) == 1:
        return words[0][:3].upper()
    return "".join(w[0] for w in words)[:3].upper()


def abbr_for(name, taken):
    """a three-letter short name no other club wears: the name's letters first, then a
    country-free A00..Z99 code, so the search always ends"""
    letters = "".join(ch for ch in name.upper() if "A" <= ch <= "Z")
    if not letters:
        letters = "CLU"
    words = name.upper().replace("-", " ").replace(".", " ").split()
    cands = [initials(name)]
    cands += ["".join(w[0] for w in words if w)[:3], letters[:3]]
    for i in range(len(letters) - 2):
        cands.append(letters[i : i + 3])
    for c in cands:
        c = "".join(ch for ch in c.upper() if "A" <= ch <= "Z")
        c = (c + "XXX")[:3]
        if c not in taken:
            return c
    for a in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        for n in range(100):
            c = "%s%02d" % (a, n)
            if c not in taken:
                return c
    raise SystemExit("no three-letter short name left for %s" % name)


EXCLUDE_NATIONS = ("Yugoslavia", "URSS", "URSS Classics")
CONF_QUOTA = (
    ("UEFA", 36),
    ("CONMEBOL", 10),
    ("CONCACAF", 14),
    ("CAF", 20),
    ("AFC", 15),
    ("OFC", 5),
)


def read_selections(path):
    """{confederation: [(Spanish name, country id)]} of the senior national teams of a
    Selections release, in the release's own order"""
    if not path or not os.path.exists(path):
        return {}
    with zipfile.ZipFile(path) as z:
        clubs = list(
            csv.DictReader(io.StringIO(z.read("clubs.csv").decode("utf-8-sig")))
        )
    out = {}
    for c in clubs:
        league = c.get("league") or ""
        if not league.startswith("National Teams - "):
            continue
        if " U" in c["name"][-3:]:
            continue
        conf = league.split(" - ", 1)[1]
        out.setdefault(conf, []).append((c["name"].strip(), c.get("country", "")))
    return out


def read_release(path):
    with zipfile.ZipFile(path) as z:
        meta = json.loads(z.read("newlife.json"))
        clubs = list(
            csv.DictReader(io.StringIO(z.read("clubs.csv").decode("utf-8-sig")))
        )
        players = list(
            csv.DictReader(io.StringIO(z.read("players.csv").decode("utf-8-sig")))
        )
    return meta, clubs, players


def header(data):
    assert data[3:8] == b"WESYS", "not a WESYS table"
    c_len, raw_len = struct.unpack("<II", data[8:16])
    return data[:3], c_len, raw_len


def scan_players(path, assigned=None, free_wanted=0):
    """(header, raw length, id array, template records, count, free named players) without
    unpacking the table whole: the free ones (no assignment) stop at free_wanted"""
    with open(path, "rb") as f:
        data = f.read()
    hdr, c_len, raw_len = header(data)
    d = zlib.decompressobj()
    src = data[16:]
    ids = array.array("I")
    templates = []
    free = []
    count = 0
    next_t = 0
    buf = bytearray()
    pos = 0

    def eat(chunk):
        nonlocal count, next_t, pos
        buf.extend(chunk)
        while pos + E.P_REC <= len(buf):
            if count >= next_t:
                templates.append(bytes(buf[pos : pos + E.P_REC]))
                next_t = count + max(1, (raw_len // E.P_REC) // TEMPLATES)
            pid = struct.unpack_from("<I", buf, pos + E.P_ID)[0]
            ids.append(pid)
            if len(free) < free_wanted and (
                assigned is None or not in_sorted(assigned, pid)
            ):
                name = bytes(buf[pos + E.P_NAME : pos + E.P_NAME + E.P_NAME_LEN]).split(
                    b"\0"
                )[0]
                if name:
                    free.append((pid, bytes(buf[pos : pos + E.P_REC])))
            pos += E.P_REC
            count += 1
        if pos:
            del buf[:pos]
            pos = 0

    for i in range(0, len(src), CHUNK):
        eat(d.decompress(src[i : i + CHUNK]))
    eat(d.flush())
    return hdr, raw_len, ids, templates, count, free


def in_sorted(ids, pid):
    i = bisect.bisect_left(ids, pid)
    return i < len(ids) and ids[i] == pid


def rewrite_players(src, dst, extra):
    """the source table, streamed through zlib, with the extra records appended"""
    with open(src, "rb") as f:
        data = f.read()
    hdr, c_len, raw_len = header(data)
    z = data[16:]
    d = zlib.decompressobj()
    c = zlib.compressobj(6)
    total = raw_len + len(extra)
    with open(dst, "wb") as out:
        out.write(hdr + b"WESYS" + struct.pack("<II", 0, total))
        for i in range(0, len(z), CHUNK):
            piece = d.decompress(z[i : i + CHUNK])
            if piece:
                out.write(c.compress(piece))
        tail = d.flush()
        if tail:
            out.write(c.compress(tail))
        for i in range(0, len(extra), CHUNK):
            out.write(c.compress(extra[i : i + CHUNK]))
        out.write(c.flush())
    size = os.path.getsize(dst)
    with open(dst, "r+b") as f:
        f.seek(8)
        f.write(struct.pack("<I", size - 16))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--levels", default=",".join(LEVELS))
    ap.add_argument("--limit", type=int, default=0, help="clubs per level (0: all)")
    ap.add_argument("--seed", type=int, default=27)
    ap.add_argument("--pid-max", type=int, default=3639985)
    ap.add_argument("--report", default="")
    ap.add_argument(
        "--brands-to",
        type=int,
        default=50,
        help="Brands folder size: pack brands + generic ones",
    )
    ap.add_argument(
        "--nations-to",
        type=int,
        default=100,
        help="Classic Nations folder size, senior only",
    )
    ap.add_argument(
        "--selections-zip",
        default="",
        help="a Selections release, for the Spanish nation names",
    )
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    levels = [x.strip() for x in args.levels.split(",") if x.strip()]
    meta, clubs, players = read_release(args.zip)
    print("release %s: %s" % (meta.get("version"), meta.get("counts")), flush=True)
    by_club = {}
    for p in players:
        by_club.setdefault(p["club_id"], []).append(p)

    team_hdr, teams = (lambda d: (d[:3], bytearray(pesdb.wesys_unpack(d))))(
        open(os.path.join(args.db, "Team.bin"), "rb").read()
    )
    assign_hdr, assigns = (lambda d: (d[:3], bytearray(pesdb.wesys_unpack(d))))(
        open(os.path.join(args.db, "PlayerAssignment.bin"), "rb").read()
    )
    assign_proto = bytes(assigns[: E.A_REC])

    assigned = array.array(
        "I",
        sorted(
            {
                int.from_bytes(assigns[o + E.A_PID : o + E.A_PID + 4], "little")
                for o in range(0, len(assigns), E.A_REC)
            }
        ),
    )
    print(
        "scanning Player.bin ... (%d players have a club)" % len(assigned), flush=True
    )
    want_brands = args.brands_to if "Brands" in levels else 0
    need_free = want_brands * BRAND_SQUAD + (args.nations_to + 2) * 26 + 120
    free_pool = []
    player_hdr, player_raw, pids, templates, n_players, free_players = scan_players(
        os.path.join(args.db, "Player.bin"), assigned, need_free
    )
    free_pool = list(free_players)
    print("free players with a name: %d" % len(free_pool), flush=True)
    print("scanned", len(templates), "templates", flush=True)
    print(
        "world: %d teams, %d players, %d assignments"
        % (len(teams) // W.T_REC, n_players, len(assigns) // E.A_REC),
        flush=True,
    )
    pid_top = max(pids) if len(pids) else 0

    n_teams = len(teams) // W.T_REC
    team_ids, alts, names, abbrs = [], [], set(), set()
    for i in range(n_teams):
        o = i * W.T_REC
        team_ids.append(int.from_bytes(teams[o + W.T_ID : o + W.T_ID + 4], "little"))
        alts.append(int.from_bytes(teams[o + W.T_ALT : o + W.T_ALT + 4], "little"))
        names.add(text(teams[o + W.T_NAME : o + W.T_NAME + W.T_NAME_LEN]))
        abbrs.add(text(teams[o + W.T_ABBR : o + W.T_ABBR + W.T_ABBR_LEN]))

    # the world's own Classic Teams (pool 1, the game's Rainmakers and the like) are the
    # prototype: a world built without the provisional layer has no "... Classics" row
    proto_row = next(
        i
        for i in range(n_teams)
        if (teams[i * W.T_REC + T_POOL] >> 4) & 0x0F == POOL_CLASSIC
    )
    team_proto = bytes(teams[proto_row * W.T_REC : (proto_row + 1) * W.T_REC])

    rng = random.Random(args.seed)
    taken_ids = set(team_ids)
    next_tid = max(team_ids) + 1
    next_alt = max(alts) + 1
    next_pid = pid_top + 1

    new_teams = bytearray()
    new_players = bytearray()
    new_assigns = bytearray()
    made = []
    bad_fields = {}
    reused = 0
    spare_pool = []  # pack players a 26-man nation leaves out: real, unassigned, for Brands

    for level in levels:
        picked = [c for c in clubs if c["league"] == level]
        if args.limit:
            picked = picked[: args.limit]
        if level == "Classic Nations":
            # senior only: the pack ships each nation four times (senior, U23, U20, U17); the
            # youth ones are the game's own Sub selections and stay where they are
            seniors = [c for c in picked if not YOUTH_NAME.search(c["name"].strip())]
            defunct = [c for c in seniors if c["name"].strip() in EXCLUDE_NATIONS]
            real = seniors
            target = args.nations_to + len(defunct)
            names_by_conf = read_selections(args.selections_zip)
            plan, used = [], set()
            for c in real:
                nm = c["name"].strip()
                plan.append(dict(c, name=nm + " Classics"))
                used.add(nm)
            # the pack ships 43 senior nations (the rest are U23/U20/U17): only the shortfall
            # is filled, with free agents nobody owns, so 26 each and not 2,600
            need_more = max(0, target - len(plan))

            def take_free(n):
                if len(free_pool) < n:
                    raise SystemExit("not enough free players for the classic nations")
                squad = [pid for pid, _rec in free_pool[:n]]
                del free_pool[:n]
                return squad

            for conf in sorted(names_by_conf):
                if need_more <= 0:
                    break
                for nm, cid in names_by_conf[conf]:
                    if need_more <= 0:
                        break
                    if nm in used or nm in EXCLUDE_NATIONS or nm + " Classics" in names:
                        continue
                    plan.append(
                        {
                            "name": nm + " Classics",
                            "newlife_id": "",
                            "country": cid,
                            "league": level,
                            "free_squad": take_free(26),
                        }
                    )
                    used.add(nm)
                    need_more -= 1
            picked = plan
        if level == "Brands" and want_brands > len(picked):
            # the pack ships 7 brands; the rest are generic ones on free agents of the world,
            # so Brands fills up to 50 next to the game's own 11 classics
            need = want_brands - len(picked) - NATIVE_CLASSICS
            base_brands = len(picked)
            for name in BRANDS_FULL:
                if len(picked) >= base_brands + need:
                    break
                if name in names:
                    continue
                squad = spare_pool[:BRAND_SQUAD]
                del spare_pool[: len(squad)]
                need_free = BRAND_SQUAD - len(squad)
                if len(free_pool) < need_free:
                    raise SystemExit("not enough free players for the generic brands")
                squad += [pid for pid, _rec in free_pool[:need_free]]
                del free_pool[:need_free]
                picked.append(
                    {
                        "name": name,
                        "newlife_id": "",
                        "country": str(BRAND_COUNTRY),
                        "league": "Brands",
                        "free_squad": squad,
                    }
                )
            if level == "Brands" and PES_UNITED not in names:
                have = set(pids)
                picked.append(
                    {
                        "name": PES_UNITED,
                        "newlife_id": "",
                        "country": str(BRAND_COUNTRY),
                        "league": "Brands",
                        "free_squad": [pid for pid in PES_IDS if pid in have],
                    }
                )
        print("%-16s %3d club(s)" % (level, len(picked)), flush=True)
        for c in picked:
            while next_tid in taken_ids:
                next_tid += 1
            if next_tid > CLUB_ID_MAX:
                raise SystemExit("no team ids left up to %d" % CLUB_ID_MAX)
            tid = next_tid
            taken_ids.add(tid)
            next_tid += 1

            name = c["name"].strip()
            if name in names and level != "Classic Nations":
                # clubs get the suffix so the classic one is told from the modern one;
                # a nation keeps its own name (its folder is the one telling them apart)
                name = (name + " Classics")[: W.T_NAME_LEN - 1]
            names.add(name)
            abbr = abbr_for(name, abbrs)
            abbrs.add(abbr)

            rec = bytearray(team_proto)
            rec[W.T_ID : W.T_ID + 4] = tid.to_bytes(4, "little")
            rec[W.T_ALT : W.T_ALT + 4] = next_alt.to_bytes(4, "little")
            next_alt += 1
            rec[W.T_NAME : W.T_NAME + W.T_NAME_LEN] = name.encode("utf-8")[
                : W.T_NAME_LEN - 1
            ].ljust(W.T_NAME_LEN, b"\0")
            rec[W.T_ABBR : W.T_ABBR + W.T_ABBR_LEN] = abbr.encode("ascii")[
                : W.T_ABBR_LEN
            ].ljust(W.T_ABBR_LEN, b"\0")
            country = int(c["country"] or 0) & 0x1FF
            c0 = int.from_bytes(rec[T_COUNTRY : T_COUNTRY + 2], "little")
            rec[T_COUNTRY : T_COUNTRY + 2] = (
                (c0 & ~(0x1FF << 2)) | (country << 2)
            ).to_bytes(2, "little")
            rec[T_POOL] = (rec[T_POOL] & 0x0F) | (POOL_CLASSIC << 4)
            if level == "Classic Nations":
                rec[T_NATIONAL] |= 0x80
            else:
                rec[T_NATIONAL] &= 0x7F
            new_teams += rec

            squad = c.get("free_squad") or by_club.get(c["newlife_id"], [])
            if level == "Classic Nations":
                # a senior squad is 26; the pack ships 30, and the four left out are real
                # players nobody owns yet: Brands takes them before any free agent
                spare_pool.extend(squad[26:])
                squad = squad[:26]
            t_club = time.time()
            for i, p in enumerate(squad):
                if isinstance(p, int):
                    gid = None
                else:
                    gid = (p.get("game_id") or "").strip()
                if gid is None:
                    pid = int(p)
                    reused += 1
                else:
                    # a classic player is a record of his own: the modern one stays where it
                    # is, and no classic squad shares a player row with a FIFA club
                    pid = next_pid
                    next_pid += 1
                    if pid > args.pid_max:
                        raise SystemExit(
                            "player ids past --pid-max (%d)" % args.pid_max
                        )
                    prec = bytearray(templates[rng.randrange(len(templates))])
                    prec[E.P_ID : E.P_ID + 4] = pid.to_bytes(4, "little")
                    for f in E.FIELDS:
                        v = (p.get(f) or "").strip()
                        if not v:
                            continue
                        try:
                            E.setf(prec, f, E.parse(f, v))
                        except (ValueError, TypeError, KeyError):
                            bad_fields[f] = bad_fields.get(f, 0) + 1
                    nm = (p.get("name") or "").strip()
                    if nm:
                        prec[E.P_NAME : E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = (
                            E.name_slots(nm)
                        )
                    new_players += prec
                row = bytearray(assign_proto)
                row[E.A_PID : E.A_PID + 4] = pid.to_bytes(4, "little")
                row[E.A_TID : E.A_TID + 4] = tid.to_bytes(4, "little")
                pack = P.u32(row, E.A_PACK)
                pack = E.with_shirt(pack, i + 1)
                pack = (pack & ~E.ORDER_MASK) | ((i << E.ORDER_SHIFT) & E.ORDER_MASK)
                row[E.A_PACK : E.A_PACK + 4] = pack.to_bytes(4, "little")
                new_assigns += row

            print(
                "  %d %s (%d) %.2fs" % (tid, name, len(squad), time.time() - t_club),
                flush=True,
            )
            made.append(
                {
                    "id": tid,
                    "name": name,
                    "abbr": abbr,
                    "level": level,
                    "newlife_id": c["newlife_id"],
                    "country": c["country"],
                    "squad": len(squad),
                }
            )

    if not made:
        raise SystemExit("nothing picked")

    # the default squad belongs to PES United now: one assignment per player, no duplicates
    pes = set(PES_IDS)
    kept = bytearray()
    for o in range(0, len(assigns), E.A_REC):
        pid = int.from_bytes(assigns[o + E.A_PID : o + E.A_PID + 4], "little")
        if pid in pes:
            continue
        kept += assigns[o : o + E.A_REC]
    assigns = kept
    new_count = len(new_players) // E.P_REC
    report = {
        "release": meta.get("version"),
        "teams_made": len(made),
        "teams_rows": n_teams + len(made),
        "players_new": new_count,
        "players_reused": reused,
        "players_rows": n_players + new_count,
        "assignments_new": len(new_assigns) // E.A_REC,
        "assignments_rows": len(assigns) // E.A_REC + len(new_assigns) // E.A_REC,
        "team_ids": [made[0]["id"], made[-1]["id"]],
        "caps_needed": {
            "teams": n_teams + len(made),
            "players": n_players + new_count,
            "assignments": len(assigns) // E.A_REC + len(new_assigns) // E.A_REC,
        },
        "bad_fields": bad_fields,
        "made": made,
    }
    print(
        json.dumps(
            {k: v for k, v in report.items() if k != "made"},
            ensure_ascii=False,
            indent=1,
        ),
        flush=True,
    )
    if args.dry_run:
        return

    os.makedirs(args.out, exist_ok=True)
    teams += new_teams
    with open(os.path.join(args.out, "Team.bin"), "wb") as f:
        f.write(pesdb.wesys_pack(bytes(teams), team_hdr))
    assigns += new_assigns
    with open(os.path.join(args.out, "PlayerAssignment.bin"), "wb") as f:
        f.write(pesdb.wesys_pack(bytes(assigns), assign_hdr))
    print("player table -> streaming", flush=True)
    rewrite_players(
        os.path.join(args.db, "Player.bin"),
        os.path.join(args.out, "Player.bin"),
        bytes(new_players),
    )

    path = args.report or os.path.join(args.out, "classics-layer.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("wrote %s" % args.out, flush=True)


if __name__ == "__main__":
    main()
