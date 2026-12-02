"""Replace the placeholder flags of the new national teams with real ones.

    python fix_selection_flags.py --world <world> [--apply]

Sources: the game's own sider/flags for the CONIFA ids 255-260, Wikipedia page images
for the regional/No-FIFA teams, Wikimedia Commons Special:FilePath for the entities
without a Wikipedia flag page.  It also writes the team emblem e_<team id>_r*.png, which
is what a one-team Select Team row draws.

Norfolk Island moves from flag 298 (Chinese Taipei) to 313, and flag 298 is restored
from sider/flags/flag_298.png.
"""

import argparse
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkcountryflag as CF
import pesdb

UA = {"User-Agent": "FL27-share/1.0 (world flag repair)"}
WIKI = "https://en.wikipedia.org/w/api.php?action=query&prop=pageimages&format=json&pithumbsize=960&redirects=1&titles="
COMMONS = "https://commons.wikimedia.org/wiki/Special:FilePath/%s?width=960"

SOURCES = {
    255: ("file", "sider/flags/flag_255.png"),
    256: ("file", "sider/flags/flag_256.png"),
    257: ("file", "sider/flags/flag_257.png"),
    258: ("file", "sider/flags/flag_258.png"),
    259: ("file", "sider/flags/flag_259.png"),
    260: ("file", "sider/flags/flag_260.png"),
    261: ("commons", "Flag_of_Andalucía.svg"),
    262: ("commons", "Flag_of_Asturias.svg"),
    263: ("commons", "Flag_of_Cantabria_(Official).svg"),
    264: ("commons", "Flag_of_the_Canary_Islands_(simple).svg"),
    265: ("commons", "Flag_of_the_Balearic_Islands.svg"),
    266: ("commons", "Flag_of_Aragon.svg"),
    267: ("commons", "Bandera_de_Navarra.svg"),
    268: ("commons", "Flag_of_the_Valencian_Community_(2x3).svg"),
    269: ("commons", "Flag_of_the_Region_of_Murcia.svg"),
    270: ("commons", "Flag_of_Extremadura,_Spain.svg"),
    271: ("commons", "Flag_of_Castile_and_León.svg"),
    272: ("commons", "Flag_of_Castile-La_Mancha.svg"),
    273: ("commons", "Flag_of_La_Rioja_(with_coat_of_arms).svg"),
    274: ("commons", "Flag_of_the_Community_of_Madrid.svg"),
    275: ("commons", "Flag_of_Szekely_Land.svg"),
    276: ("commons", "Flag_of_Transcarpathian_Oblast.svg"),
    277: ("commons", "Flag_of_Western_Armenia.svg"),
    278: ("commons", "Flag_of_the_County_of_Nice.svg"),
    279: ("commons", "Flag_of_Raetia.svg"),
    280: ("commons", "Flamuri i Republikës së Çamërisë.png"),
    281: ("commons", "Flag_of_the_Donetsk_People's_Republic.svg"),
    282: ("commons", "Flag_of_the_Luhansk_People's_Republic.svg"),
    283: ("commons", "Flag_of_Vojvodina.svg"),
    284: ("commons", "Flag_of_Felvidék_(2015_proposal).svg"),
    285: ("commons", "Flagge_Franken.svg"),
    286: ("commons", "Banner_of_Arms_of_Scania.svg"),
    287: ("commons", "Bandiera_Elba.svg"),
    289: ("commons", "Flag_of_Canton_of_Ticino.svg"),
    290: ("flagcdn", "mp"),
    291: ("flagcdn", "ki"),
    292: ("flagcdn", "tv"),
    293: ("flagcdn", "pw"),
    294: ("flagcdn", "fm"),
    295: ("flagcdn", "mh"),
    296: ("flagcdn", "nr"),
    297: ("flagcdn", "tk"),
    298: ("file", "sider/flags/flag_298.png"),
    299: ("commons", "Flag_of_Bougainville.svg"),
    300: ("flagcdn", "va"),
    301: ("flagcdn", "ax"),
    302: ("commons", "Flag_of_France.svg"),
    305: ("commons", "Flag_of_the_Falkland_Islands.svg"),
    306: ("commons", "Flag_of_Zanzibar.svg"),
    313: ("flagcdn", "nf"),
}

SELECTION_IDS = (
    set(range(80641, 80682))
    | set(range(80586, 80641))
    | set(range(6120, 6130))
    | {6132}
)


def download(url, dest):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    if not data.startswith(b"\x89PNG") and not data.startswith(b"\xff\xd8"):
        raise ValueError("not an image: %s" % url)
    open(dest, "wb").write(data)


def wiki_image(title, cache):
    q = urllib.parse.quote(title)
    req = urllib.request.Request(WIKI + q, headers=UA)
    data = json.load(urllib.request.urlopen(req, timeout=30))
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        thumb = page.get("thumbnail") or {}
        if thumb.get("source"):
            return thumb["source"]
    raise ValueError("no image for %s" % title)


def source_image(kind, value, cache):
    if kind == "file":
        path = (
            value
            if os.path.isabs(value)
            else os.path.join(os.path.dirname(HERE), value)
        )
        if not os.path.exists(path):
            raise FileNotFoundError(path)
        return path
    dest = os.path.join(cache, "%s.png" % re.sub(r"[^A-Za-z0-9]+", "_", value)[:80])
    if not os.path.exists(dest):
        if kind == "wiki":
            url = wiki_image(value, cache)
        elif kind == "flagcdn":
            url = "https://flagcdn.com/w640/%s.png" % value
        else:
            url = COMMONS % urllib.parse.quote(value)
        download(url, dest)
    return dest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = args.world
    db = os.path.join(world, "common", "etc", "pesdb")
    wf = os.path.join(world, "fl26world.txt")
    cache = os.path.join(os.path.dirname(HERE), "out", "flag-cache")
    os.makedirs(cache, exist_ok=True)
    ok, failed = {}, {}
    for fid, (kind, value) in sorted(SOURCES.items()):
        try:
            src = source_image(kind, value, cache)
            ok[fid] = src
            print("OK  %3d %s" % (fid, value))
        except Exception as e:
            failed[fid] = "%s: %s" % (value, e)
            print("NO  %3d %s (%s)" % (fid, value, e))
    if not args.apply:
        print("dry run: %d flag(s) ready, %d failed" % (len(ok), len(failed)))
        return
    if failed:
        print("missing flags are left as they are:", sorted(failed))
    # Norfolk: 298 -> 313 in Team.bin and in the slot 961 country mapping
    team_data = open(os.path.join(db, "Team.bin"), "rb").read()
    team = bytearray(pesdb.wesys_unpack(team_data))
    norfolk = 80678
    for o in range(0, len(team), 1532):
        if struct.unpack_from("<I", team, o + 8)[0] == norfolk:
            old = (int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF
            v = int.from_bytes(team[o + 0x46 : o + 0x48], "little")
            v = (v & ~(0x1FF << 2)) | (313 << 2)
            team[o + 0x46 : o + 0x48] = v.to_bytes(2, "little")
            print("Norfolk team flag %d -> 313" % old)
            break
    text = open(wf, encoding="utf-8-sig", newline="").read().replace("\r\n", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    conf_i = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[conf_i]
    m = re.search(r"\bcountries=([^ ]*)", conf)
    pairs = (
        [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", m.group(1))]
        if m
        else []
    )
    pairs = [(s, 313 if (s == 961 and c == 298) else c) for s, c in pairs]
    if m:
        conf = (
            conf[: m.start(1)]
            + ",".join("%d:%d" % p for p in sorted(pairs))
            + conf[m.end(1) :]
        )
    lines[conf_i] = conf
    cm = next((i for i, l in enumerate(lines) if l.startswith("confnames ")), None)
    if cm is not None:
        have = {}
        for part in lines[cm][len("confnames ") :].split("|"):
            if ":" in part:
                k, v = part.split(":", 1)
                if k.strip().isdigit():
                    have[int(k)] = v
        have[313] = "Islas Norfolk/Norfolk Island"
        lines[cm] = "confnames " + "|".join(
            "%d:%s" % (k, have[k]) for k in sorted(have)
        )
    # write flags and team emblems
    written = 0
    for fid, src in sorted(ok.items()):
        CF.write_flag(src, world, fid)
        written += 1
        for tid in SELECTION_IDS:
            for o in range(0, len(team), 1532):
                if struct.unpack_from("<I", team, o + 8)[0] != tid:
                    continue
                flag = (
                    int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2
                ) & 0x1FF
                if flag == fid:
                    try:
                        CF.write_emblem(src, world, tid)
                    except Exception as e:
                        print("emblem %d: %s" % (tid, e))
                break
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(world), "flags-fix-" + stamp)
    os.makedirs(backup, exist_ok=True)
    shutil.copy2(os.path.join(db, "Team.bin"), os.path.join(backup, "Team.bin"))
    shutil.copy2(wf, os.path.join(backup, "fl26world.txt"))
    open(os.path.join(db, "Team.bin"), "wb").write(
        pesdb.wesys_pack(bytes(team), team_data[:3])
    )
    open(wf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    shutil.copy2(
        wf,
        os.path.join(
            os.path.dirname(os.path.dirname(world)), "modules", "fl26world.txt"
        ),
    )
    print("flags written", written, "backup", backup)


if __name__ == "__main__":
    main()
