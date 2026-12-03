import math, sys

sys.path.insert(0, "tools")
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

S = 512
COLORS = [(226, 6, 19), (0, 158, 60), (146, 20, 90), (0, 62, 220), (240, 140, 0)]
OUT = Path(
    r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica\common\render\symbol\emblemLc"
)


def logo(size):
    ss = 4
    W = size * ss
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = W / 2, W * 0.42
    r_out, r_in = W * 0.30, W * 0.155
    for i, col in enumerate(COLORS):
        a0 = math.radians(-90 + i * 72 + 4)
        a1 = math.radians(-90 + (i + 1) * 72 - 4)
        pts = []
        for k in range(13):
            a = a0 + (a1 - a0) * k / 12
            pts.append((cx + r_out * math.cos(a), cy + r_out * math.sin(a)))
        am = (a0 + a1) / 2
        pts.append(
            (
                cx + (r_in + W * 0.075) * math.cos(am),
                cy + (r_in + W * 0.075) * math.sin(am),
            )
        )
        for k in range(12, -1, -1):
            a = a0 + (a1 - a0) * k / 12
            pts.append((cx + r_in * math.cos(a), cy + r_in * math.sin(a)))
        d.polygon(pts, fill=col + (255,))
    txt = "CONIFA"
    px = int(W * 0.19)
    while True:
        try:
            font = ImageFont.truetype("arialbd.ttf", px)
        except OSError:
            font = ImageFont.load_default()
            break
        bb = d.textbbox((0, 0), txt, font=font)
        if bb[2] - bb[0] <= W * 0.86 or px < W * 0.08:
            break
        px = int(px * 0.94)
    bb = d.textbbox((0, 0), txt, font=font)
    d.text(
        ((W - (bb[2] - bb[0])) / 2 - bb[0], W * 0.70 - bb[1]),
        txt,
        font=font,
        fill=(0, 0, 0, 255),
    )
    return img.resize((size, size), Image.LANCZOS)


for suf, px in (
    ("_l", 256),
    ("_ll", 512),
    ("_b_l", 256),
    ("_b_ll", 512),
    ("_w_l", 256),
    ("_w_ll", 512),
):
    logo(px).save(OUT / ("emb_9907%s.png" % suf))
print("written 6 variants")
logo(512).save(Path("out/conifa-preview.png"))
