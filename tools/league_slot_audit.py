"""Audit every league line against its slot serving and its real entries (read-only)."""

import collections
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, "tools")
import pesdb
import mkleague as M

M.CID_WIDE = True
w = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica")
db = w / "common/etc/pesdb"
lines = (w / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
served = set()
for l in lines:
    m = re.match(r"^serveslot\s+(\d+)\s+(\d+)", l)
    if m:
        served.add(int(m.group(1)))
ents = pesdb.entry_rows(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes()))
teams = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
tids = {
    int.from_bytes(teams[o + 8 : o + 12], "little") for o in range(0, len(teams), 1532)
}
by = collections.defaultdict(list)
for r in ents:
    if r["team"] not in (0, 0xFFFFFFFF):
        by[r["comp"]].append(r["team"])

rows = []
for l in lines:
    if not l.startswith("league "):
        continue
    slot = int(re.search(r"\bslot=(\d+)", l)[1])
    cid = int(re.search(r"\bcid=(\d+)", l)[1])
    rid = int(l.split()[1])
    clubs = int(re.search(r"\bclubs=(\d+)", l)[1])
    actual = len(by[cid])
    name = l.rsplit("name=", 1)[-1]
    missing = sum(1 for t in by[cid] if t not in tids)
    rows.append(
        dict(
            slot=slot,
            rid=rid,
            cid=cid,
            name=name,
            clubs=clubs,
            actual=actual,
            missing=missing,
            served="yes" if slot in served else "no",
            band=(
                "native"
                if slot <= 123
                else "123-361"
                if slot <= 361
                else "362-1841"
                if slot <= 1841
                else "1842-2047"
            ),
        )
    )

out = Path("docs/research/fl27-league-slot-audit-20261203")
out.mkdir(parents=True, exist_ok=True)
with open(out / "leagues.csv", "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    wr.writeheader()
    wr.writerows(rows)

summary = collections.Counter()
for r in rows:
    summary[(r["band"], r["served"])] += 1
print("leagues", len(rows))
print(
    "data mismatches clubs!=actual", sum(1 for r in rows if r["clubs"] != r["actual"])
)
print("missing teams", sum(r["missing"] for r in rows))
for k, v in sorted(summary.items()):
    print(k, v)
unserved = [r for r in rows if r["served"] == "no"]
print("unserved", len(unserved), "| served", len(rows) - len(unserved))

doc = [
    "# FL27 - auditoria de ligas vs slot servido (2026-12-03)",
    "",
    "Read-only. Cada `league`: `clubs=` vs entradas reales, equipos validos, y si su slot",
    "esta en `serveslot` (fl26clubs lo sirve desde regulacion).",
    "",
    "- Ligas: **%d**" % len(rows),
    "- `clubs=` != real: **%d**" % sum(1 for r in rows if r["clubs"] != r["actual"]),
    "- Entradas a equipo inexistente: **%d**" % sum(r["missing"] for r in rows),
    "- Slots servidos: **%d** / sin servir: **%d**"
    % (len(rows) - len(unserved), len(unserved)),
    "",
    "| banda | servido | sin servir |",
    "|---|---:|---:|",
]
for band in ("native", "123-361", "362-1841", "1842-2047"):
    doc.append(
        "| %s | %d | %d |" % (band, summary[(band, "yes")], summary[(band, "no")])
    )
doc += [
    "",
    "CSV: `docs/research/fl27-league-slot-audit-20261203/leagues.csv`.",
    "Las bandas `native`/`123-361` las llena el juego; las custom (`>361`) son las candidatas",
    "a lista vieja si no estan en `serveslot`. No se modifico nada.",
]
Path("docs/research/fl27-league-slot-audit-20261203.md").write_text(
    "\n".join(doc) + "\n", encoding="utf-8"
)
print("doc written")
