import sys
from PIL import Image, ImageChops


def bands(path_a, path_b, thresh=18, min_rows=2):
    a = Image.open(path_a).convert("RGB")
    b = Image.open(path_b).convert("RGB")
    if a.size != b.size:
        return [("size", a.size, b.size, 0, 0, 0, 0, 0)]
    d = ImageChops.difference(a, b).convert("L")
    probe = d.resize((64, d.height), Image.BILINEAR)
    px = list(probe.getdata())
    rows = [any(px[y * 64 + x] > thresh for x in range(64)) for y in range(d.height)]
    out = []
    y = 0
    while y < d.height:
        if not rows[y]:
            y += 1
            continue
        y0 = y
        while y < d.height and rows[y]:
            y += 1
        y1 = y
        if y1 - y0 < min_rows:
            continue
        box = (
            d.crop((0, y0, d.width, y1))
            .point(lambda v: 255 if v > thresh else 0)
            .getbbox()
        )
        if not box:
            continue
        m = (
            b.crop((box[0], y0 + 0, box[2], y1))
            .resize((1, 1), Image.BOX)
            .getpixel((0, 0))
        )
        out.append((box[0], y0, box[2], y1, m[0], m[1], m[2], y1 - y0))
    return out


if __name__ == "__main__":
    a, b = sys.argv[1], sys.argv[2]
    thresh = int(sys.argv[3]) if len(sys.argv) > 3 else 18
    res = bands(a, b, thresh)
    if not res:
        print("no differences above threshold")
    for x0, y0, x1, y1, r, g, bl, h in res:
        print(f"band x={x0}-{x1} y={y0}-{y1} h={h} rgb({r},{g},{bl})")
