"""Check that every GigaPack picture survived the combined build and install.

python tools/verify_giga_assets.py [path/to/_FL26SouthAmerica]
"""

import os
import sys
import zipfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIGA = os.environ.get("FL26_GIGA_ZIP") or r"C:\Users\viarm\Downloads\GigaPack-1.0.zip"
WORLD = os.environ.get("FL26_CAPS_GAME") or r"D:\SP Football Life 2027 - pruebas"
DEFAULT = os.path.join(WORLD, "SiderAddons", "livecpk", "_FL26SouthAmerica")
PREFIX = "SiderAddons/livecpk/_FL26Megapack/"
GROUPS = (
    "common/render/symbol/flag/",
    "common/render/symbol/emblemLc/",
    "common/character0/model/character/",
)


def main():
    world = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    if not os.path.isdir(world):
        raise SystemExit("missing world folder: " + world)
    expected = {}
    with zipfile.ZipFile(GIGA) as z:
        for name in z.namelist():
            if name.endswith("/") or not name.startswith(PREFIX):
                continue
            rel = name[len(PREFIX) :]
            if rel.startswith(GROUPS):
                expected[rel] = name
    missing = [
        rel
        for rel in expected
        if not os.path.isfile(os.path.join(world, rel.replace("/", os.sep)))
    ]
    for group in GROUPS:
        want = [r for r in expected if r.startswith(group)]
        have = len(want) - sum(r in missing for r in want)
        print("%-38s %6d / %6d present" % (group, have, len(want)))
    print("world:", world)
    assert not missing, "%d GigaPack pictures missing: %s" % (
        len(missing),
        missing[:10],
    )
    print("GigaPack assets: all %d present" % len(expected))


if __name__ == "__main__":
    main()
