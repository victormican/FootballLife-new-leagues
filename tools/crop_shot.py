import sys
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
box = tuple(int(v) for v in sys.argv[3:7]) if len(sys.argv) >= 7 else (0, 0, 1920, 1080)
img = Image.open(src).convert("RGB")
c = img.crop(box)
scale = float(sys.argv[7]) if len(sys.argv) >= 8 else 1.0
if scale != 1.0:
    c = c.resize((int(c.width * scale), int(c.height * scale)), Image.LANCZOS)
c.save(dst)
print(dst, c.size)
