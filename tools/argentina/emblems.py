"""Argentina's competition emblems: the six files the game reads, emb_<cid>_{,b_,w_}{l,ll}.png (256 / 512, RGBA), into
the world's common/render/symbol/emblemLc, from data/logos (the leagues', the Regional's entry, the new cups'). A plain
background (white or black, flooded from the corners) becomes transparent; the picture is cropped and centred on a
square. A white-only emblem (the Supercopa Internacional's, the Recopa's) is drawn dark on the light lists (l, w_) and
white on the dark ones (b_). The Recopa de Campeones has no emblem of its own yet: recopa_de_campeones.png is made on
the Supercopa Internacional's trophy."""

import os
from collections import deque
from PIL import Image

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "logos")
LEAGUES = {
    "Primera Nacional Zona A": "primera_nacional.png",
    "Primera B Metropolitana": "primera_b.png",
    "Primera C Metropolitana Zona A": "primera_c.png",
    "Torneo Federal A": "federal_a_oficial.jpg",
    "Torneo Promocional Amateur": "promocional.png",
    "Torneo Argentino del Interior": "interior.jpg",
    # 27/11/2026: the eight regions, one emblem (make_emblems.py, in the game's look)
    **{
        "Regional %s" % r: "regional_amateur.png"
        for r in (
            "Norte",
            "Litoral Norte",
            "Litoral Sur",
            "Centro",
            "Cuyo",
            "Pampeana Norte",
            "Pampeana Sur",
            "Patagónica",
        )
    },
}
# 04/12/2026: the Santa Fe leagues' emblems the user sent (sf_*.png)
LEAGUES.update(
    {
        "Liga Verense": "sf_verense.png",
        "Liga Totorense": "sf_totorense.png",
        "Liga Ceresina": "sf_ceresina.png",
        "Liga Deportiva del Sur": "sf_deportiva_sur.png",
        "Liga Venadense": "sf_venadense.png",
        "Liga Casildense": "sf_casildense.png",
        "Liga Departamental San Martín": "sf_san_martin.png",
        "Liga Ocampense": "sf_ocampense.png",
        "Liga Galvense": "sf_galvense.png",
        "Asociación Rosarina": "sf_rosarina.png",
        "Liga Rafaelina": "sf_rafaelina.png",
        "Liga Esperancina": "sf_esperancina.png",
        "Liga Cañadense": "sf_canadense.png",
        "Liga Santafesina": "sf_santafesina.png",
        "Liga Regional del Sud": "sf_regional_sud.png",
        "Liga Interprovincial": "sf_interprovincial.png",
        "Liga Reconquistense": "sf_reconquistense.png",
        "Liga Paivense": "sf_paivense.png",
        "Liga Sanlorencina": "sf_sanlorencina.png",
    }
)
REGIONAL = "torneo_regional_amateur.jpg"
DARK = (28, 36, 64)


def clear(im):
    px = im.load()
    w, h = im.size
    c = px[2, 2]
    if c[3] < 128:
        return im
    white = min(c[:3]) > 235
    black = max(c[:3]) < 30
    if not (white or black):
        return im
    seen = set()
    q = deque([(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)])
    while q:
        x, y = q.popleft()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h):
            continue
        r, g, b, a = px[x, y]
        if (white and min(r, g, b) < 225) or (black and max(r, g, b) > 40):
            continue
        seen.add((x, y))
        px[x, y] = (r, g, b, 0)
        q.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return im


def disc(im, cx, cy, r):
    """a black emblem in a circle open at the top (the Federal A's): the disc kept whole, outside it only the bright
    marks (the AFA crest)"""
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r_, g, b, a = px[x, y]
            if (x - cx) ** 2 + (y - cy) ** 2 > r * r:
                px[x, y] = (r_, g, b, min(a, max(r_, g, b)))
    return im


SHAPE = {
    "federal_a.jpg": (401, 426, 354)
}  # centre and radius of its circle (measured on the picture)


def square(im):
    im = im.crop(im.getbbox())
    side = int(max(im.size) * 1.04)
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(im, ((side - im.size[0]) // 2, (side - im.size[1]) // 2))
    return sq


SCALE = {
    **{
        "uy_%s.png" % k: 0.90
        for k in (
            "primera",
            "segunda",
            "primera_c",
            "divisional_d",
            "copa_auf",
            "copa_liga",
            "copa_clubes",
            "copa_selecciones",
        )
    },
    "regional_afa.png": 0.88,
    "regional_amateur.png": 0.88,
    "recopa_ai.png": 0.88,
    "recopa_gv.png": 0.86,
    "interior_gv.png": 0.86,
    "regional_gv.png": 0.86,
    "recopa_de_campeones.png": 0.80,
}


def fit(im, share):
    """the emblem shrunk to `share` of its square, centred"""
    side = im.size[0]
    n = int(side * share)
    sq = Image.new("RGBA", im.size, (0, 0, 0, 0))
    small = im.resize((n, n), Image.LANCZOS)
    sq.paste(small, ((side - n) // 2, (side - n) // 2))
    return sq


def outlined(im, rgb, width):
    """a white emblem with a dark edge: it reads on the light tile of the list and on the dark ones"""
    from PIL import ImageFilter

    a = im.split()[3]
    grow = a.filter(ImageFilter.MaxFilter(2 * width + 1))
    edge = Image.new("RGBA", im.size, rgb + (255,))
    edge.putalpha(grow)
    edge.alpha_composite(im)
    return edge


# 02/12/2026: a logo whose text is dark (or pale) vanishes on one of the tiles: an edge of the other
# colour on those variants only. {file: (variants, rgb)} -- "" and "w_" are the light tiles, "b_" the dark one
EDGE_SF = {
    "sf_casildense.png": (("b_",), (235, 235, 235)),
    "sf_galvense.png": (("b_",), (235, 235, 235)),
    "sf_verense.png": (("b_",), (235, 235, 235)),
    "sf_esperancina.png": (("b_",), (235, 235, 235)),
    "sf_santafesina.png": (("", "w_"), (20, 30, 90)),
    "sf_sanlorencina.png": (("", "w_"), (20, 30, 90)),
}
EDGE = dict(EDGE_SF)


def tint(im, rgb):
    a = im.split()[3]
    out = Image.new("RGBA", im.size, rgb + (255,))
    out.putalpha(a)
    return out


def write(root, emb, log=print, src_dir=None):
    """emb: {competition id: picture file in data/logos (or in src_dir: another country's)}"""
    out = os.path.join(root, "common", "render", "symbol", "emblemLc")
    os.makedirs(out, exist_ok=True)
    for cid, f in sorted(emb.items()):
        im = Image.open(os.path.join(src_dir or HERE, f)).convert("RGBA")
        im = square(disc(im, *SHAPE[f]) if f in SHAPE else clear(im))
        if f in SCALE:
            im = fit(im, SCALE[f])
        ext = [
            im.getpixel((x, y))
            for x in range(0, im.size[0], 7)
            for y in range(0, im.size[1], 7)
        ]
        white_only = all(p[3] < 40 or min(p[:3]) > 230 for p in ext)
        for pre in ("", "b_", "w_"):
            v = (
                tint(im, DARK)
                if white_only and pre != "b_"
                else outlined(im, DARK, max(2, im.size[0] // 100))
                if white_only
                else im
            )
            if f in EDGE and pre in EDGE[f][0]:
                v = outlined(v, EDGE[f][1], max(2, im.size[0] // 110))
            for suf, n in (("l", 256), ("ll", 512)):
                v.resize((n, n), Image.LANCZOS).save(
                    os.path.join(out, "emb_%04d_%s%s.png" % (cid, pre, suf))
                )
    log("argentina: %d competition emblem(s)" % len(emb))
