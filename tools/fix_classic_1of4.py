"""Make Classic Clubs 1/4 show as a child row and give the Classics subdivisions the group logo."""

import collections
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, "tools")
import mkleague as M
import pesdb
import selection_emblems as e

M.CID_WIDE = True
w = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica")
db = w / "common/etc/pesdb"
wf = w / "fl26world.txt"
text = wf.read_text(encoding="utf-8-sig")
ending = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()
conf_i = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
conf = lines[conf_i]
slots = {}
m = re.search(r"\bslots=([^ ]*)", conf)
for p in m.group(1).split(","):
    a, b = p.split(":", 1)
    slots[int(a)] = int(b)
src = 3160
src_teams = []
for o in range(
    0, len(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())), 12
):
    pass
raw = bytearray(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes()))
for o in range(0, len(raw), M.ENT):
    r = pesdb.entry_rows(raw[o : o + M.ENT])[0]
    if r["comp"] == src and r["team"] not in (0, 0xFFFFFFFF):
        src_teams.append(r["team"])
print("source teams", len(src_teams))
assert len(src_teams) == 30
used_slots = {int(x[1]) for l in lines for x in re.finditer(r"\bslot=(\d+)", l)} | set(
    slots
)
slot = next(s for s in range(1908, 2048) if s not in used_slots)
comp = bytearray(pesdb.wesys_unpack((db / "Competition.bin").read_bytes()))
regs = bytearray(pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes()))
ents = bytearray(raw)
cid_next = max(M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)) + 1
rid_next = (
    max(
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), M.REG)
    )
    + 1
)
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups") / ("classic-1of4-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
for n in ("Competition", "CompetitionRegulation", "CompetitionEntry"):
    shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
shutil.copy2(wf, bak / "fl26world.txt")

M.add_league(
    comp,
    regs,
    ents,
    cid_next,
    rid_next,
    M.enc_region(222),
    "Classic Clubs 1/4",
    "FL_CC14",
    src_teams,
    quiet=True,
    tier=1,
)
for o in range(0, len(regs), M.REG):
    if M.reg_cid(regs, o) == cid_next:
        rec = bytearray(regs[o : o + M.REG])
        M.set_tier(rec, 1)
        regs[o : o + M.REG] = rec
        break
lines.append(
    "league %d cid=%d region=222 country=0 conf=0 slot=%d tier=0 promote=0 demote=0 "
    "clubs=%d legs=1 kickoff=166 name=Classic Clubs 1/4"
    % (rid_next, cid_next, slot, len(src_teams))
)
m = re.search(r"\bslots=([^ ]*)", conf)
pairs = [p for p in m.group(1).split(",") if p]
pairs.append("%d:12" % slot)
lines[conf_i] = conf[: m.start(1)] + ",".join(pairs) + conf[m.end(1) :]
lines.append("serveslot %d %d" % (slot, rid_next))

# emblems: every Classics subdivision gets the group logo (9917), not a country flag
sym = w / "common/render/symbol/emblemLc"
src_files = sorted(sym.glob("emb_9917_*.png"))
made = 0
for cid in list(range(3160, 3170)) + [cid_next]:
    for s in src_files:
        dst = sym / s.name.replace("9917", str(cid))
        shutil.copy2(s, dst)
        made += 1
for n, blob in (
    ("Competition", comp),
    ("CompetitionRegulation", regs),
    ("CompetitionEntry", ents),
):
    (db / (n + ".bin")).write_bytes(
        pesdb.wesys_pack(bytes(blob), (db / (n + ".bin")).read_bytes()[:3])
    )
wf.write_text(ending.join(lines) + ending, encoding="utf-8")
mod = w.parent.parent / "modules" / "fl26world.txt"
shutil.copy2(wf, mod)
print("new cid", cid_next, "slot", slot, "emblems", made, "backup", bak)
