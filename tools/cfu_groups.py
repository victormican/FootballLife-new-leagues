import collections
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
regcid = {}
for o in range(0, len(regs), M.REG):
    regcid[int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")] = M.reg_cid(
        regs, o
    )
by = collections.defaultdict(list)
for r in pesdb.entry_rows(ents):
    if r["team"] not in (0, 0xFFFFFFFF):
        by[r["comp"]].append((r["rowid"], r["team"]))

source_rids = [324, 975, 487, 974, 494, 969, 496, 968]
teams = []
for rid in source_rids:
    cid = regcid[rid]
    rows = sorted(by[cid])
    teams.extend(t for _o, t in rows[:3])
print("teams", len(teams))
assert len(teams) == 24 and len(set(teams)) == 24

used_cid = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
used_reg = {
    int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
    for o in range(0, len(regs), M.REG)
}
used_slots = {int(m[1]) for l in lines for m in re.finditer(r"\bslot=(\d+)", l)}
cid = next(c for c in range(3180, 3200) if c not in used_cid)
rid = next(r for r in range(63020, 63100) if r not in used_reg)
slot = next(s for s in range(2000, 2048) if s not in used_slots)
print("ids", cid, rid, slot)

stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("cfu-shield-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
for n in ("Competition", "CompetitionRegulation", "CompetitionEntry"):
    shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
shutil.copy2(wf, bak / "fl26world.txt")

groups = []
for g in range(4):
    chunk = teams[g * 6 : (g + 1) * 6]
    gname = "CFU Club Shield Group %s" % chr(ord("A") + g)
    M.add_league(
        comp,
        regs,
        ents,
        cid + g,
        rid + g,
        M.enc_region(222),
        gname,
        "FL_CFU%d" % g,
        chunk,
        quiet=True,
        tier=1,
    )
    lines.append(
        "league %d cid=%d region=222 country=0 conf=0 slot=%d tier=0 promote=0 "
        "demote=0 clubs=6 legs=1 kickoff=166 name=%s"
        % (rid + g, cid + g, slot + g, gname)
    )
    lines.append("serveslot %d %d" % (slot + g, rid + g))
    groups.append((cid + g, rid + g))
    print("group", g, gname, len(chunk))

for n, blob in (
    ("Competition", comp),
    ("CompetitionRegulation", regs),
    ("CompetitionEntry", ents),
):
    (db / (n + ".bin")).write_bytes(
        pesdb.wesys_pack(bytes(blob), (db / (n + ".bin")).read_bytes()[:3])
    )
wf.write_text(ending.join(lines) + ending, encoding="utf-8")
shutil.copy2(wf, w.parent.parent / "modules" / "fl26world.txt")
Path(bak / "groups.txt").write_text(
    "\n".join("%d %d" % g for g in groups), encoding="utf-8"
)
print("backup", bak)
