import collections
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, "tools")
import mkleague as M
import pesdb

M.CID_WIDE = True
w = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica")
db = w / "common/etc/pesdb"
lines = (w / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
comp = pesdb.wesys_unpack((db / "Competition.bin").read_bytes())
regs = pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
regcid = {}
for o in range(0, len(regs), M.REG):
    regcid[int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")] = M.reg_cid(
        regs, o
    )
conf = {M.comp_cid(comp, o): comp[o + 6] & 7 for o in range(0, len(comp), M.COMP)}
CONF = {2: "UEFA", 3: "AFC", 4: "CONMEBOL", 5: "CAF", 6: "CONCACAF", 7: "OFC"}
rows = []
for l in lines:
    if not l.startswith("ccup "):
        continue
    rid = int(l.split()[1])
    cid = regcid.get(rid)
    name = l.split("name=", 1)[1] if "name=" in l else "(sin nombre)"
    groups = int(re.search(r"\bgroups=(\d+)", l)[1]) if "groups=" in l else None
    rows.append(
        dict(
            rid=rid,
            cid=cid,
            conf=CONF.get(conf.get(cid), "?"),
            name=name,
            groups=groups,
            cupmode="national=1" in l,
            line=l[:120],
        )
    )
out = Path("docs/research/fl27-cups-inventory-20261203")
out.mkdir(parents=True, exist_ok=True)
with open(out / "ccups.csv", "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    wr.writeheader()
    wr.writerows(rows)
print("ccups", len(rows))
by = collections.Counter((r["conf"], r["cupmode"]) for r in rows)
for k, v in sorted(by.items()):
    print(k, v)
for r in rows:
    print(r["conf"], r["groups"], r["name"])
