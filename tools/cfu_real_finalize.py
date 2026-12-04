import sys
from pathlib import Path

sys.path.insert(0, "tools")
import mkleague as M
import pesdb

M.CID_WIDE = True
w = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica")
db = w / "common/etc/pesdb"
wf = w / "fl26world.txt"
s = wf.read_text(encoding="utf-8-sig")
ending = "\r\n" if "\r\n" in s else "\n"
lines = s.splitlines()

# hide the four approximation leagues
lines = [
    l
    for l in lines
    if not (
        l.startswith("league ")
        and any(("cid=%d" % c) in l for c in (3180, 3181, 3182, 3183))
    )
]
lines = [
    l
    for l in lines
    if not l.startswith(
        ("serveslot 2000 ", "serveslot 2001 ", "serveslot 2002 ", "serveslot 2003 ")
    )
]
# rename the cup
new = (
    "ccup 58000 ko=58001 groups=4 group_size=6 qual=1 "
    "entry=63040:1,63040:2,63040:3,63040:4,63040:5,63040:6,"
    "63041:1,63041:2,63041:3,63041:4,63041:5,63041:6,"
    "63042:1,63042:2,63042:3,63042:4,63042:5,63042:6,"
    "63043:1,63043:2,63043:3,63043:4,63043:5,63043:6 comp=20 name=CFU Club Shield"
)
lines = [l for l in lines if not l.startswith("ccup 58000 ")]
lines.append(new)
wf.write_text(ending.join(lines) + ending, encoding="utf-8")
Path(w.parent.parent / "modules" / "fl26world.txt").write_text(
    ending.join(lines) + ending, encoding="utf-8"
)

# competition code
comp = bytearray(pesdb.wesys_unpack((db / "Competition.bin").read_bytes()))
for o in range(0, len(comp), M.COMP):
    if M.comp_cid(comp, o) == 3185:
        M.put(comp, o + M.CODE_OFF, "CFU_SHIELD", M.COMP - M.CODE_OFF)
        break
(db / "Competition.bin").write_bytes(
    pesdb.wesys_pack(bytes(comp), (db / "Competition.bin").read_bytes()[:3])
)
print("CFU real line and hidden groups")
