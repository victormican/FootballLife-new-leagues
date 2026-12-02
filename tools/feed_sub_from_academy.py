"""Fill the Sub national teams with real Academy players of the same nationality.

    python feed_sub_from_academy.py --world <world> [--apply]

Each Sub team has 26 generic players ("Afghanistan U15 02"...).  This replaces
those PlayerAssignment rows with Academy players of the same nationality and the
closest age, keeping the Academy club assignment: a youth international then has
his real club.  A team is only rewritten when 26 players are available; otherwise
it is left as it is.  Dry run by default.
"""

import argparse, collections, os, re, shutil, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pesdb, playeredit as E

A = 16


def load(db, n):
    return pesdb.wesys_unpack(open(os.path.join(db, n + ".bin"), "rb").read())


def pos_of(rec):
    return E.getf(rec, "Registered Position")


def age_of(rec):
    return E.getf(rec, "Age")


def nat_of(rec):
    return E.getf(rec, "Nationality")


def fits(age, a):
    return (
        (age == 15 and a <= 16)
        or (age == 17 and 16 <= a <= 18)
        or (age == 20 and 18 <= a <= 21)
        or (age == 23 and 19 <= a <= 23)
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    db = os.path.join(a.world, "common", "etc", "pesdb")
    pl = load(db, "Player")
    asg = bytearray(load(db, "PlayerAssignment"))
    ents = pesdb.entry_rows(load(db, "CompetitionEntry"))
    regs = pesdb.reg_rows(load(db, "CompetitionRegulation"))
    academy_comps = {
        r["comp"]
        for r in regs
        if r["name"]
        and re.search(r"U17|U19", r["name"], re.I)
        and 1284 <= r["comp"] <= 1319
    }
    academy_teams = {e["team"] for e in ents if e["comp"] in academy_comps}
    pool = collections.defaultdict(list)
    seen = set()
    for o in range(0, len(asg), A):
        _eid, pid, tid, _pack = struct.unpack_from("<IIII", asg, o)
        if tid not in academy_teams or pid in seen:
            continue
        seen.add(pid)
        rec = pl[pid * 312 : pid * 312 + 312]
        if len(rec) < 312:
            continue
        pool[nat_of(rec)].append((pid, age_of(rec), pos_of(rec)))
    # Sub teams and their assignments
    wf = os.path.join(a.world, "fl26world.txt")
    lines = open(wf, encoding="utf-8-sig", errors="replace").read().splitlines()
    conf = next(l for l in lines if l.startswith("confgroups "))
    groups = {
        int(x): int(y)
        for x, y in re.findall(
            r"(\d+):(\d+)", re.search(r"\bslots=([^ ]*)", conf).group(1)
        )
    }
    teams = collections.defaultdict(list)
    for o in range(0, len(asg), A):
        _eid, pid, tid, pack = struct.unpack_from("<IIII", asg, o)
        teams[tid].append((o, pid, pack))
    rows = []
    for line in lines:
        m = re.search(
            r"\bcid=(\d+)\b.*\bcountry=(\d+)\b.*\bslot=(\d+)\b.*\bname=(.*)$", line
        )
        if not m:
            continue
        cid, ctry, slot, name = (
            int(m.group(1)),
            int(m.group(2)),
            int(m.group(3)),
            m.group(4),
        )
        if groups.get(slot) != 10:
            continue
        am = re.search(r"Sub-(15|17|20|23)$", name)
        if not am:
            continue
        tid = next((e["team"] for e in ents if e["comp"] == cid), None)
        if tid is None or len(teams.get(tid, [])) < 26:
            continue
        rows.append((ctry, int(am.group(1)), tid, name))
    used = set()
    filled = 0
    for ctry, age, tid, name in sorted(rows):
        avail = [p for p in pool.get(ctry, []) if p[0] not in used]
        fit = [p for p in avail if fits(age, p[1])]
        pick = fit[:26]
        if len(pick) < 26:
            pick += [p for p in avail if p not in pick][: 26 - len(pick)]
        if len(pick) < 26:
            continue
        # three keepers first, then the rest
        gk = [p for p in pick if p[2] == "GK"][:3]
        rest = [p for p in pick if p not in gk]
        pick = gk + rest[: 26 - len(gk)]
        used.update(p[0] for p in pick)
        filled += 1
        print("FILL", name, "country", ctry, "age", age, "team", tid)
        if a.apply:
            for (o, oldpid, pack), (pid, _age, _pos) in zip(teams[tid], pick):
                struct.pack_into("<I", asg, o + 4, pid)
    print("Sub teams filled:", filled, "players used:", len(used))
    if not a.apply:
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(a.world), "sub-academy-" + stamp)
    os.makedirs(backup, exist_ok=True)
    shutil.copy2(
        os.path.join(db, "PlayerAssignment.bin"),
        os.path.join(backup, "PlayerAssignment.bin"),
    )
    path = os.path.join(db, "PlayerAssignment.bin")
    header = open(path, "rb").read()[:3]
    open(path, "wb").write(pesdb.wesys_pack(bytes(asg), header))
    print("written", backup)


if __name__ == "__main__":
    main()
