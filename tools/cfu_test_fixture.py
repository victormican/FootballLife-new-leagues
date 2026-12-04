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

raw = {
    n: bytearray(pesdb.wesys_unpack((db / (n + ".bin")).read_bytes()))
    for n in ("Competition", "CompetitionRegulation", "CompetitionEntry")
}
heads = {n: (db / (n + ".bin")).read_bytes()[:3] for n in raw}
comp, regs, ents = (
    raw["Competition"],
    raw["CompetitionRegulation"],
    raw["CompetitionEntry"],
)
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("cfu-test-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
for n, blob in raw.items():
    shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
shutil.copy2(wf, bak / "fl26world.txt")

# copy the ACL2 group master and the CFU KO
src_master = next(
    o
    for o in range(0, len(regs), M.REG)
    if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == 2059
)
src_ko = next(
    o
    for o in range(0, len(regs), M.REG)
    if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == 63071
)
master = bytearray(regs[src_master : src_master + M.REG])
ko = bytearray(regs[src_ko : src_ko + M.REG])
cid = 3185
reg = 58000
ko_id = 58001
master[M.R_ID : M.R_ID + 2] = reg.to_bytes(2, "little")
M.set_reg_cid(master, cid)
master[M.R_TEAMS] = (master[M.R_TEAMS] & 0xC0) | 24
# R_GROUPS is R_GROUPS constant? use 0x1e? find via M
if hasattr(M, "R_GROUPS"):
    master[M.R_GROUPS] = (master[M.R_GROUPS] & ~0x1F) | 4
M.put_names(master, 0, "CFU Shield Test")
new_regs = [master]
for g in range(4):
    r = bytearray(master)
    rid = reg + (g + 1) * 1024
    r[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
    r[M.R_TEAMS] = (r[M.R_TEAMS] & 0xC0) | 6
    if hasattr(M, "R_BACK"):
        r[M.R_BACK : M.R_BACK + 2] = reg.to_bytes(2, "little")
    M.put_names(r, 0, "CFU Shield Test")
    new_regs.append(r)
ko[M.R_ID : M.R_ID + 2] = ko_id.to_bytes(2, "little")
M.set_reg_cid(ko, cid)
ko[M.R_TEAMS] = (ko[M.R_TEAMS] & 0xC0) | 4
M.put_names(ko, 0, "CFU Shield Test")
new_regs.append(ko)
for r in new_regs:
    regs.extend(r)

# competition row from Custom Cup (37)
src_comp = next(o for o in range(0, len(comp), M.COMP) if M.comp_cid(comp, o) == 37)
c = bytearray(comp[src_comp : src_comp + M.COMP])
M.set_comp_cid(c, cid)
M.put(c, M.CODE_OFF, "CFU_SHIELD_TEST", M.COMP - M.CODE_OFF)
comp.extend(c)

# 24 entries: the six of each CFU group league
all_teams = []
for rid in (63040, 63041, 63042, 63043):
    cid0 = next(
        M.reg_cid(regs, o)
        for o in range(0, len(regs), M.REG)
        if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == rid
    )
    teams = [
        r["team"]
        for r in pesdb.entry_rows(ents)
        if r["comp"] == cid0 and r["team"] not in (0, 0xFFFFFFFF)
    ]
    all_teams.extend(teams[:6])
eid = max(
    int.from_bytes(ents[o : o + 4], "little")
    for o in range(0, len(ents), M.ENT)
    if int.from_bytes(ents[o : o + 4], "little") != 0xFFFFFFFF
)
for i, t in enumerate(all_teams):
    e = bytearray(M.ENT)
    e[0:4] = t.to_bytes(4, "little")
    eid += 1
    e[4:8] = eid.to_bytes(4, "little")
    M.set_ent_cid(e, cid)
    e[M.E_ORDER] = i + 1
    ents.extend(e)

entry = ",".join(
    "%d:%d" % (rid, pos) for rid in (63040, 63041, 63042, 63043) for pos in range(1, 7)
)
line = "ccup %d ko=%d groups=4 group_size=6 qual=1 entry=%s name=CFU Shield Test" % (
    reg,
    ko_id,
    entry,
)
lines = [l for l in lines if not l.startswith("ccup 63071 ")]
lines.append(line)
for n, blob in (
    ("Competition", comp),
    ("CompetitionRegulation", regs),
    ("CompetitionEntry", ents),
):
    (db / (n + ".bin")).write_bytes(pesdb.wesys_pack(bytes(blob), heads[n]))
wf.write_text(ending.join(lines) + ending, encoding="utf-8")
Path(w.parent.parent / "modules" / "fl26world.txt").write_text(
    ending.join(lines) + ending, encoding="utf-8"
)
print("cid", cid, "reg", reg, "ko", ko_id, "teams", len(all_teams))
print("backup", bak)
