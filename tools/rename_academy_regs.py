import sys, re

sys.path.insert(0, "tools")
import pesdb
from pathlib import Path

w = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica")
db = w / "common/etc/pesdb"
p = db / "CompetitionRegulation.bin"
base = {}
for l in (w / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines():
    if l.startswith("league ") and l.rstrip().endswith("(clubes)"):
        cid = int(l.split("cid=")[1].split()[0])
        nm = l.split("name=")[-1].strip()
        base[cid] = nm[: -len(" (clubes)")]
raw = bytearray(pesdb.wesys_unpack(p.read_bytes()))
changed = 0
for o in range(0, len(raw), 2352):
    comp = raw[o + 8] | (raw[o + 0x910] << 8)
    if comp not in base:
        continue
    for slot in range(20):
        off = o + 0x14 + slot * 0x73
        cur = (
            bytes(raw[off : off + 0x73])
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
        if cur != base[comp]:
            continue
        raw[off : off + 0x73] = (
            (cur + " (clubes)").encode("utf-8")[:0x72].ljust(0x73, b"\0")
        )
        changed += 1
header = p.read_bytes()[:3]
p.write_bytes(pesdb.wesys_pack(bytes(raw), header))
print("slots changed", changed)
raw2 = pesdb.wesys_unpack(p.read_bytes())
for comp in sorted(base):
    for o in range(0, len(raw2), 2352):
        if (raw2[o + 8] | (raw2[o + 0x910] << 8)) == comp:
            nm = (
                raw2[o + 0x14 : o + 0x14 + 0x73]
                .split(b"\0")[0]
                .decode("utf-8", "replace")
            )
            print(comp, nm)
            break
