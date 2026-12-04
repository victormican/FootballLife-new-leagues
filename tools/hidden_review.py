"""Read-only classification of hidden competitions (no `league` line) into 5 buckets."""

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
text = (w / "fl26world.txt").read_text(encoding="utf-8-sig")
lines = text.splitlines()
world = {int(re.search(r"\bcid=(\d+)", l)[1]) for l in lines if l.startswith("league ")}
ents = pesdb.entry_rows(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes()))
regs_raw = pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
comp_raw = pesdb.wesys_unpack((db / "Competition.bin").read_bytes())
teams = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
tids = {
    int.from_bytes(teams[o + 8 : o + 12], "little") for o in range(0, len(teams), 1532)
}

by_comp = collections.defaultdict(list)
for r in ents:
    if r["team"] not in (0, 0xFFFFFFFF):
        by_comp[r["comp"]].append(r["team"])

# regulation info per cid
reg = {}
for o in range(0, len(regs_raw), M.REG):
    cid = M.reg_cid(regs_raw, o)
    if cid not in reg:
        name = (
            regs_raw[o + M.R_NAME : o + M.R_NAME + 70]
            .split(b"\0")[0]
            .decode("utf-8", "replace")
            .strip()
        )
        rtype = regs_raw[o + M.R_TYPE]
        reg.setdefault(
            cid,
            (
                name,
                rtype,
                int.from_bytes(regs_raw[o + M.R_TEAMS], "little")
                if False
                else regs_raw[o + M.R_TEAMS] & 0x3F,
            ),
        )


# names
def regname(cid):
    return reg.get(cid, ("", None, 0))[0]


# duplicate detection vs visible
name_of_visible = collections.defaultdict(list)
for c in world:
    nm = regname(c).strip().lower()
    if nm:
        name_of_visible[nm].append(c)
set_of_visible = {}
for c in world:
    set_of_visible.setdefault(frozenset(by_comp[c]), []).append(c)

CUP_KEYS = (
    "ccup",
    "kcup",
    "poff",
    "qround",
    "cupdraw",
    "stcup",
    "lpre",
    "lphase",
    "kcup",
    "serveslot",
    "confsub",
    "confsubnames",
    "jline",
    "xline",
    "rtie",
    "reserve",
)
POOL_KEYS = (
    "nopool",
    "fans",
    "fansx",
    "nationals",
    "gsplit",
    "ghome",
    "rgroup",
    "rhome",
    "rmap",
)


def referenced(cid, keys):
    pat = re.compile(r"(?<!\d)" + str(cid) + r"(?!\d)")
    out = set()
    for l in lines:
        k = l.split()[0] if l.strip() else ""
        if k in keys and pat.search(l):
            out.add(k)
    return sorted(out)


all_cids = {M.comp_cid(comp_raw, o) for o in range(0, len(comp_raw), M.COMP)} | set(
    by_comp
)
hidden = sorted(all_cids - world)
rows = []
for cid in hidden:
    ts = set(by_comp[cid])
    nm = regname(cid).strip()
    dup_name = name_of_visible.get(nm.lower(), []) if nm else []
    dup_set = set_of_visible.get(frozenset(ts), [])
    duplicated = bool(dup_name or dup_set)
    fase = referenced(cid, CUP_KEYS)
    pool = referenced(cid, POOL_KEYS)
    orphan = (
        (not by_comp[cid])
        or (not ts.issubset(tids))
        or (not nm and reg.get(cid) is None)
    )
    # priority
    if orphan:
        cat = "orphan"
    elif duplicated:
        cat = "duplicado oculto"
    elif fase:
        cat = "fase/copa"
    elif pool:
        cat = "runtime pool"
    else:
        cat = "contenido valido oculto"
    rows.append(
        dict(
            cid=cid,
            name=nm,
            clubs=len(by_comp[cid]),
            type=reg.get(cid, ("", None, 0))[1],
            dup_name=",".join(map(str, dup_name)),
            dup_set=",".join(map(str, dup_set)),
            fase=",".join(fase),
            pool=",".join(pool),
            orphan=orphan,
            cid_lt_256=cid < 256,
            category=cat,
        )
    )

# runtime pool is a separate tag, not a 6th category: re-tag pool ones not otherwise categorized
for r in rows:
    if r["category"] == "contenido valido oculto" and r["pool"]:
        r["category"] = "runtime pool"

out = Path("docs/research/fl27-hidden-review-20261203")
out.mkdir(parents=True, exist_ok=True)
order = [
    "contenido valido oculto",
    "duplicado oculto",
    "fase/copa",
    "orphan",
    "runtime pool",
]
for cat in order:
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", cat)
    with open(out / (safe + ".csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows([r for r in rows if r["category"] == cat])
counts = collections.Counter(r["category"] for r in rows)
print("hidden total", len(rows))
print(dict(counts))

doc = [
    "# FL27 - revisión read-only de ocultas (2026-12-03)",
    "",
    "Competiciones con entradas y sin línea `league`. No se modifica nada.",
    "",
    "Categorías (una por competición, prioridad orphan > duplicado > fase/copa > runtime pool > contenido válido;",
    "`pool` re-tag `runtime pool`):",
    "",
]
for cat in order:
    doc.append("- **%s**: %d" % (cat, counts.get(cat, 0)))
doc += [
    "",
    "CSV por categoría en `docs/research/fl27-hidden-review-20261203/`.",
    "",
    "Nota honesta: `runtime pool` = referencia a `nopool/fans/fansx/nationals/gsplit/ghome/rgroup/rhome/rmap`,",
    "no contaminación medida en juego. `fase/copa` = referenciada por `ccup/kcup/poff/qround/cupdraw/stcup/lpre/lphase/serveslot/confsub`.",
    "`duplicado` = mismo nombre visible o mismo set de equipos. `orphan` = sin entradas/equipo/regulación.",
    "",
    "No fusionar ni hacer visible sin revisar referencias.",
]
Path("docs/research/fl27-hidden-review-20261203.md").write_text(
    "\n".join(doc) + "\n", encoding="utf-8"
)
print("escrito", out, "y doc")
