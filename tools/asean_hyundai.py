# 2026 groups and rounds: run tools/asean_hyundai_fix.py after this script.
# The first version used entry=41:1..41:10 (the EURO group stage) and no rounds.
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

src_master = next(
    o
    for o in range(0, len(regs), M.REG)
    if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == 2059
)
src_ko = next(
    o
    for o in range(0, len(regs), M.REG)
    if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == 2060
)
src_comp = next(o for o in range(0, len(comp), M.COMP) if M.comp_cid(comp, o) == 37)
cid, reg, ko = 3190, 58008, 58009
master = bytearray(regs[src_master : src_master + M.REG])
M.set_reg_cid(master, cid)
master[M.R_ID : M.R_ID + 2] = reg.to_bytes(2, "little")
master[M.R_TEAMS] = (master[M.R_TEAMS] & 0xC0) | 10
if hasattr(M, "R_GROUPS"):
    master[M.R_GROUPS] = (master[M.R_GROUPS] & ~0x1F) | 2
M.put_names(master, 0, "ASEAN Hyundai Cup")
new = [master]
for g in range(2):
    r = bytearray(master)
    r[M.R_ID : M.R_ID + 2] = (reg + (g + 1) * 1024).to_bytes(2, "little")
    r[M.R_TEAMS] = (r[M.R_TEAMS] & 0xC0) | 5
    if hasattr(M, "R_BACK"):
        r[M.R_BACK : M.R_BACK + 2] = reg.to_bytes(2, "little")
    M.put_names(r, 0, "ASEAN Hyundai Cup")
    new.append(r)
k = bytearray(regs[src_ko : src_ko + M.REG])
k[M.R_ID : M.R_ID + 2] = ko.to_bytes(2, "little")
M.set_reg_cid(k, cid)
k[M.R_TEAMS] = (k[M.R_TEAMS] & 0xC0) | 4
M.put_names(k, 0, "ASEAN Hyundai Cup")
new.append(k)
for r in new:
    regs.extend(r)
c = bytearray(comp[src_comp : src_comp + M.COMP])
M.set_comp_cid(c, cid)
M.put(c, M.CODE_OFF, "ASEAN_HYUNDAI", M.COMP - M.CODE_OFF)
comp.extend(c)

entry = ",".join("41:%d" % i for i in range(1, 11))
lines = [l for l in lines if not l.startswith("ccup 2106 ")]
lines.append(
    "ccup %d ko=%d groups=2 group_size=5 qual=2 entry=%s name=ASEAN Hyundai Cup"
    % (reg, ko, entry)
)
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("asean-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
for n, blob in (("Competition", comp), ("CompetitionRegulation", regs)):
    shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    (db / (n + ".bin")).write_bytes(
        pesdb.wesys_pack(bytes(blob), (db / (n + ".bin")).read_bytes()[:3])
    )
wf.write_text(ending.join(lines) + ending, encoding="utf-8")
Path(w.parent.parent / "modules" / "fl26world.txt").write_text(
    ending.join(lines) + ending, encoding="utf-8"
)
print("cid", cid, "reg", reg, "ko", ko, "entry", entry, "backup", bak)
