r"""python add_copa_brasil_126.py --world <livecpk world> [--db <pesdb>] [--dry] [--no-module]

Copa do Brasil 2026/27 with the real 126 clubs, in the two phases the engine can hold:

  * 12 regional cups (10 of 9 clubs, 2 of 8 = 106), single-match knockouts with byes,
    fed by the top places of the 24 state leagues (two states a cup); their 12 champions
    go through;
  * the final 32: the 20 clubs of the Brasileirao Serie A plus the 12 regional champions,
    a single-match knockout (round of 32 to the final) in the shipped Copa do Brasil
    competition 24 / regulation 31.

The 12 regional cups are new competitions 3060-3071 on regulations 266-277 (reg = ko, inside
the 176..1023 range fl26swiss reserves for single-match cups, shaped as the FA Cup row 23 with
one match a round, so 9-club brackets are allowed).  The final replaces regulation 31 with the
same FA Cup shape of 32 clubs and rewrites the competition's entries; its ccup line takes the
Serie A places as from=29:252:<pos>:l and the 12 champions as from=<regional>:53:0:w.  A
champion that is already in the field (a Serie A club that won its regional cup) gives its
place to the final's loser, as the engine already does for the World Cup play-offs.

Places asked from a state league are capped to the clubs it has (Amazonas 4, Roraima 7,
Rondonia 6, Parana 6), so no regional cup asks for a place that cannot exist."""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E
import pesdb

M.CID_WIDE = True
# (name, [(state league regulation, places), ...]); 10 x 9 + 2 x 8 = 106
REGIONAIS = [
    ("Fase Regional 1", [(1567, 5), (1569, 4)]),  # Acre + Amapa
    ("Fase Regional 2", [(1570, 4), (1588, 4)]),  # Amazonas + Roraima
    ("Fase Regional 3", [(1580, 5), (1593, 4)]),  # Para + Tocantins
    ("Fase Regional 4", [(1587, 4), (1577, 4)]),  # Rondonia + Mato Grosso
    ("Fase Regional 5", [(1573, 5), (1575, 4)]),  # Brasilia + Goias
    ("Fase Regional 6", [(1578, 5), (1579, 4)]),  # Mato Grosso do Sul + Minas Gerais
    ("Fase Regional 7", [(1571, 5), (1591, 4)]),  # Bahia + Sergipe
    ("Fase Regional 8", [(1583, 5), (1581, 4)]),  # Pernambuco + Paraiba
    ("Fase Regional 9", [(1586, 5), (1584, 4)]),  # Rio Grande do Norte + Piaui
    ("Fase Regional 10", [(1576, 5), (1568, 4)]),  # Maranhao + Alagoas
    ("Fase Regional 11", [(1574, 5), (1582, 4)]),  # Espirito Santo + Parana
    ("Fase Regional 12", [(1589, 5), (1590, 4)]),  # Rio Grande do Sul + Santa Catarina
]

SERIE_A = 29
FINAL_CID, FINAL_REG = 24, 31
BASE_COMP, BASE_KO = 3060, 266
OLD_KO = 58340
LIKE = 23
SRC_COMP = 24
FA_CUP = 23

REGIONAL_DAYS = (63, 70, 77, 84)
FINAL_DAYS = (154, 160, 166, 172, 178)


def regional_line(i, name, pairs):
    entry = ",".join("%d:%d" % (lg, p) for lg, k in pairs for p in range(1, k + 1))
    ko = BASE_KO + i
    return (
        "ccup %d ko=%d groups=0 entry=%s like=%d draw=byes fill=60 "
        "days=%s name=Copa do Brasil - %s"
        % (ko, ko, entry, LIKE, ",".join(str(d) for d in REGIONAL_DAYS), name)
    )


def final_line():
    frm = []
    for i in range(12):
        frm.append("29:252:%d:l" % i)
        frm.append("%d:53:0:w" % (BASE_KO + i))
    for i in range(12, 20, 2):
        frm.append("29:252:%d:l" % i)
        frm.append("29:252:%d:l" % (i + 1))
    entry = ",".join(["0:0"] * 32)
    return (
        "ccup %d ko=%d groups=0 entry=%s from=%s fill=150 days=%s name=Copa do Brasil"
        % (
            FINAL_REG,
            FINAL_REG,
            entry,
            ",".join(frm),
            ",".join(str(d) for d in FINAL_DAYS),
        )
    )


def all_lines():
    out = []
    for i, (name, pairs) in enumerate(REGIONAIS):
        out.append(regional_line(i, name, pairs))
    out.append(final_line())
    return out


def edit_world(path, dry):
    lines = all_lines()
    if dry:
        return lines
    drop = tuple(
        ("ccup %d " % (OLD_KO + i)).encode() for i in range(len(REGIONAIS))
    ) + tuple(("ccup %d " % (BASE_KO + i)).encode() for i in range(len(REGIONAIS)))
    tmp = path.with_suffix(path.suffix + ".new")
    seen = 0
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(drop) or s.startswith(b"ccup 31 "):
                continue
            dst.write(s + ending)
            if s.startswith(b"ccup 2900 "):
                for n in lines:
                    dst.write(n.encode() + ending)
                seen += 1
    if not seen:
        tmp.unlink()
        raise SystemExit("no ccup 2900 anchor in %s" % path)
    os.replace(tmp, path)
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--db")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--no-module", action="store_true")
    a = ap.parse_args()
    world = Path(a.world)
    db = Path(a.db) if a.db else world / "common" / "etc" / "pesdb"
    comp = M.load(str(db), "Competition.bin")
    regs = M.load(str(db), "CompetitionRegulation.bin")
    ents = M.load(str(db), "CompetitionEntry.bin")
    C = [
        bytearray(comp[i * M.COMP : (i + 1) * M.COMP])
        for i in range(len(comp) // M.COMP)
    ]
    R = [
        bytearray(regs[i * M.REG : (i + 1) * M.REG]) for i in range(len(regs) // M.REG)
    ]
    by = {E.rid(r): r for r in R}
    if FA_CUP not in by:
        raise SystemExit("no FA Cup regulation %d to copy" % FA_CUP)
    if FINAL_REG not in by:
        raise SystemExit("no native Copa do Brasil regulation %d" % FINAL_REG)
    rows = pesdb.entry_rows(ents)
    listed = {}
    for r in rows:
        listed.setdefault(r["comp"], []).append((r["raw"][9], r["team"]))
    for c in listed:
        listed[c].sort()

    def clubs_of(cid, n):
        pool = [t for _o, t in listed.get(cid, [])]
        out = []
        k = 0
        while len(out) < n and k < n + len(pool):
            t = pool[k % len(pool)] if pool else 0
            if t and t not in out:
                out.append(t)
            k += 1
        return out

    cid_of_reg = {E.rid(r): M.reg_cid(r) for r in R}

    if a.dry:
        print("dry: Copa do Brasil 126")
        for i, (name, pairs) in enumerate(REGIONAIS):
            n = sum(k for _lg, k in pairs)
            print(
                "regional %2d: comp %d reg %d, %d clubs, %s"
                % (i + 1, BASE_COMP + i, BASE_KO + i, n, name)
            )
        print("final: comp %d reg %d, 32 clubs" % (FINAL_CID, FINAL_REG))
        for l in all_lines():
            print(l)
        return 0

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("copa-brasil-126-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))

    # drop an earlier attempt (regs 58340.., the same competitions and their entries)
    old_cids = set(range(BASE_COMP, BASE_COMP + len(REGIONAIS)))
    C = [c for c in C if M.comp_cid(c) not in old_cids]
    R = [r for r in R if E.rid(r) not in set(range(OLD_KO, OLD_KO + len(REGIONAIS)))]
    rows = [r for r in rows if r["comp"] not in old_cids]
    by = {E.rid(r): r for r in R}

    def new_comp(cid, code):
        src = next(c for c in C if M.comp_cid(c) == SRC_COMP)
        c = bytearray(src)
        M.set_comp_cid(c, cid)
        M.put(c, M.CODE_OFF, code, M.COMP - M.CODE_OFF)
        C.append(c)

    def new_reg(src, rid, cid, teams, name):
        r = bytearray(by[src])
        r[M.R_BELOW : M.R_BELOW + 2] = bytes(2)
        r[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
        M.set_reg_cid(r, cid)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | teams
        M.put_names(r, 0, name)
        for k, row in enumerate(R):
            if E.rid(row) == rid:
                R[k] = r
                by[rid] = r
                return
        R.append(r)
        by[rid] = r

    for i, (name, pairs) in enumerate(REGIONAIS):
        cid, ko = BASE_COMP + i, BASE_KO + i
        n = sum(k for _lg, k in pairs)
        new_comp(cid, "FL_CBR%02d" % (i + 1))
        new_reg(FA_CUP, ko, cid, n, "Copa do Brasil - " + name)
        for lg, k in pairs:
            if k > (by[lg][M.R_TEAMS] & 0x3F):
                print("WARN league %d has no place %d" % (lg, k))

    new_reg(FA_CUP, FINAL_REG, FINAL_CID, 32, "Copa do Brasil")

    # entries: the final's 32, the 12 regionals'.  Old rows of these competitions go.
    new_cids = {FINAL_CID} | {BASE_COMP + i for i in range(len(REGIONAIS))}
    keep = [r for r in rows if r["comp"] not in new_cids]
    eid = max(int.from_bytes(r["raw"][4:8], "little") for r in rows) + 1
    out = []
    sa = clubs_of(cid_of_reg.get(SERIE_A, 0), 20)

    def add_entries(cid, teams):
        nonlocal eid
        for k, t in enumerate(teams):
            e = pesdb.entry_pack(t, eid, cid, k + 1)
            eid += 1
            out.append(e)

    final_teams = list(sa)
    for i, (name, pairs) in enumerate(REGIONAIS):
        pool = clubs_of(cid_of_reg.get(pairs[0][0], 0), 1)
        final_teams.append(pool[0] if pool else 0)
    add_entries(FINAL_CID, final_teams)
    for i, (name, pairs) in enumerate(REGIONAIS):
        teams = []
        for lg, k in pairs:
            teams += clubs_of(cid_of_reg.get(lg, 0), k)
        add_entries(BASE_COMP + i, teams)
    tail = b"".join(bytes(r["raw"]) for r in keep) + b"".join(out)
    M.write_tables(str(db.parent.parent.parent), b"".join(C), b"".join(R), tail)
    print("comps %d regs %d entries %d" % (len(C), len(R), len(tail) // M.ENT))

    edited = edit_world(world / "fl26world.txt", False)
    print(world / "fl26world.txt", "edited", edited)
    live = world / "fl26world.txt"
    mod = Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt")
    if not a.no_module and mod.exists():
        shutil.copy2(live, mod)
        import hashlib

        h1 = hashlib.sha256(live.read_bytes()).hexdigest()
        h2 = hashlib.sha256(mod.read_bytes()).hexdigest()
        print("module copied", h1 == h2, h1)
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
