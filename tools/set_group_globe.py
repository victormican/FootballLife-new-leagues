"""A group's logo from a picture: a round emblem with transparent background.

    python tools/set_group_globe.py --world <world> --cid 9910 --image oceania.jpeg --shape globe
    python tools/set_group_globe.py --world <world> --cid 9906 --image "No fifa.jpeg" --shape badge

The group rows draw the emblem of a competition id (emb_<cid>*.png).  The six variants are
written from the picture the way the shipped emblems are: the logo alone, transparent around it.

  globe   a picture of a globe that fills its frame: cut on the circle it draws.
  badge   a logo on a plain backdrop (a photo, a parchment): the backdrop goes by its distance
          to the colour of the picture's border, the logo is trimmed and centred.
  disc    a round badge on any backdrop (a photo, a parchment): the dark disc is trimmed and
          cut on the circle.
"""

import argparse
import shutil
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mkemblems
from PIL import Image, ImageFilter

MARGIN = 0.96  # the circle's diameter, as a part of the side
SUPERSAMPLE = 4
FILL = 0.94  # the logo's longest side, as a part of the side
T0, T1 = 28, 70  # background distance: 0 up to T0, opaque from T1
STRONG = 100  # `circle`: how far the backdrop is from the picture's own colour


def border_colour(im):
    px = im.load()
    w, h = im.size
    samples = []
    for x in range(0, w, 5):
        samples += [px[x, 0], px[x, h - 1]]
    for y in range(0, h, 5):
        samples += [px[0, y], px[w - 1, y]]
    return tuple(int(statistics.median([s[i] for s in samples])) for i in range(3))


def round_mask(big, fill):
    from PIL import ImageDraw

    mask = Image.new("L", (big, big), 0)
    d = big * fill
    ImageDraw.Draw(mask).ellipse(
        (big / 2 - d / 2, big / 2 - d / 2, big / 2 + d / 2, big / 2 + d / 2), fill=255
    )
    return mask


def place(im, fill, circle=False):
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    size = 512
    k = size * fill / max(im.width, im.height)
    im = im.resize(
        (max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS
    )
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im)
    if circle:
        mask = round_mask(size * SUPERSAMPLE, MARGIN).resize(
            (size, size), Image.LANCZOS
        )
        out.putalpha(
            Image.composite(out.getchannel("A"), Image.new("L", (size, size), 0), mask)
        )
    return out


def round_emblem(path):
    im = Image.open(path).convert("RGBA")
    box = im.convert("L").point(lambda v: 255 if v < 245 else 0).getbbox()
    if not box:
        raise SystemExit("the picture is blank")
    size = 512
    cx = (box[0] + box[2]) / 2
    cy = (box[1] + box[3]) / 2
    radius = max(box[2] - box[0], box[3] - box[1]) / 2
    d = size * MARGIN
    scale = d / (2 * radius)
    im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (round(size / 2 - cx * scale), round(size / 2 - cy * scale)))
    mask = round_mask(size * SUPERSAMPLE, MARGIN).resize((size, size), Image.LANCZOS)
    out.putalpha(Image.composite(out.getchannel("A"), Image.new("L", (size, size), 0), mask))
    return out


def keyed(path, thresh):
    """the picture without its backdrop: distance from the colour of its border"""
    src = Image.open(path)
    if src.mode == "RGBA" and src.getchannel("A").point(
        lambda v: 255 if v < 250 else 0
    ).getbbox():
        return src.convert("RGBA")          # already transparent
    im = src.convert("RGB")
    bg = border_colour(im)
    px = im.load()
    alpha = Image.new("L", im.size)
    ap = alpha.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b = px[x, y]
            d = max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2]))
            if thresh:
                ap[x, y] = 255 if d > thresh else 0
            else:
                ap[x, y] = 0 if d <= T0 else (255 if d >= T1 else int((d - T0) * 255 / (T1 - T0)))
    out = im.convert("RGBA")
    out.putalpha(alpha.filter(ImageFilter.GaussianBlur(0.6)))
    return out


def badge_emblem(path):
    return place(keyed(path, 0), FILL)


def disc_box(im, dark):
    """the box of the picture's own dark disc: rows and columns with enough of it"""
    lum = im.convert("L")
    px = lum.load()
    w, h = im.size
    cols = [sum(1 for y in range(0, h, 2) if px[x, y] < dark) for x in range(w)]
    rows = [sum(1 for x in range(0, w, 2) if px[x, y] < dark) for y in range(h)]
    xs = [x for x, c in enumerate(cols) if c > 4]
    ys = [y for y, c in enumerate(rows) if c > 4]
    return (min(xs), min(ys), max(xs), max(ys)) if xs and ys else None


def disc_emblem(path, dark=100):
    """a round badge on any backdrop: its dark disc, cut on the circle"""
    im = Image.open(path).convert("RGB")
    box = disc_box(im, dark) or disc_box(im, 140)
    if not box:
        raise SystemExit("no disc in the picture")
    x0, y0, x1, y1 = box
    side = max(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    im = im.crop((round(cx - side / 2), round(cy - side / 2),
                  round(cx + side / 2), round(cy + side / 2))).convert("RGBA")
    size = 512
    k = size * FILL / side
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im)
    mask = round_mask(size * SUPERSAMPLE, MARGIN).resize((size, size), Image.LANCZOS)
    out.putalpha(Image.composite(out.getchannel("A"), Image.new("L", (size, size), 0), mask))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--cid", type=int, required=True)
    ap.add_argument("--image", required=True)
    ap.add_argument("--shape", choices=("globe", "badge", "disc"), default="globe")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world = Path(args.world)
    folder = world / "common/render/symbol/emblemLc"
    master = {"globe": round_emblem, "badge": badge_emblem, "circle": circle_emblem}[
        args.shape
    ](args.image)
    targets = {
        folder / ("emb_%04d%s.png" % (args.cid, suf)): px
        for suf, px in mkemblems.VARIANTS
    }
    print(
        "emblem",
        args.cid,
        args.shape,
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
