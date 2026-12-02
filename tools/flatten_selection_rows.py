"""Give each new selection row its own country id and flag, so the menu is flat.

    python flatten_selection_rows.py --world <world> [--apply]

Groups 6 (Oceania), 7 (No-FIFA) and 8 (CONIFA) hold one-team competitions.  Their
country ids were the real flags of countries that also own domestic leagues, so the
game grouped them under country folders (New Zealand 16, Northern Mariana 3...).
Each one-team row gets an unused country id, a copy of its flag and a Spanish name;
with the fl26confgroups flatten branch it is then shown directly.
"""

import argparse, os, re, shutil, struct, sys, time, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M, pesdb, mkcountryflag as CF

M.CID_WIDE = True
C, R, E = M.COMP, M.REG, M.ENT
NEW_BASE = 370


def load(db, n):
    d = open(os.path.join(db, n + ".bin"), "rb").read()
    return d[:3], bytearray(pesdb.wesys_unpack(d))


def write(db, n, h, b):
    open(os.path.join(db, n + ".bin"), "wb").write(pesdb.wesys_pack(bytes(b), h))


def pairs(conf, k):
    m = re.search(r"\b%s=([^ ]*)" % k, conf)
    return (
        [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", m.group(1))]
        if m
        else []
    )


def setp(conf, k, ps):
    m = re.search(r"\b%s=([^ ]*)" % k, conf)
    v = ",".join("%d:%d" % p for p in sorted(set(ps)))
    if not m:
        return conf + " " + k + "=" + v
    return conf[: m.start(1)] + v + conf[m.end(1) :]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    world, db = a.world, os.path.join(a.world, "common", "etc", "pesdb")
    wf = os.path.join(world, "fl26world.txt")
    th, team = load(db, "Team")
    rh, regs = load(db, "CompetitionRegulation")
    eh, ents = load(db, "CompetitionEntry")
    text = open(wf, encoding="utf-8-sig", newline="").read().replace("\r\n", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[ci]
    slots = pairs(conf, "slots")
    countries = pairs(conf, "countries")
    cm = next((i for i, l in enumerate(lines) if l.startswith("confnames ")), None)
    have = {}
    if cm is not None:
        for part in lines[cm][len("confnames ") :].split("|"):
            if ":" in part:
                k, v = part.split(":", 1)
                if k.strip().isdigit():
                    have[int(k)] = v
    used = {c for _s, c in countries} | set(have)
    nxt = NEW_BASE
    rows = []
    for i, line in enumerate(lines):
        if not line.startswith("league "):
            continue
        m = re.search(
            r"\bcid=(\d+)\b.*\bcountry=(\d+)\b.*\bslot=(\d+)\b.*\bclubs=(\d+)\b.*\bname=(.*)$",
            line,
        )
        if not m:
            continue
        cid, real, slot, clubs = (
            int(m.group(1)),
            int(m.group(2)),
            int(m.group(3)),
            int(m.group(4)),
        )
        level = dict(slots).get(slot)
        if level not in (6, 7, 8, 9) or clubs != 1:
            continue
        team_id = None
        for o in range(0, len(ents), E):
            rec = pesdb.entry_rows(ents[o : o + E])[0]
            if rec["comp"] == cid:
                team_id = rec["team"]
                break
        if team_id is None:
            continue
        team_flag = None
        for o in range(0, len(team), 1532):
            if struct.unpack_from("<I", team, o + 8)[0] == team_id:
                team_flag = (
                    int.from_bytes(team[o + 0x46 : o + 0x48], "little") >> 2
                ) & 0x1FF
                break
        if team_flag:
            real = team_flag
        while nxt in used:
            nxt += 1
        new = nxt
        nxt += 1
        used.add(new)
        rows.append((i, cid, real, slot, team_id, new, m.group(5)))
    print("single selection rows:", len(rows))
    for i, cid, real, slot, tid, new, name in rows:
        es = have.get(real, name).split("/")[0]
        print(
            "  slot %d cid %d team %d flag %d -> %d %s"
            % (slot, cid, tid, real, new, es)
        )
    if not a.apply:
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(world), "flat-sel-" + stamp)
    os.makedirs(backup, exist_ok=True)
    for n in ("Team", "CompetitionRegulation", "CompetitionEntry"):
        shutil.copy2(os.path.join(db, n + ".bin"), os.path.join(backup, n + ".bin"))
    shutil.copy2(wf, os.path.join(backup, "fl26world.txt"))
    flagdir = os.path.join(world, "common", "render", "symbol", "flag")
    for i, cid, real, slot, tid, new, name in rows:
        es = have.get(real, name).split("/")[0]
        have[new] = have.get(real, es + "/" + es)
        # copy the real flag to the new country id
        for suf in ("", "_l", "_ll"):
            src = os.path.join(flagdir, "flag_%03d%s.png" % (real, suf))
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(flagdir, "flag_%03d%s.png" % (new, suf)))
        # rename the one-team competition and its team in Spanish
        lines[i] = re.sub(r"\bcountry=\d+\b", "country=%d" % new, lines[i])
        lines[i] = re.sub(r"\bname=.*$", "name=" + es, lines[i])
        for o in range(0, len(regs), R):
            if M.reg_cid(regs, o) == cid:
                M.put_names(regs, o, es)
                break
        for o in range(0, len(team), 1532):
            if struct.unpack_from("<I", team, o + 8)[0] == tid:
                b = es.encode("utf-8")[:0x45]
                team[o + 0x170 : o + 0x170 + 0x46] = b + bytes(0x46 - len(b))
                break
        countries = [(s, c) for s, c in countries if s != slot] + [(slot, new)]
    conf = setp(conf, "countries", countries)
    lines[ci] = conf
    if cm is not None:
        lines[cm] = "confnames " + "|".join(
            "%d:%s" % (k, have[k]) for k in sorted(have)
        )
    write(db, "Team", th, team)
    write(db, "CompetitionRegulation", rh, regs)
    write(db, "CompetitionEntry", eh, ents)
    open(wf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    shutil.copy2(
        wf,
        os.path.join(
            os.path.dirname(os.path.dirname(world)), "modules", "fl26world.txt"
        ),
    )
    print("written", backup)


if __name__ == "__main__":
    main()
