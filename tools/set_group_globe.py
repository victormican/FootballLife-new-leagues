"""A group's logo from a picture: a round emblem with transparent corners.

    python tools/set_group_globe.py --world <world> --cid 9905 --image oceania.jpeg [--apply]

The group rows draw the emblem of a competition id (emb_<cid>*.png).  The six variants are
written from the picture, cut to the globe's circle and trimmed like the shipped emblems:
nothing but the logo and transparent pixels, no white square around it.
"""

import argparse
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mkemblems
from PIL import Image, ImageDraw

MARGIN = 0.96  # the circle's diameter, as a part of the side
SUPERSAMPLE = 4


def round_emblem(path, size=512):
    im = Image.open(path).convert("RGBA")
    grey = im.convert("L")
    box = grey.point(lambda v: 255 if v < 245 else 0).getbbox()
    if not box:
        raise SystemExit("the picture is blank")
    cx = (box[0] + box[2]) / 2
    cy = (box[1] + box[3]) / 2
    radius = max(box[2] - box[0], box[3] - box[1]) / 2
    big = size * SUPERSAMPLE
    mask = Image.new("L", (big, big), 0)
    k = big * MARGIN
    ImageDraw.Draw(mask).ellipse(
        (big / 2 - k / 2, big / 2 - k / 2, big / 2 + k / 2, big / 2 + k / 2), fill=255
    )
    mask = mask.resize((size, size), Image.LANCZOS)
    d = size * MARGIN
    scale = d / (2 * radius)
    w = max(1, round(im.width * scale))
    h = max(1, round(im.height * scale))
    im = im.resize((w, h), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (round(size / 2 - cx * scale), round(size / 2 - cy * scale)))
    out.putalpha(
        Image.composite(out.getchannel("A"), Image.new("L", (size, size), 0), mask)
    )
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--cid", type=int, required=True)
    ap.add_argument("--image", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    folder = world / "common/render/symbol/emblemLc"
    master = round_emblem(args.image)
    targets = {
        folder / ("emb_%04d%s.png" % (args.cid, suf)): px
        for suf, px in mkemblems.VARIANTS
    }
    print(
        "emblem",
        args.cid,
        "from",
        Path(args.image).name,
        "->",
        len(targets),
        "variants",
    )
    if not args.apply:
        print("dry run: no file written")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = world.parent / ("group-logos-before-" + stamp)
    backup.mkdir()
    saved = []
    for path in targets:
        if path.exists():
            shutil.copy2(path, backup / path.name)
            saved.append(path.name)
    for path, px in targets.items():
        im = master if px == master.width else master.resize((px, px), Image.LANCZOS)
        im.save(path)
    print("backup", backup, "(%d originals)" % len(saved))


if __name__ == "__main__":
    main()
