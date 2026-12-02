"""Gold-bordered flags for the Classic Nations, as team crest assets of the layer.

The pack ships a gold-bordered flag for the nations it has (logos/flag-<code>.png); the rest
take the country's own flag from sider/flags and get the same gold frame.  Each is written at
128, 256 and 512 into the layer's common/render/symbol/flag as e_<team id>_r[_l|_ll].png, the
names the game asks for.
"""

import argparse
import json
import os
import sys
import zipfile

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SIZES = ((128, "_r"), (256, "_r_l"), (512, "_r_ll"))
GOLD = (186, 152, 62, 255)


def frame(img, size, border=0.012):
    """the flag on a square canvas with a thin gold line at its edge, not a filled ring"""
    img = img.convert("RGBA")
    w, h = img.size
    scale = min(size / w, size / h)
    fw, fh = max(1, int(w * scale)), max(1, int(h * scale))
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    x, y = (size - fw) // 2, (size - fh) // 2
    out.paste(img.resize((fw, fh), Image.LANCZOS), (x, y))
    ImageDraw.Draw(out).rectangle([x, y, x + fw - 1, y + fh - 1], outline=GOLD, width=max(1, size // 200))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True)
    ap.add_argument("--zip", required=True)
    ap.add_argument("--out", required=True, help="the layer root")
    ap.add_argument("--flags", default=os.path.join(ROOT, "sider", "flags"))
    args = ap.parse_args()

    with open(args.report, encoding="utf-8") as f:
        report = json.load(f)
    nations = [m for m in report["made"] if m["level"] == "Classic Nations"]
    pack_flags = {}
    with zipfile.ZipFile(args.zip) as z:
        meta = json.loads(z.read("newlife.json"))
        gold_of = {v.get("country"): k for k, v in (meta.get("flags") or {}).items()}
        for cid, code in gold_of.items():
            name = "logos/flag-%s.png" % code
            if name in z.namelist():
                pack_flags[str(cid)] = z.read(name)

    dest = os.path.join(args.out, "common", "render", "symbol", "flag")
    os.makedirs(dest, exist_ok=True)
    made, missing = 0, []
    for m in nations:
        cid = str(m.get("country", "")).strip()
        src = None
        if cid in pack_flags:
            import io

            src = Image.open(io.BytesIO(pack_flags[cid]))
        else:
            p = (
                os.path.join(args.flags, "flag_%03d.png" % int(cid))
                if cid.isdigit()
                else ""
            )
            if p and os.path.exists(p):
                src = Image.open(p)
        if src is None:
            missing.append((m["name"], cid))
            continue
        for size, suffix in SIZES:
            img = frame(src, size)
            img.save(os.path.join(dest, "e_%06d%s.png" % (m["id"], suffix)))
        made += 1
    print(
        "flags: %d nations written, %d without a flag source" % (made, len(missing)),
        flush=True,
    )
    for nm, cid in missing[:10]:
        print("   no flag for %s (country %s)" % (nm, cid), flush=True)


if __name__ == "__main__":
    main()
