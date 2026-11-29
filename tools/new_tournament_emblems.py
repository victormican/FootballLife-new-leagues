"""Put the added competitions' emblems where the game reads them.

The combined world adds nine cups that GigaPack has no picture for. Build draws a
generic shield for every competition id, so these nine were showing a placeholder
even though four of them have a real logo on football-logos.cc. This module puts
those four real logos in common/render/symbol/emblemLc/ under their final ids and
gives the other five a readable placeholder (their competition name, not just
initials). The PNG sources live in tools/data/tournament_emblems/, so install is
offline and deterministic.

Florida, Caribbean and South-American sources: football-logos.cc, free for
informational and fan use; credit is kept in the Obsidian entry.
"""

import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import mkemblems as M
from PIL import Image

DATA = os.path.join(HERE, "data", "tournament_emblems")
REL = os.path.join("common", "render", "symbol", "emblemLc")
VARIANTS = (
    ("_l", 256),
    ("_ll", 512),
    ("_b_l", 256),
    ("_b_ll", 512),
    ("_w_l", 256),
    ("_w_ll", 512),
)

# cid -> (source file in DATA, label, sub).  label/sub are only used for the
# five that have no downloadable logo.
TOURNAMENTS = {
    510: ("510_supercopa-rei.png", "", ""),
    511: (None, "CHL", "SUPER"),
    1315: (None, "SCO", "SUPER"),
    1316: (None, "USA", "SUPER"),
    1317: (None, "GRE", "SUPER"),
    1318: (None, "CFU", "SHIELD"),
    1319: ("1319_leagues-cup.png", "", ""),
    1320: ("1320_concacaf-caribbean-cup.png", "", ""),
    1321: ("1321_concacaf-central-american-cup.png", "", ""),
}
NAMES = {
    510: "Supercopa do Brasil",
    511: "Supercopa de Chile",
    1315: "Scotland Super Cup",
    1316: "Usa Super Cup",
    1317: "Greece Super Cup",
    1318: "CFU Club Shield",
    1319: "Leagues Cup",
    1320: "Caribbean Cup",
    1321: "Central American Cup",
}


def fitted(path, size):
    """Crop the transparent margin, then fit the logo into `size` with a 6% pad."""
    img = Image.open(path).convert("RGBA")
    box = img.getchannel("A").getbbox()
    if box:
        img = img.crop(box)
    side = int(size * 0.88)
    scale = min(side / img.width, side / img.height)
    img = img.resize(
        (max(1, round(img.width * scale)), max(1, round(img.height * scale))),
        Image.LANCZOS,
    )
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.alpha_composite(img, ((size - img.width) // 2, (size - img.height) // 2))
    return out


def silhouette(img, rgb):
    out = Image.new("RGBA", img.size, rgb + (0,))
    out.putalpha(img.getchannel("A"))
    return out


def write(world, log=print):
    folder = os.path.join(world, REL)
    os.makedirs(folder, exist_ok=True)
    real = drawn = variants = 0
    for cid, (source, label, sub) in sorted(TOURNAMENTS.items()):
        if source:
            path = os.path.join(DATA, source)
            if not os.path.isfile(path):
                log("emblem: missing source", path)
                continue
            colour = fitted(path, 512)
            images = {
                "": colour,
                "b": silhouette(colour, (18, 18, 22)),
                "w": silhouette(colour, (250, 250, 252)),
            }
            real += 1
        else:
            images = {
                mode: M.emblem(cid, label, sub, 512, mode) for mode in ("", "b", "w")
            }
            drawn += 1
        for suffix, px in VARIANTS:
            mode = (
                "b"
                if suffix.startswith("_b")
                else ("w" if suffix.startswith("_w") else "")
            )
            img = (
                images[mode]
                if px == 512
                else images[mode].resize((px, px), Image.LANCZOS)
            )
            dest = os.path.join(folder, "emb_%04d%s.png" % (cid, suffix))
            img.save(dest, format="PNG")
            variants += 1
    log(
        "tournament emblems: %d real, %d legible placeholders, %d files -> %s"
        % (real, drawn, variants, folder)
    )
    return variants


def main():
    world = os.environ.get("FL26_WORLD_OUT") or (
        r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
    )
    return 0 if write(world) else 1


if __name__ == "__main__":
    sys.exit(main())
