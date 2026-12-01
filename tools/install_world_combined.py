"""Install the GigaPack-combined world into the FL27 test copy.

Only D:\\SP Football Life 2027 - pruebas is touched.  The old world and sider.ini are
kept as restore points; the game's other roots (faces, etc.) are left alone.
"""

import glob
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as B

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GAME = os.environ.get("FL26_CAPS_GAME") or r"D:\SP Football Life 2027 - pruebas"
WORLD = "_FL26SouthAmerica"
STAGE = os.environ.get("FL26_WORLD_OUT") or os.path.join(ROOT, "out", "world-combined")
SRC = os.path.join(STAGE, "SiderAddons", "livecpk", WORLD)
MODULES = os.path.join(STAGE, "SiderAddons", "modules")
PACK = os.path.join(ROOT, "out", "lbpack-south-america")
GIGA_ZIP = os.environ.get("FL26_GIGA_ZIP") or r"D:\GigaPack-1.0.zip"

WIDE_LUA = {
    "fl26comptab.wide.lua": "fl26comptab.lua",
    "fl26editlist.wide.lua": "fl26editlist.lua",
    "fl26catlist.wide.lua": "fl26catlist.lua",
    "fl26slots250.wide.fl27.lua": "fl26slots250.lua",
    "fl26rank.lua": "fl26rank.lua",
}
WIDE_DLL = ("fl26join.wide.dll", "fl26swiss.wide.dll", "fl26match.wide.dll")
SWISS_LUA = os.path.join(ROOT, "sider", "experimental", "fl26swiss.lua")
AUTHOR_MODULES = os.environ.get("FL26_AUTHOR_MODULES") or max(
    glob.glob(
        os.path.join(
            ROOT,
            "out",
            "argentina-pr171-*",
            "modules",
            "SiderAddons",
            "modules",
        )
    ),
    key=os.path.getmtime,
)
AUTHOR_MODULE_FILES = {
    "fl26chain.dll",
    "fl26confgroups.dll",
    "fl26confgroups.lua",
    "fl26join.dll",
    "fl26joindll.lua",
    "fl26swiss.dll",
    "fl26swiss.lua",
}


def fast_copytree(src, dst):
    """Copy a whole tree with robocopy on Windows; it is far faster than shutil for the
    tens of thousands of tiny files the combined world carries.  Robocopy's 0..7 are
    success codes; anything else falls back to the portable implementation."""
    if os.name == "nt":
        result = subprocess.run(
            [
                "robocopy",
                src,
                dst,
                "/MIR",
                "/MT:16",
                "/NFL",
                "/NDL",
                "/NJH",
                "/NJS",
                "/NP",
                "/R:1",
                "/W:1",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if result.returncode < 8:
            return
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def normalize_roots(ini):
    """Keep exactly one league-builder world active in Sider's cpk.root list."""
    with open(ini, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    keep = 'cpk.root = ".\\livecpk\\%s"' % WORLD
    kept = []
    quoted = re.compile(r'"([^"]+)"')
    for line in lines:
        stripped = line.strip()
        if stripped.lower().startswith("cpk.root"):
            m = quoted.search(stripped)
            target = os.path.basename(m.group(1).replace("/", "\\")) if m else ""
            if target.lower() == WORLD.lower():
                if keep not in kept:
                    kept.append(keep)
                continue
            if target.lower().startswith(("_fl26", "_fl27")):
                continue
        kept.append(line)
    with open(ini, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(kept) + "\n")
    print("sider.ini: one active world:", WORLD)


def force_dummify_off(ini):
    """Stop Kit Server from rebuilding the uniform database for this world.

    With 16,051 teams its fifteen dummy blocks grow UniformParameter.bin from 3,407,840 to
    3,548,080 bytes, and the game dies at startup right after the rebuild (ucrtbase,
    0xc0000409) -- the trim that B529 saw on a much larger kit list.  The kit definitions
    the world carries are served as they are; only the blocks for clubs without one are lost.
    """
    with open(ini, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    out, placed = [], False
    for line in lines:
        if line.strip().lower().startswith("dummify.uniparam"):
            continue
        out.append(line)
        if not placed and line.strip().lower().startswith("luajit.ext.enabled"):
            out.append("dummify.uniparam = 0")
            placed = True
    if not placed:
        out.append("dummify.uniparam = 0")
    with open(ini, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(out) + "\n")
    print("sider.ini: dummify.uniparam = 0 (the world is too big for the rebuild)")


def copy_giga_assets(dst):
    """Giga's trophies, menus, crests, emblems and faces; never overwrite our own files.

    30.11.2026: the 41k files are read under one lock (a zip is not thread-safe)
    and written by a pool: the copies are I/O bound and the writes run together.
    """
    prefixes = (
        "SiderAddons/livecpk/_FL26Megapack/trophies/",
        "SiderAddons/livecpk/_FL26Megapack/common/menu/",
        "SiderAddons/livecpk/_FL26Megapack/common/render/symbol/flag/",
        "SiderAddons/livecpk/_FL26Megapack/common/render/symbol/emblemLc/",
        "SiderAddons/livecpk/_FL26Megapack/common/character0/model/character/",
    )
    with zipfile.ZipFile(GIGA_ZIP) as z:
        infos = [
            i
            for i in z.infolist()
            if i.filename.startswith(prefixes) and not i.is_dir()
        ]
        lock = threading.Lock()

        def one(info):
            rel = info.filename.split("_FL26Megapack/", 1)[1]
            target = os.path.join(dst, rel.replace("/", os.sep))
            if os.path.exists(target):
                return 0, 1
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with lock:
                data = z.read(info)
            with open(target, "wb") as out:
                out.write(data)
            return 1, 0

        with ThreadPoolExecutor(max_workers=min(16, (os.cpu_count() or 4) * 2)) as pool:
            results = list(pool.map(one, infos))
    copied = sum(r[0] for r in results)
    skipped = sum(r[1] for r in results)
    print("GigaPack assets: %d copied, %d kept from our world" % (copied, skipped))


def merge_argentina_modules(moddir):
    """Merge Argentina PR171's module inventory without losing our newer modules.

    The author's seven files are verified and copied only when a module is absent.
    Our installed versions are supersets that also carry the world-wide folders,
    slots and Club World Cup changes of the final combined world.
    """
    if not os.path.isdir(AUTHOR_MODULES):
        raise SystemExit("missing Argentina PR171 modules: " + AUTHOR_MODULES)
    shipped = {
        p
        for p in os.listdir(AUTHOR_MODULES)
        if os.path.isfile(os.path.join(AUTHOR_MODULES, p))
    }
    if shipped != AUTHOR_MODULE_FILES:
        raise SystemExit(
            "unexpected Argentina PR171 module inventory: %r" % sorted(shipped)
        )
    copied = 0
    for name in sorted(shipped):
        dst = os.path.join(moddir, name)
        if os.path.exists(dst):
            continue
        shutil.copy2(os.path.join(AUTHOR_MODULES, name), dst)
        copied += 1
        print("Argentina PR171 module installed:", name)
    print(
        "Argentina PR171 modules: %d verified, %d copied (newer merged modules kept)"
        % (len(shipped), copied)
    )


def require_game_closed():
    for name in ("FL_2027.exe", "sider.exe"):
        out = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq " + name],
            capture_output=True,
            text=True,
            encoding="cp850",
            errors="replace",
        ).stdout
        if name.lower() in out.lower():
            raise SystemExit("close %s before installing" % name)


def main():
    # 30.11.2026: an asset-only update (new crests, kits or logos) must not
    # rebuild 832 leagues. It writes the pictures into the installed world and
    # leaves its tables, plan and ids exactly as they are.
    assets_only = "--assets-only" in sys.argv
    started = time.time()
    last = [started]

    def mark(what):
        now = time.time()
        print(
            "[time] %-32s %7.1f s (total %7.1f s)"
            % (what, now - last[0], now - started),
            flush=True,
        )
        last[0] = now

    require_game_closed()
    if not os.path.isdir(GAME):
        raise SystemExit("missing test game: " + GAME)
    if not GAME.rstrip("/\\").lower().endswith("football life 2027 - pruebas"):
        raise SystemExit("refusing to touch any game but the - pruebas copy: " + GAME)
    if not os.path.isfile(os.path.join(SRC, "fl26world.txt")):
        raise SystemExit("build the combined world first")
    sider = B.siderdir.find(GAME)
    dst = os.path.join(sider, "livecpk", WORLD)
    moddir = os.path.join(sider, "modules")
    ini = os.path.join(sider, "sider.ini")

    if assets_only:
        if not os.path.isdir(dst):
            raise SystemExit("no installed world at " + dst)
        import giga_visuals
        import requested_expansion as RE
        import author_assets

        staged_map = os.path.join(STAGE, giga_visuals.MAP_FILE)
        if os.path.isfile(staged_map):
            shutil.copy2(staged_map, os.path.join(dst, giga_visuals.MAP_FILE))
        copy_giga_assets(dst)
        mark("copy GigaPack assets")
        giga_visuals.carry(dst, log=print)
        mark("GigaPack visuals")
        RE.carry_visuals(dst, log=print)
        mark("OFC visuals")
        author_assets.carry(dst, log=print)
        mark("Argentina assets")
        giga_visuals.install_confederation_emblems(
            dst, os.path.join(moddir, "fl26world.txt"), log=print
        )
        import new_tournament_emblems

        new_tournament_emblems.write(dst, log=print)
        print("ASSETS UPDATED", dst)
        return

    backup = dst + ".old"
    if os.path.exists(backup):
        shutil.rmtree(backup)
    if os.path.exists(dst):
        os.rename(dst, backup)
        print("old world kept as", backup)
    arg = os.path.join(sider, "livecpk", "_FL26ArgentinaPack")
    if os.path.exists(arg):
        argbak = arg + ".old"
        if os.path.exists(argbak):
            shutil.rmtree(argbak)
        os.rename(arg, argbak)
        print("Argentina world kept as", argbak)

    mark("backup old world")
    fast_copytree(SRC, dst)
    print("combined world copied to", dst)
    mark("copy world tree")

    import giga_visuals

    staged_map = os.path.join(STAGE, giga_visuals.MAP_FILE)
    if os.path.isfile(staged_map):
        shutil.copy2(staged_map, os.path.join(dst, giga_visuals.MAP_FILE))
        print("GigaPack visual map installed")

    B.pack_dir = lambda: PACK
    B.install_modules(GAME, log=print, roots=False)
    for name in (
        "fl26caps.lua",
        "fl26match.lua",
        "fl26confgroups.lua",
        "fl26confgroups.dll",
        "fl26lang.txt",
    ):
        path = os.path.join(MODULES, name)
        if not os.path.isfile(path):
            raise SystemExit("missing staged module: " + path)
        shutil.copy2(path, os.path.join(moddir, name))
        print("staged module installed:", name)
    for src, name in WIDE_LUA.items():
        path = os.path.join(ROOT, "sider", "experimental", src)
        if not os.path.isfile(path):
            raise SystemExit("missing wide module: " + path)
        shutil.copy2(path, os.path.join(moddir, name))
        print("wide module installed:", name)
    for name in WIDE_DLL:
        src = os.path.join(HERE, "native", name)
        if not os.path.isfile(src):
            raise SystemExit("missing wide DLL: " + src)
        shutil.copy2(src, os.path.join(moddir, name[:-9] + ".dll"))
        print("wide DLL installed:", name[:-9] + ".dll")
    clubs = os.path.join(ROOT, "sider", "experimental", "fl26clubs.dll")
    if os.path.isfile(clubs):
        shutil.copy2(clubs, os.path.join(moddir, "fl26clubs.dll"))
        print("wide module installed: fl26clubs.dll")
    if not os.path.isfile(SWISS_LUA):
        raise SystemExit("missing Club World Cup Lua: " + SWISS_LUA)
    shutil.copy2(SWISS_LUA, os.path.join(moddir, "fl26swiss.lua"))
    print("Club World Cup Lua installed: fl26swiss.lua")
    mark("modules")

    copy_giga_assets(dst)
    mark("copy GigaPack assets")
    import giga_visuals

    giga_visuals.carry(dst, log=print)
    mark("GigaPack visual map")
    import requested_expansion as RE

    RE.carry_visuals(dst, log=print)
    mark("OFC exclusive pictures")
    import author_assets

    author_assets.carry(dst, log=print)
    mark("Argentina kits + crests")
    lroot = os.path.join(GAME, "SiderAddons", "livecpk")
    for name in ("_FL26ArgentinaPack", "_FL26ArgentinaPack.old"):
        pack = os.path.join(lroot, name)
        if os.path.isdir(pack):
            giga_visuals.carry_from_world(pack, dst, log=print)
            break
    giga_visuals.install_confederation_emblems(
        dst, os.path.join(moddir, "fl26world.txt"), log=print
    )
    import new_tournament_emblems

    new_tournament_emblems.write(dst, log=print)
    mark("emblems")
    # The helpers above work off the world's own plan; keep the staged map (which
    # carries the OFC/GigaPack name mappings) as the one that ships.
    if os.path.isfile(staged_map):
        shutil.copy2(staged_map, os.path.join(dst, giga_visuals.MAP_FILE))
    merge_argentina_modules(moddir)
    B.switch_on(WORLD, GAME, log=print, draw=False)
    normalize_roots(ini)
    force_dummify_off(ini)
    mark("switch_on")
    live = B.live_world(GAME)
    print("live world:", live)
    if live != WORLD:
        raise SystemExit("switch_on did not activate " + WORLD)
    print("INSTALLED", live)


if __name__ == "__main__":
    main()
