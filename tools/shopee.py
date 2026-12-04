import re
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
ents = bytearray(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes()))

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
cid, reg, ko = 3189, 58006, 58007

master = bytearray(regs[src_master : src_master + M.REG])
M.set_reg_cid(master, cid)
master[M.R_ID : M.R_ID + 2] = reg.to_bytes(2, "little")
master[M.R_TEAMS] = (master[M.R_TEAMS] & 0xC0) | 12
if hasattr(M, "R_GROUPS"):
    master[M.R_GROUPS] = (master[M.R_GROUPS] & ~0x1F) | 2
M.put_names(master, 0, "Shopee Cup")
new = [master]
for g in range(2):
    r = bytearray(master)
    r[M.R_ID : M.R_ID + 2] = (reg + (g + 1) * 1024).to_bytes(2, "little")
    r[M.R_TEAMS] = (r[M.R_TEAMS] & 0xC0) | 6
    if hasattr(M, "R_BACK"):
        r[M.R_BACK : M.R_BACK + 2] = reg.to_bytes(2, "little")
    M.put_names(r, 0, "Shopee Cup")
    new.append(r)
k = bytearray(regs[src_ko : src_ko + M.REG])
k[M.R_ID : M.R_ID + 2] = ko.to_bytes(2, "little")
M.set_reg_cid(k, cid)
k[M.R_TEAMS] = (k[M.R_TEAMS] & 0xC0) | 8
M.put_names(k, 0, "Shopee Cup")
new.append(k)
for r in new:
    regs.extend(r)

c = bytearray(comp[src_comp : src_comp + M.COMP])
M.set_comp_cid(c, cid)
M.put(c, M.CODE_OFF, "SHOPEE_CUP", M.COMP - M.CODE_OFF)
comp.extend(c)

# first 12 entry pairs of ACL2
line = next(l for l in lines if l.startswith("ccup 2059 "))
entries = re.search(r"\bentry=([^ ]*)", line).group(1).split(",")[:12]
pairs = [(int(e.split(":")[0]), int(e.split(":")[1])) for e in entries]
regcid = {}
for o in range(0, len(regs), M.REG):
    regcid[int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")] = M.reg_cid(
        regs, o
    )
by = {}
for r in pesdb.entry_rows(ents):
    if r["team"] not in (0, 0xFFFFFFFF):
        by.setdefault(r["comp"], []).append((r["rowid"], r["team"]))
teams = []
for r, p in pairs:
    cid0 = regcid[r]
    rows = sorted(by.get(cid0, []))
    if p >= 1 and p <= len(rows):
        teams.append(rows[p - 1][1])
print("teams", len(teams), teams)
assert len(teams) == 12 and len(set(teams)) == 12
eid = max(
    int.from_bytes(ents[o : o + 4], "little")
    for o in range(0, len(ents), M.ENT)
    if int.from_bytes(ents[o : o + 4], "little") != 0xFFFFFFFF
)
for i, t in enumerate(teams):
    e = bytearray(M.ENT)
    e[0:4] = t.to_bytes(4, "little")
    eid += 1
    e[4:8] = eid.to_bytes(4, "little")
    M.set_ent_cid(e, cid)
    e[M.E_ORDER] = i + 1
    ents.extend(e)

stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("shopee-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
for n, blob in (
    ("Competition", comp),
    ("CompetitionRegulation", regs),
    ("CompetitionEntry", ents),
):
    shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    (db / (n + ".bin")).write_bytes(
        pesdb.wesys_pack(bytes(blob), (db / (n + ".bin")).read_bytes()[:3])
    )
entry = ",".join("%d:%d" % x for x in pairs)
lines.append(
    "ccup %d ko=%d groups=2 group_size=6 qual=4 entry=%s rounds=5 name=Shopee Cup"
    % (reg, ko, entry)
)
wf.write_text(ending.join(lines) + ending, encoding="utf-8")
Path(w.parent.parent / "modules" / "fl26world.txt").write_text(
    ending.join(lines) + ending, encoding="utf-8"
)
print("cid", cid, "reg", reg, "ko", ko, "entry", entry, "backup", bak)
