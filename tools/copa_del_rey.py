import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, "tools")
import mkleague as M
import pesdb

M.CID_WIDE = True
w = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica")
db = w / "common/etc/pesdb"
wf = w / "fl26world.txt"
text = wf.read_text(encoding="utf-8-sig")
ending = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()
comp = bytearray(pesdb.wesys_unpack((db / "Competition.bin").read_bytes()))
regs = bytearray(pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes()))
head_c = (db / "Competition.bin").read_bytes()[:3]
head_r = (db / "CompetitionRegulation.bin").read_bytes()[:3]

# copy Carabao/Custom Cup rows
src_reg = next(
    o
    for o in range(0, len(regs), M.REG)
    if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == 48
)
src_comp = next(o for o in range(0, len(comp), M.COMP) if M.comp_cid(comp, o) == 37)
cid, reg = 3187, 58004
r = bytearray(regs[src_reg : src_reg + M.REG])
r[M.R_ID : M.R_ID + 2] = reg.to_bytes(2, "little")
M.set_reg_cid(r, cid)
r[M.R_TEAMS] = (r[M.R_TEAMS] & 0xC0) | 32
M.put_names(r, 0, "Copa del Rey")
regs.extend(r)
c = bytearray(comp[src_comp : src_comp + M.COMP])
M.set_comp_cid(c, cid)
M.put(c, M.CODE_OFF, "COPA_DEL_REY", M.COMP - M.CODE_OFF)
comp.extend(c)

line = (
    "kcup reg=%d top=19 low=80,417,418,1698,1703 size=32 sf2=27 "
    "fill=213,220,231,258,293,349,6,66 days=216,223,238,265,300,356,13,73"
) % reg
if line not in lines:
    lines.append(line)
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("copa-rey-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
for n, blob in (("Competition", comp), ("CompetitionRegulation", regs)):
    (db / (n + ".bin")).write_bytes(
        pesdb.wesys_pack(bytes(blob), head_c if n == "Competition" else head_r)
    )
shutil.copy2(wf, bak / "fl26world.txt")
wf.write_text(ending.join(lines) + ending, encoding="utf-8")
Path(w.parent.parent / "modules" / "fl26world.txt").write_text(
    ending.join(lines) + ending, encoding="utf-8"
)
print("cid", cid, "reg", reg, "line", line)
print("backup", bak)
