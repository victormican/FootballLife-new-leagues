"""Install the author's PR #171 world and modules into the FL27 test copy."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from datetime import datetime

import leaguebuilder as B
from modstudio import installer as I
from modstudio.game import Game
from modstudio.siderini import SiderIni


ROOT = Path(__file__).resolve().parent.parent
GAME = Path("D:/SP Football Life 2027 - pruebas")
DOWNLOADS = Path(os.environ.get("FL26_DOWNLOADS") or "D:/")
WORLD = "_FL26ArgentinaPack"
MODULES = {
    "fl26chain.dll",
    "fl26confgroups.dll",
    "fl26confgroups.lua",
    "fl26join.dll",
    "fl26joindll.lua",
    "fl26swiss.dll",
    "fl26swiss.lua",
}


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    game = Game(str(GAME))
    if game.problems():
        raise SystemExit(game.problems())
    if any(game.running()):
        raise SystemExit("Close FL27 and Sider before installing.")
    if (Path(game.livecpk_dir) / WORLD).exists():
        raise SystemExit(
            "Argentina is already installed; review it before replacing it."
        )
    if I.face_pack_missing(game.sider_dir):
        raise SystemExit("The Mod Studio face pack must be installed first.")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    work = ROOT / "out" / ("argentina-pr171-" + stamp)
    work.mkdir(parents=True)
    archives = {}
    for part in ("world", "modules"):
        source = DOWNLOADS / ("Argentina-FL27-" + part + ".zip")
        archives[part] = {"file": str(source), "sha256": digest(source)}
        I.unpack(str(source), str(work / part))
    meta = json.loads(
        (work / "world" / "fl26worldpack.json").read_text(encoding="utf-8")
    )
    if meta.get("game") != "fl27" or meta.get("world") != WORLD:
        raise SystemExit("Unexpected world archive.")
    incoming = work / "modules" / "SiderAddons" / "modules"
    if {p.name for p in incoming.iterdir()} != MODULES:
        raise SystemExit("Unexpected PR #171 module inventory.")
    parts = I.detect(str(work / "world"), "Argentina PR171")
    worlds = [p.name for p in parts if p.kind == "world"]
    if worlds != [WORLD] or any(p.kind not in ("world", "content") for p in parts):
        raise SystemExit("Unexpected world parts.")
    for part in parts:
        if I.too_long(game, part):
            raise SystemExit("Some archive paths exceed the game's path limit.")
    backup = (
        GAME
        / "SiderAddons"
        / "ModStudio"
        / "backups"
        / ("before-argentina-pr171-" + stamp)
    )
    backup.mkdir(parents=True)
    shutil.copytree(game.modules_dir, backup / "modules")
    shutil.copy2(game.ini_path, backup / "sider.ini")
    old = B.live_world(str(GAME))
    report = {
        "pr": "https://github.com/Matozanato/FootballLife-new-leagues/pull/171",
        "commit": "e5d2bbaf4765b59334791b0887a38eba7c2dceb5",
        "destination": str(GAME),
        "previous_world": old,
        "backup": str(backup),
        "archives": archives,
    }
    (work / "installation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print("BACKUP", backup)
    log = []

    def say(text):
        log.append(str(text))
        print(text)

    try:
        ini = SiderIni.load(game.ini_path)
        inst = I.Installer(game, ini, "Argentina PR171", log=say)
        record = inst.run(parts)
        ini.save(reason="Install author's Argentina PR171 world")
        B.use_game(str(GAME))
        B.switch_on(WORLD, str(GAME), log=say)
        for name in sorted(MODULES):
            shutil.copy2(incoming / name, Path(game.modules_dir) / name)
        report["module_sha256"] = {
            name: digest(incoming / name) for name in sorted(MODULES)
        }
        for name, expected in report["module_sha256"].items():
            if digest(Path(game.modules_dir) / name) != expected:
                raise RuntimeError("Module differs after installation: " + name)
        report["active_world"] = B.live_world(str(GAME))
        if report["active_world"] != WORLD:
            raise RuntimeError("Argentina did not become the active world.")
        world_file = Path(game.livecpk_dir) / WORLD / B.MARK
        if digest(world_file) != digest(Path(game.modules_dir) / B.MARK):
            raise RuntimeError(
                "The active world file differs from the installed world."
            )
        report["world_sha256"] = digest(world_file)
        report["created"] = len(record["created"])
        report["replaced"] = len(record["replaced"])
        report["leagues"] = sum(
            line.startswith("league ")
            for line in world_file.read_text(encoding="utf-8").splitlines()
        )
        print("INSTALLED", report["active_world"], report["leagues"], "leagues")
    finally:
        (work / "installation.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8"
        )
        (work / "installation.log").write_text("\n".join(log), encoding="utf-8")
        print("REPORT", work / "installation.json")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
