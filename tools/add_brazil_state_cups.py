r"""python add_brazil_state_cups.py --world <livecpk world> [--db <pesdb>] [--dry]

Create the missing Brazilian state cups (24: every state whose cup is not
already in the world) with eight clubs in two groups and a four-club
knockout, and the regional Copa Verde with sixteen clubs in four groups.
The entries are the top eight places of each state league, so no club is
repeated as a fixed copy; the existing Copa Paulista, Copa Rio and Copa
Fares Lopes are left alone.
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
# (name, state league regulation, code)
STATES = [
    ("Copa Acre", 1567, "FL_COPA_AC"),
    ("Copa Alagoas", 1568, "FL_COPA_AL"),
    ("Copa Amapá", 1569, "FL_COPA_AP"),
    ("Copa Amazonas", 1570, "FL_COPA_AM"),
    ("Copa Bahia", 1571, "FL_COPA_BA"),
    ("Copa Brasília", 1573, "FL_COPA_DF"),
    ("Copa Espírito Santo", 1574, "FL_COPA_ES"),
    ("Copa Goiás", 1575, "FL_COPA_GO"),
    ("Copa Maranhão", 1576, "FL_COPA_MA"),
    ("Copa Mato Grosso", 1577, "FL_COPA_MT"),
    ("Copa Mato Grosso do Sul", 1578, "FL_COPA_MS"),
    ("Copa Minas Gerais", 1579, "FL_COPA_MG"),
    ("Copa Pará", 1580, "FL_COPA_PA"),
    ("Copa Paraíba", 1581, "FL_COPA_PB"),
    ("Copa Paraná", 1582, "FL_COPA_PR"),
    ("Copa Pernambuco", 1583, "FL_COPA_PE"),
    ("Copa Piauí", 1584, "FL_COPA_PI"),
    ("Copa Rio Grande do Norte", 1586, "FL_COPA_RN"),
    ("Copa Rondônia", 1587, "FL_COPA_RO"),
    ("Copa Roraima", 1588, "FL_COPA_RR"),
    ("Copa FGF", 1589, "FL_COPA_RS"),
    ("Copa Santa Catarina", 1590, "FL_COPA_SC"),
    ("Copa Sergipe", 1591, "FL_COPA_SE"),
    ("Copa Tocantins", 1593, "FL_COPA_TO"),
]
SRC_MASTER, SRC_ROW1, SRC_ROW2, SRC_KO, SRC_COMP = 2122, 3146, 4170, 2124, 1664
VERDE = ("Copa Verde", 2900, 58230, 3059, "FL_COPA_VERDE")
VERDE_ENTRY = (
    "1567:1,1569:1,1570:1,1580:1,1587:1,1588:1,1593:1,1573:1,"
    "1575:1,1577:1,1578:1,1580:2,1575:2,1577:2,1578:2,1573:2"
)


def state_line(master, ko, league, name):
    entry = ",".join("%d:%d" % (league, p) for p in range(1, 9))
    return (
        "ccup %d ko=%d groups=2 group_size=4 qual=2 entry=%s national=1 order=1 "
        "fill=196 gdays=199,206,213 days=220,227,234 name=%s"
        % (master, ko, entry, name)
    )


def verde_line():
    _, master, ko, _, _ = VERDE
    return (
        "ccup %d ko=%d groups=4 group_size=4 qual=2 entry=%s national=1 order=1 "
        "fill=60 days=63,70,77,84,91,98 name=Copa Verde" % (master, ko, VERDE_ENTRY)
    )


def all_lines():
    out = []
    for i, (name, league, _code) in enumerate(STATES):
        master, ko, cid = 2750 + 4 * i, 58200 + i, 3035 + i
        out.append(state_line(master, ko, league, name))
    out.append(verde_line())
    return out


def edit_world(path, dry):
    lines = all_lines()
    if dry:
        return lines
    tmp = path.with_suffix(path.suffix + ".new")
    prefix = tuple(
        ("ccup %d " % (2750 + 4 * i)).encode() for i in range(len(STATES))
    ) + (b"ccup 2900 ",)
    seen = 0
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(prefix):
                continue
            dst.write(s + ending)
            if s.startswith(b"ccup 2218 "):
                for n in lines:
                    dst.write(n.encode() + ending)
                seen += 1
    if not seen:
        tmp.unlink()
        raise SystemExit("no ccup 2218 anchor in %s" % path)
    os.replace(tmp, path)
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--db")
    ap.add_argument("--dry", action="store_true")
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
    for rid in (
        SRC_MASTER,
        SRC_ROW1,
        SRC_ROW2,
        SRC_KO,
        2117,
        3141,
        4165,
        5189,
        6213,
        2119,
    ):
        if rid not in by:
            raise SystemExit("the template regulation %d is missing" % rid)
    if a.dry:
        print("dry: Brazilian state cups")
        for l in all_lines():
            print(l)
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("brazil-state-cups-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))

    def new_comp(src_cid, cid, code):
        src = next(c for c in C if M.comp_cid(c) == src_cid)
        c = bytearray(src)
        M.set_comp_cid(c, cid)
        M.put(c, M.CODE_OFF, code, M.COMP - M.CODE_OFF)
        C.append(c)

    def new_reg(src, rid, cid, teams, name, group=None, parent=None):
        r = bytearray(by[src])
        r[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
        M.set_reg_cid(r, cid)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | teams
        if group is not None:
            r[0x0A] = group
        if parent is not None:
            r[0x06:0x08] = parent.to_bytes(2, "little")
        M.put_names(r, 0, name)
        R.append(r)

    for i, (name, _league, code) in enumerate(STATES):
        master, ko, cid = 2750 + 4 * i, 58200 + i, 3035 + i
        if master in by:
            continue
        new_comp(SRC_COMP, cid, code)
        new_reg(SRC_MASTER, master, cid, 8, name)
        new_reg(SRC_ROW1, master + 1024, cid, 4, name, group=0, parent=master)
        new_reg(SRC_ROW2, master + 2048, cid, 4, name, group=1, parent=master)
        new_reg(SRC_KO, ko, cid, 4, name)
    name, master, ko, cid, code = VERDE
    if master not in by:
        new_comp(1663, cid, code)
        new_reg(2117, master, cid, 16, name)
        for g, src in enumerate((3141, 4165, 5189, 6213)):
            new_reg(src, master + 1024 * (g + 1), cid, 4, name, group=g, parent=master)
        new_reg(2119, ko, cid, 8, name)
    M.write_tables(str(db.parent.parent.parent), b"".join(C), b"".join(R), ents)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "edited", edit_world(p, False))
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
