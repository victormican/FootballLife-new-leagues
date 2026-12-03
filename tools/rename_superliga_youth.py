import sys, re, shutil, time

sys.path.insert(0, "tools")
import pesdb
from pathlib import Path

w = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica")
db = w / "common/etc/pesdb"
RENAME = {1551: "Superliga BetPlay U17", 1591: "Superliga BetPlay U19"}
stamp = time.strftime("%Y%m%d-%H%M%S")
backup = w.parent / ("superliga-names-" + stamp)
backup.mkdir()
shutil.copy2(w / "fl26world.txt", backup / "fl26world.txt")
shutil.copy2(db / "CompetitionRegulation.bin", backup / "CompetitionRegulation.bin")
lines = (w / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
changed = 0
for i, l in enumerate(lines):
    if not l.startswith("league "):
        continue
    m = re.search(r"\bcid=(\d+)", l)
    if m and int(m.group(1)) in RENAME:
        lines[i] = l[: l.rindex("name=") + 5] + RENAME[int(m.group(1))]
        changed += 1
ending = (
    "\r\n" if "\r\n" in (w / "fl26world.txt").read_bytes().decode("utf-8-sig") else "\n"
)
(w / "fl26world.txt").write_text(ending.join(lines) + ending, encoding="utf-8")
raw = bytearray(pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes()))
slots = 0
for o in range(0, len(raw), 2352):
    comp = raw[o + 8] | (raw[o + 0x910] << 8)
    if comp not in RENAME:
        continue
    for k in range(20):
        off = o + 0x14 + k * 0x73
        cur = (
            bytes(raw[off : off + 0x73])
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
        if cur != "Superliga BetPlay":
            continue
        raw[off : off + 0x73] = RENAME[comp].encode("utf-8")[:0x72].ljust(0x73, b"\0")
        slots += 1
header = (db / "CompetitionRegulation.bin").read_bytes()[:3]
(db / "CompetitionRegulation.bin").write_bytes(pesdb.wesys_pack(bytes(raw), header))
print("world lines", changed, "| name slots", slots, "| backup", backup)
