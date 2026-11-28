"""Complete flags, emblems, country names and LEVEL folders of the built world.

Idempotent repair pass for the combined world.  The 70 nations that did not ship
with a squad are cloned by build_world_combined.add_missing_nations(); this module
gives every national team its real flag (the game's dt15*.cpk is the source), its
Select Team emblem, the same name in Team.bin, Country.bin and `confnames`, and
files every divided league under a `LEVEL n` folder.  Nothing is deleted.

    python tools/fix_national_teams.py <world root> [<plan.json>]
"""

import glob
import os
import re
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "sider", "flags")
BASE = os.path.join(ROOT, "out", "conmebol-base")
PLAN = os.path.join(ROOT, "out", "world-combined", "leaguebuilder-plan.json")


def canonical_names(base=BASE):
    """One name per flag id, used by Team.bin, Country.bin and confnames alike."""
    import add_national_groups as NG
    import leaguebuilder as B

    names = {fid: name for name, fid in B.country_ids(base)}
    for name, fid, _group in NG.NATIONS:
        names[fid] = name.title()
    names[247] = "Aymara"
    names[260] = "Chagos Islands"
    return names


def _db(world):
    return os.path.join(world, "common", "etc", "pesdb")


def national_rows(world):
    import pesdb
    import playeredit as E

    path = os.path.join(_db(world), "Team.bin")
    team = bytearray(pesdb.wesys_unpack(open(path, "rb").read()))
    rows = []
    for o in range(0, len(team), E.T_REC):
        if not team[o + 0x53] & 0x80:
            continue
        fid = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
        tid = int.from_bytes(team[o + E.T_ID : o + E.T_ID + 4], "little")
        rows.append((o, fid, tid))
    return path, team, rows


def install_flags(world, log=print):
    """Write the flag and the Select Team emblem of every national team that lacks one."""
    import add_national_groups as NG
    import cpkread
    import mkcountryflag as CF

    _path, _team, rows = national_rows(world)
    tids = {}
    for _o, fid, tid in rows:
        tids.setdefault(fid, []).append(tid)
    flagdir = os.path.join(world, *CF.FLAGS.split("/"))
    os.makedirs(flagdir, exist_ok=True)
    have = set(os.listdir(flagdir))
    missing = [
        fid for fid in tids if not any(f.startswith("flag_%03d" % fid) for f in have)
    ]
    sources = {}
    for fid in missing:
        local = os.path.join(SOURCE, "flag_%03d.png" % fid)
        if os.path.isfile(local):
            sources[fid] = (local, False)
    if len(sources) < len(missing):
        pending = [fid for fid in missing if fid not in sources]
        cpks = sorted(glob.glob(os.path.join(NG.GAME, "download", "dt15*.cpk")))
        cpks += sorted(glob.glob(os.path.join(NG.GAME, "Data", "dt15*.cpk")))
        for cpk in cpks:
            if not pending:
                break
            with tempfile.TemporaryDirectory(prefix="fl26natflag") as tmp:
                rels = ["%s/flag_%03d_l.png" % (CF.FLAGS, fid) for fid in pending]
                try:
                    cpkread.extract(cpk, tmp, rels)
                except (OSError, ValueError, KeyError, IndexError):
                    continue
                still = []
                for fid, rel in zip(pending, rels):
                    path = os.path.join(tmp, *rel.split("/"))
                    if not os.path.isfile(path):
                        still.append(fid)
                        continue
                    cached = os.path.join(SOURCE, "flag_%03d.png" % fid)
                    CF.load_source(path, True).convert("RGB").save(cached)
                    sources[fid] = (cached, False)
                pending = still
    written = 0
    for fid, (path, is_framed) in sources.items():
        CF.write_pngs(CF.load_source(path, is_framed), world, "flag_%03d" % fid)
        for tid in tids[fid]:
            CF.write_emblem(path, world, tid, is_framed)
            written += 1
    for fid, team_ids in tids.items():
        flag = os.path.join(flagdir, "flag_%03d.png" % fid)
        if not os.path.isfile(flag):
            continue
        for tid in team_ids:
            if not os.path.isfile(os.path.join(flagdir, "e_%06d_r.png" % tid)):
                CF.write_emblem(flag, world, tid)
                written += 1
    log(
        "national flags: %d missing flags, %d emblems written" % (len(missing), written)
    )
    return written


def install_names(world, base=BASE, log=print):
    """Make Team.bin, Country.bin and confnames spell every nation the same way."""
    import add_national_groups as NG
    import pesdb
    import playeredit as E

    names = canonical_names(base)
    path, team, rows = national_rows(world)
    changed = 0
    for o, fid, _tid in rows:
        nm = names.get(fid)
        if not nm:
            continue
        b = pesdb.game_text(nm).encode("utf-8")[:69]
        for s in range((E.T_REC - E.T_NAME) // 70):
            off = o + E.T_NAME + s * 70
            team[off : off + 70] = b + bytes(70 - len(b))
        changed += 1
    open(path, "wb").write(pesdb.wesys_pack(bytes(team)))

    cpath = os.path.join(_db(world), "Country.bin")
    cty = bytearray(pesdb.wesys_unpack(open(cpath, "rb").read()))
    for o in range(0, len(cty), 1420):
        fid = (int.from_bytes(cty[o : o + 4], "little") >> 10) & 0x1FF
        current = next(
            (
                cty[o + off : o + off + 70].split(b"\0")[0].decode("utf-8", "replace")
                for off in NG.C_NAMES
                if cty[o + off : o + off + 70].strip(b"\0")
            ),
            "",
        )
        if current.upper() == "AYMARA":
            fid = 247  # the recycled row belongs to AYMARA's own flag id
            cty[o : o + 4] = (
                (int.from_bytes(cty[o : o + 4], "little") & ~(0x1FF << 10))
                | (fid << 10)
            ).to_bytes(4, "little")
        nm = names.get(fid)
        if not nm:
            continue
        b = pesdb.game_text(nm).encode("utf-8")[:69]
        for off in NG.C_NAMES:
            cty[o + off : o + off + 70] = b + bytes(70 - len(b))
    open(cpath, "wb").write(pesdb.wesys_pack(bytes(cty)))

    world_file = os.path.join(world, "fl26world.txt")
    ending = "\r\n" if b"\r\n" in open(world_file, "rb").read(4096) else "\n"
    lines = open(world_file, "r", encoding="utf-8-sig", newline="").read().splitlines()
    for i, line in enumerate(lines):
        if not line.startswith("confnames "):
            continue
        parts = []
        for part in line[len("confnames ") :].split("|"):
            if ":" not in part:
                continue
            sid, old = part.split(":", 1)
            parts.append("%s:%s" % (sid, names.get(int(sid), old).replace("|", "/")))
        lines[i] = "confnames " + "|".join(parts)
        break
    open(world_file, "w", encoding="utf-8", newline="").write(
        ending.join(lines) + ending
    )
    log(
        "national names: %d teams, %d country rows aligned"
        % (changed, len(cty) // 1420)
    )
    return changed


def install_levels(world, plan_path=PLAN, base=BASE, log=print):
    """File every divided league of the plan under its country's `LEVEL n` folder."""
    import json

    import level_folders

    plan = json.load(open(plan_path, encoding="utf-8"))
    added, reused = level_folders.apply(
        plan, os.path.join(world, "fl26world.txt"), log=log, base=base
    )
    return added, reused


def apply(world, plan_path=PLAN, base=BASE, log=print):
    install_flags(world, log=log)
    install_names(world, base=base, log=log)
    install_levels(world, plan_path=plan_path, base=base, log=log)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    apply(
        os.path.abspath(sys.argv[1]),
        sys.argv[2] if len(sys.argv) > 2 else PLAN,
    )
