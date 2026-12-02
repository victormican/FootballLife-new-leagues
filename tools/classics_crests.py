"""Give the classic clubs and brands the crest of the club they are: the modern club's own
crest files, copied to the classic team's id (three sizes)."""

import json, os, shutil, sys

sys.path.insert(0, r"C:\Users\viarm\test-carpeta\footballlife-next\tools")
import pesdb, mkworld as W

ROOT = r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
DB = os.path.join(ROOT, "common", "etc", "pesdb")
FLAG = os.path.join(ROOT, "common", "render", "symbol", "flag")
rep = json.load(
    open(
        r"C:\Users\viarm\test-carpeta\footballlife-next\out\classics-final.json",
        encoding="utf-8",
    )
)
t = pesdb.wesys_unpack(open(os.path.join(DB, "Team.bin"), "rb").read())
T = 1532
by_name = {}
for i in range(len(t) // T):
    r = t[i * T : (i + 1) * T]
    nm = r[368 : 368 + 70].split(b"\0")[0].decode("utf-8", "replace").strip()
    by_name[nm] = int.from_bytes(r[8:12], "little")

suf = ("_r.png", "_r_l.png", "_r_ll.png")
made = missing = 0
for m in rep["made"]:
    if m["level"] == "Classic Nations":
        continue
    base = m["name"].replace(" Classics", "").strip()
    src = by_name.get(base)
    if not src or src == m["id"]:
        missing += 1
        continue
    got = 0
    for s in suf:
        a = os.path.join(FLAG, "e_%06d%s" % (src, s))
        b = os.path.join(FLAG, "e_%06d%s" % (m["id"], s))
        if os.path.exists(a):
            shutil.copy2(a, b)
            got += 1
    made += 1 if got else 0
    missing += 0 if got else 1
print("crests copied:", made, "without a modern twin:", missing)
