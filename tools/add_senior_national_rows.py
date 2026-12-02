"""Give every FIFA continent its senior national team, and move the clubs to a menu of their own.

    python tools/add_senior_national_rows.py --world <livecpk world> [--apply] [--limit N]

For every country of groups 0-4 (UEFA, CONMEBOL, CONCACAF, AFC, CAF) the world gets a
one-team competition holding that country's senior national team.  The competition is
tier=0, clubs=1, the same shape as the OFC national rows of group 6.  The new slot gets a
synthetic country id of its own (so the country has exactly one row in the continent and
fl26confgroups can show it directly) with the real flag and the Spanish/English name.

The club leagues and cups that were in groups 0-5 move to group 13, "Clubes"; the OFC
national rows of group 6 stay where they are.  Groups 0-4 therefore list only senior
national teams, and the clubs are reachable from the new top-level row.
"""

import argparse
import os
import re
import shutil
import struct
import sys
import time
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import mkleague as M
import pesdb

REC, NAME, FLAG, CTY = 1532, 0x170, 0x53, 0x46
YOUTH = re.compile(r"Sub-?(1[579]|2[03])|U1[579]|U2[03]|Women|Femen|Classics", re.I)
GROUP_CONF = {0: 2, 1: 4, 2: 6, 3: 3, 4: 5}  # DLL group -> Country.bin confederation
GROUP_NAME = {0: "UEFA", 1: "CONMEBOL", 2: "CONCACAF", 3: "AFC", 4: "CAF"}
CLUB_GROUP = 13
REGION = 222
CID_START, REG_START = 3001, 10001
FID_START = 468
SLOT_FLOOR = 362
VARS = (
    ("_l", 256),
    ("_ll", 512),
    ("_b_l", 256),
    ("_b_ll", 512),
    ("_w_l", 256),
    ("_w_ll", 512),
)


def cstr(b):
    return b.split(b"\0", 1)[0].decode("utf-8", "replace").strip()


def norm(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).casefold().strip()


def pairs(value):
    return [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", value or "")]


def getp(conf, key):
    m = re.search(r"\b%s=([^ ]*)" % key, conf)
    return m.group(1) if m else ""


def setp(conf, key, ps):
    value = ",".join("%d:%d" % p for p in sorted(set(ps)))
    m = re.search(r"\b%s=([^ ]*)" % key, conf)
    if not m:
        return conf + " " + key + "=" + value
    return conf[: m.start(1)] + value + conf[m.end(1) :]


def square(path, size):
    from PIL import Image

    img = Image.open(path).convert("RGBA")
    img.thumbnail((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, ((size - img.width) // 2, (size - img.height) // 2), img)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-art", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()

    world = os.path.abspath(a.world)
    wf = os.path.join(world, "fl26world.txt")
    db = os.path.join(world, "common", "etc", "pesdb")
    flagdir = os.path.join(world, "common", "render", "symbol", "flag")
    embdir = os.path.join(world, "common", "render", "symbol", "emblemLc")
    modworld = os.path.join(
        os.path.dirname(os.path.dirname(world)), "modules", "fl26world.txt"
    )

    text = open(wf, encoding="utf-8-sig", newline="").read()
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[ci]
    slots = pairs(getp(conf, "slots"))
    countries = pairs(getp(conf, "countries"))
    ni = next((i for i, l in enumerate(lines) if l.startswith("confnames ")), None)
    cnames = {}
    if ni is not None:
        for part in lines[ni].split(" ", 1)[1].split("|"):
            if ":" in part:
                k, v = part.split(":", 1)
                if k.strip().isdigit():
                    cnames[int(k)] = v.strip()
    league_slots = set()
    for l in lines:
        if l.startswith("league "):
            m = re.search(r"\bslot=(\d+)", l)
            if m:
                league_slots.add(int(m.group(1)))
    taken_slots = {s for s, _ in slots} | league_slots
    free_slots = [s for s in range(SLOT_FLOOR, 2048) if s not in taken_slots]

    team_raw = pesdb.wesys_unpack(open(os.path.join(db, "Team.bin"), "rb").read())
    by_fid = {}
    for o in range(0, len(team_raw), REC):
        tid = struct.unpack_from("<I", team_raw, o + 8)[0]
        name = cstr(team_raw[o + NAME : o + NAME + 70])
        nat = bool(team_raw[o + FLAG] & 0x80)
        fid = (int.from_bytes(team_raw[o + CTY : o + CTY + 2], "little") >> 2) & 0x1FF
        if nat:
            by_fid.setdefault(fid, []).append((tid, name))

    targets = []
    for g in range(5):
        fids = sorted(
            {c for s, c in countries if any(ss == s and gg == g for ss, gg in slots)}
        )
        for fid in fids:
            if (
                g == 0 and fid == 250
            ):  # Monaco is not a UEFA member; it stays in No-FIFA
                continue
            es, en = (cnames.get(fid, "").split("/", 1) + [""])[:2]
            cands = [(t, n) for t, n in by_fid.get(fid, []) if not YOUTH.search(n)]
            if not cands:
                print("SKIP no senior team: %d %s" % (fid, es))
                continue
            exact = [(t, n) for t, n in cands if norm(n) in (norm(es), norm(en))]
            pool = exact or cands
            pool.sort(key=lambda x: (len(x[1]), x[0]))
            tid, tname = pool[0]
            targets.append(
                dict(
                    group=g,
                    fid=fid,
                    tid=tid,
                    team=tname,
                    es=es or tname,
                    en=en or es or tname,
                )
            )

    targets.sort(key=lambda t: (t["group"], norm(t["es"])))
    if a.limit:
        targets = targets[: a.limit]
    need = len(targets)
    print(
        "targets: %d, free slots >= %d: %d, free slots total: %d"
        % (need, SLOT_FLOOR, len(free_slots), len(free_slots))
    )
    if need > len(free_slots):
        raise SystemExit(
            "not enough free slots: need %d, have %d" % (need, len(free_slots))
        )
    for t in targets if a.report else targets[:8]:
        print(
            "  %-10s %-28s fid %3d tid %6d -> %s"
            % (GROUP_NAME[t["group"]], t["es"], t["fid"], t["tid"], t["team"])
        )
    if not a.apply:
        print("dry run: no file written")
        return

    comp = bytearray(M.load(db, "Competition.bin"))
    regs = bytearray(M.load(db, "CompetitionRegulation.bin"))
    ents = bytearray(M.load(db, "CompetitionEntry.bin"))
    M.CID_WIDE = True
    taken_cids = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    taken_regs = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), M.REG)
    }
    cid = CID_START
    rid = REG_START
    fid = FID_START
    used_fids = set(cnames) | {c for _, c in countries}
    new_slots, new_countries, new_names, league_lines, crests = [], [], {}, [], []

    for i, t in enumerate(targets):
        while cid in taken_cids:
            cid += 1
        while rid in taken_regs:
            rid += 1
        while fid in used_fids:
            fid += 1
        slot = free_slots[i]
        M.add_league(
            comp,
            regs,
            ents,
            cid,
            rid,
            M.enc_region(REGION),
            t["es"],
            "FL_SR%03d" % i,
            [t["tid"]],
            tier=1,
            quiet=True,
        )
        league_lines.append(
            "league %d cid=%d region=%d country=%d conf=%d slot=%d tier=0 promote=0 "
            "demote=0 clubs=1 legs=1 kickoff=166 name=%s"
            % (rid, cid, REGION, fid, GROUP_CONF[t["group"]], slot, t["es"])
        )
        new_slots.append((slot, t["group"]))
        new_countries.append((slot, fid))
        new_names[fid] = t["es"] + "/" + t["en"]
        crests.append((t["tid"], cid))
        t["cid"], t["slot"], t["new_fid"] = cid, slot, fid
        taken_cids.add(cid)
        taken_regs.add(rid)
        used_fids.add(fid)
        cid += 1
        rid += 1
        fid += 1

    moved = [(s, CLUB_GROUP if 0 <= g <= 5 else g) for s, g in slots]
    conf = setp(conf, "slots", moved + new_slots)
    conf = setp(conf, "countries", countries + new_countries)
    lines[ci] = conf
    if ni is None:
        lines.append(
            "confnames "
            + "|".join("%d:%s" % (k, v) for k, v in sorted(new_names.items()))
        )
    else:
        old = lines[ni].split(" ", 1)[1].rstrip("|")
        parts = [p for p in old.split("|") if p]
        parts += ["%d:%s" % (k, v) for k, v in sorted(new_names.items())]
        lines[ni] = "confnames " + "|".join(parts)
    lines.extend(league_lines)

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(world), "senior-rows-" + stamp)
    os.makedirs(backup, exist_ok=True)
    shutil.copy2(wf, os.path.join(backup, "fl26world.txt"))
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(os.path.join(db, n), os.path.join(backup, n))
    open(wf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    for n, blob in (
        ("Competition.bin", comp),
        ("CompetitionRegulation.bin", regs),
        ("CompetitionEntry.bin", ents),
    ):
        open(os.path.join(db, n), "wb").write(pesdb.wesys_pack(bytes(blob)))
    if os.path.isdir(os.path.dirname(modworld)):
        shutil.copy2(wf, modworld)

    if not a.no_art:
        made = 0
        for t in targets:
            src = os.path.join(flagdir, "flag_%03d" % t["fid"])
            if os.path.isfile(src + ".png"):
                for suffix in ("", "_l", "_ll"):
                    s = src + suffix + ".png"
                    d = os.path.join(
                        flagdir, "flag_%03d%s.png" % (t["new_fid"], suffix)
                    )
                    if os.path.isfile(s) and not os.path.isfile(d):
                        shutil.copy2(s, d)
                made += 1
        print("flags copied: %d" % made)
        made = 0
        for tid, cid in crests:
            base = os.path.join(flagdir, "e_%06d_r" % tid)
            if not os.path.isfile(base + ".png"):
                continue
            for suffix, size in VARS:
                s = base + ("_ll.png" if size == 512 else "_l.png")
                if not os.path.isfile(s):
                    s = base + ".png"
                d = os.path.join(embdir, "emb_%04d%s.png" % (cid, suffix))
                if os.path.isfile(s) and not os.path.isfile(d):
                    square(s, size).save(d)
            made += 1
        print("emblems written: %d" % made)

    print(
        "written: %d senior rows, %d club slots moved to group %d"
        % (len(targets), sum(1 for s, g in slots if 0 <= g <= 5), CLUB_GROUP)
    )
    print("backup:", backup)
    for t in targets:
        print(
            "  %-10s %-28s fid %3d -> %3d cid %4d slot %4d tid %6d"
            % (
                GROUP_NAME[t["group"]],
                t["es"],
                t["fid"],
                t["new_fid"],
                t["cid"],
                t["slot"],
                t["tid"],
            )
        )


if __name__ == "__main__":
    main()
