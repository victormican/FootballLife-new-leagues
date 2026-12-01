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
GIGA = os.environ.get("FL26_GIGA_ZIP") or r"D:\GigaPack-1.0.zip"
GAME = os.environ.get("FL26_CAPS_GAME") or r"D:\SP Football Life 2027 - pruebas"
GIGA_TEAM = os.environ.get("FL26_GIGA_TEAM") or os.path.join(
    GAME,
    "ModStudio-staging",
    "GigaPack-1.0",
    "SiderAddons",
    "livecpk",
    "_FL26Megapack",
    "common",
    "etc",
    "pesdb",
    "Team.bin",
)
T_ABBR, T_ABBR_LEN = 0x372, 3
TEAM_LANGUAGE_COUNTRY = {
    0x09E: 148,
    0x170: 288,
    0x1B6: 358,
    0x1FC: 428,
    0x242: 498,
    0x2CE: 568,
    0x32C: 638,
    0x37C: 568,
    0x44E: 218,
    0x5B6: 288,
}

# The base game spells a handful of countries the old way; GigaPack carries the
# real names and the three-letter codes.  GigaPack is the authority for a name it
# has, so a national team is created with the name the game already knows.
NAME_FIX = {
    43: "Timor-Leste",
    52: "Central African Republic",
    66: "Guinea-Bissau",
    82: "São Tomé and Príncipe",
    132: "Saint Vincent and the Grenadines",
    134: "Turks and Caicos Islands",
    137: "United States Virgin Islands",
    177: "Sápmi",
}
# Two GigaPack names keep the real spelling: it missed the cedilla and capitalised
# the French particle.  Its three-letter codes are kept.
GIGA_NAME_FIX = {56: "Côte d'Ivoire", 140: "Curaçao"}
# Names the game/GigaPack still spell the old way.  These are applied last, so a
# national team is shown under its current name everywhere (Team.bin, Country.bin
# and the Select Team country rows), while its three-letter code is untouched.
MODERN_NAMES = {
    7: "China PR",
    11: "IR Iran",
    15: "Korea DPR",
    16: "Korea Republic",
    55: "DR Congo",
    98: "Congo",
    135: "USA",
    190: "Türkiye",
    202: "Czechia",
    214: "Republic of Ireland",
}
LEGACY_NAMES = {
    "China",
    "Congo DR",
    "Czech Republic",
    "Iran",
    "Ireland",
    "North Korea",
    "South Korea",
    "Turkey",
    "United States",
}
SMALL = {
    "de",
    "del",
    "la",
    "las",
    "los",
    "el",
    "y",
    "e",
    "da",
    "do",
    "dos",
    "das",
    "van",
    "von",
    "der",
    "di",
    "du",
    "of",
    "and",
    "the",
}


def title_case(text):
    words = text.lower().split()
    out = []
    for i, word in enumerate(words):
        if i and word in SMALL:
            out.append(word)
        else:
            out.append("-".join(p[:1].upper() + p[1:] for p in word.split("-")))
    return " ".join(out)


_giga_cache = None


def giga_teams():
    """{flag id: (name, three-letter code)} for every GigaPack national team."""
    global _giga_cache
    if _giga_cache is not None:
        return _giga_cache
    import pesdb

    out = {}
    raw = None
    if os.path.isfile(GIGA_TEAM):
        raw = pesdb.wesys_unpack(open(GIGA_TEAM, "rb").read())
    elif os.path.isfile(GIGA):
        import zipfile

        rel = "SiderAddons/livecpk/_FL26Megapack/common/etc/pesdb/Team.bin"
        with zipfile.ZipFile(GIGA) as z:
            if rel in z.namelist():
                raw = pesdb.wesys_unpack(z.read(rel))
    if raw is not None:
        import playeredit as E

        for o in range(0, len(raw), E.T_REC):
            if not raw[o + 0x53] & 0x80:
                continue
            fid = (int.from_bytes(raw[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
            name = (
                raw[o + E.T_NAME : o + E.T_NAME + 70]
                .split(b"\0")[0]
                .decode("utf-8", "replace")
                .strip()
            )
            abbr = raw[o + T_ABBR : o + T_ABBR + T_ABBR_LEN].decode("ascii", "replace")
            if name:
                out[fid] = (name, abbr if abbr.isalpha() and len(abbr) == 3 else "")
    _giga_cache = out
    return out


def canonical_names(base=BASE):
    """One name per flag id, used by Team.bin, Country.bin and confnames alike."""
    import add_national_groups as NG
    import leaguebuilder as B

    names = {fid: name for name, fid in B.country_ids(base)}
    for name, fid, _group in NG.NATIONS:
        names[fid] = title_case(name)
    for fid, name in NAME_FIX.items():
        names[fid] = name
    for fid, (name, _abbr) in giga_teams().items():
        names[fid] = name
    for fid, name in GIGA_NAME_FIX.items():
        names[fid] = name
    for fid, name in MODERN_NAMES.items():
        names[fid] = name
    names[247] = "Aymara"
    names[260] = "Chagos Islands"
    return names


def _fit(text, limit):
    import pesdb

    b = pesdb.game_text(text).encode("utf-8")[: limit - 1]
    return b.decode("utf-8", "ignore").encode("utf-8").ljust(limit, b"\0")


def _abbr(fid, name, current):
    import unicodedata

    giga = giga_teams().get(fid)
    if giga and giga[1]:
        return giga[1].upper()
    if len(current) == 3 and current.isascii() and current.isalpha():
        return current.upper()
    plain = "".join(
        c
        for c in unicodedata.normalize("NFKD", name.upper())
        if not unicodedata.combining(c) and c.isascii() and c.isalpha()
    )
    return (plain + "XXX")[:3]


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


def localized_team_sources(base=BASE):
    import pesdb
    import playeredit as E

    with open(os.path.join(base, "Team.bin"), "rb") as f:
        raw = pesdb.wesys_unpack(f.read())
    teams = {}
    for o in range(0, len(raw), E.T_REC):
        if raw[o + 0x53] & 0x80:
            fid = (int.from_bytes(raw[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
            teams.setdefault(fid, raw[o : o + E.T_REC])
    with open(os.path.join(base, "Country.bin"), "rb") as f:
        raw = pesdb.wesys_unpack(f.read())
    countries = {}
    for o in range(0, len(raw), 1420):
        fid = (int.from_bytes(raw[o : o + 4], "little") >> 10) & 0x1FF
        if pesdb.cstr(raw[o + 288 : o + 358]).strip().lower() != "others":
            countries[fid] = raw[o : o + 1420]
    return teams, countries


def install_names(world, base=BASE, log=print):
    """Make Team.bin, Country.bin and confnames spell every nation the same way."""
    import add_national_groups as NG
    import pesdb
    import playeredit as E

    names = canonical_names(base)
    source_teams, source_countries = localized_team_sources(base)
    path, team, rows = national_rows(world)
    changed = 0
    abbr_by_fid = {}
    for o, fid, tid in rows:
        nm = names.get(fid)
        if not nm:
            continue
        current = team[o + T_ABBR : o + T_ABBR + T_ABBR_LEN].decode("ascii", "replace")
        abbr = _abbr(fid, nm, current)
        abbr_by_fid[fid] = abbr
        original = source_teams.get(fid)
        if original is not None:
            team[o + 0x9E : o + E.T_REC] = original[0x9E:]
        else:
            team[o + 0x9E : o + E.T_REC] = bytes(E.T_REC - 0x9E)
            country = source_countries.get(fid)
            for off, country_off in TEAM_LANGUAGE_COUNTRY.items():
                translated = (
                    pesdb.cstr(country[country_off : country_off + 70])
                    if country is not None
                    else ""
                )
                label = title_case(translated) if translated.isupper() else translated
                team[o + off : o + off + 70] = _fit(label or nm, 70)
        team[o + E.T_NAME : o + E.T_NAME + 70] = _fit(nm, 70)
        team[o + 0x5B6 : o + 0x5FC] = _fit(nm, 70)
        team[o + T_ABBR : o + T_ABBR + T_ABBR_LEN] = abbr.encode("ascii")
        team[o + T_ABBR + T_ABBR_LEN] = 0
        changed += 1
    with open(path, "wb") as f:
        f.write(pesdb.wesys_pack(bytes(team)))

    cpath = os.path.join(_db(world), "Country.bin")
    with open(cpath, "rb") as f:
        cty = bytearray(pesdb.wesys_unpack(f.read()))
    import mkflags

    en_slot = mkflags.COUNTRY_EN
    code_slot = list(mkflags.COUNTRY_NAMES)[8]  # the three-letter tag column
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
        cty[o + en_slot : o + en_slot + 70] = _fit(nm, 70)
        code = abbr_by_fid.get(fid) or _abbr(fid, nm, "")
        cty[o + code_slot : o + code_slot + 70] = _fit(code, 70)
    with open(cpath, "wb") as f:
        f.write(pesdb.wesys_pack(bytes(cty)))

    world_file = os.path.join(world, "fl26world.txt")
    with open(world_file, "rb") as f:
        ending = "\r\n" if b"\r\n" in f.read(4096) else "\n"
    with open(world_file, "r", encoding="utf-8-sig", newline="") as f:
        lines = f.read().splitlines()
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
    with open(world_file, "w", encoding="utf-8", newline="") as f:
        f.write(ending.join(lines) + ending)
    log(
        "national names: %d teams, %d country rows aligned"
        % (changed, len(cty) // 1420)
    )
    return changed


def install_levels(world, plan_path=PLAN, base=BASE, log=print):
    """Group divided competitions while keeping single leagues at the country root."""
    import json

    import competition_folders

    plan = json.load(open(plan_path, encoding="utf-8"))
    added, reused = competition_folders.apply(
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
