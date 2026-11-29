r"""Rebuild the shareable FL27 South America bundle.

    python tools/make_south_america_zip.py

The zip carries the source delta against upstream, the built world files and the
English README. It contains no game BINs and no personal paths inside the README.
"""

import io
import os
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORLD = os.path.join(
    ROOT, "out", "world-conmebol-game", "SiderAddons", "livecpk", "_FL27ConmebolTest"
)
OUT = os.path.join(ROOT, "out", "fl27-south-america.zip")
BASE = "1fab2da"
README = "FL27-SOUTH-AMERICA-README.md"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8", "replace")


def main():
    changed = [
        p
        for p in git("diff", "--name-only", BASE + "..HEAD").splitlines()
        if p.startswith(("docs/", "sider/", "tools/"))
    ]
    patch = git("diff", BASE + "..HEAD")
    recipe = git("show", "HEAD:tools/mkworld_conmebol.py")
    files = []
    for path in changed:
        full = os.path.join(ROOT, path)
        if os.path.isfile(full):
            files.append(("src/" + path, full))
    for name in (
        "fl26world.txt",
        "leaguebuilder-input.json",
        "leaguebuilder-plan.json",
    ):
        files.append(("world/" + name, os.path.join(WORLD, name)))
    files.append(("README.md", os.path.join(ROOT, README)))
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for name, full in files:
            z.write(full, name)
        z.writestr("world/recipe.json", recipe.encode("utf-8"))
        z.writestr("patch-" + BASE + "..HEAD.patch", patch.encode("utf-8"))
    print("zip", OUT, len(files) + 2, "entries", os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
