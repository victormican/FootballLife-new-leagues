"""Restore the clubs missing from the game's native competitions.

    python restore_native_entries.py --world <world> --base <base pesdb> [--apply]

The native entries were restored from an older baseline and some competitions kept
fewer clubs than the GigaPack reference (Belgium 16 instead of 18).  For every
native competition this adds the reference clubs that are absent, by name, until
the reference count is reached.  It never removes a club the world already has.
"""

import argparse, os, re, shutil, struct, sys, time, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pesdb

E = pesdb.REC["CompetitionEntry"]


def norm(s):
    s = (
        unicodedata.normalize("NFKD", str(s or ""))
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return "".join(c for c in s if c.isalnum())


def load(db, n):
    d = open(os.path.join(db, n + ".bin"), "rb").read()
    return d[:3], bytearray(pesdb.wesys_unpack(d))


def team_names(raw):
    out = {}
    for o in range(0, len(raw), 1532):
        out[struct.unpack_from("<I", raw, o + 8)[0]] = (
            raw[o + 0x170 : o + 0x170 + 0x46].split(b"\0")[0].decode("utf-8", "replace")
        )
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    db = os.path.join(a.world, "common", "etc", "pesdb")
    eh, ents = load(db, "CompetitionEntry")
    th, team = load(db, "Team")
    current = team_names(team)
    base_entries = pesdb.entry_rows(
        open(os.path.join(a.base, "CompetitionEntry.bin"), "rb").read()
        if False
        else pesdb.wesys_unpack(
            open(os.path.join(a.base, "CompetitionEntry.bin"), "rb").read()
        )
    )
    base_team = team_names(
        pesdb.wesys_unpack(open(os.path.join(a.base, "Team.bin"), "rb").read())
    )
    by_comp = {}
    for e in base_entries:
        by_comp.setdefault(e["comp"], []).append(e)
    cur = {}
    for o in range(0, len(ents), E):
        rec = pesdb.entry_rows(ents[o : o + E])[0]
        cur.setdefault(rec["comp"], []).append(rec)
    by_name = {}
    for tid, name in current.items():
        by_name.setdefault(norm(name), []).append(tid)
    max_eid = max(struct.unpack_from("<I", ents, o)[0] for o in range(0, len(ents), E))
    added = {}
    for comp, rows in sorted(by_comp.items()):
        if comp > 255:
            continue
        have = cur.get(comp, [])
        if len(have) >= len(rows):
            continue
        have_names = {norm(current.get(e["team"], "")) for e in have}
        have_ids = {e["team"] for e in have}
        order = max((e["slot"] for e in have), default=0)
        have_count = len(have)
        for e in rows:
            if have_count >= len(rows):
                break
            name = base_team.get(e["team"], "")
            key = norm(name)
            if not key or key in have_names:
                continue
            cand = (
                e["team"]
                if e["team"] in current and norm(current[e["team"]]) == key
                else None
            )
            if cand is None:
                hits = by_name.get(key, [])
                cand = (
                    hits[0]
                    if len(hits) == 1
                    else next((t for t in hits if t not in have_ids), None)
                )
            if cand is None:
                continue
            order += 1
            max_eid += 1
            ents += pesdb.entry_pack(cand, max_eid, comp, order)
            have.append({"team": cand, "slot": order})
            have_names.add(key)
            have_ids.add(cand)
            have_count += 1
            added[comp] = added.get(comp, 0) + 1
    print("competitions filled:", len(added), "entries added:", sum(added.values()))
    for comp, n in sorted(added.items(), key=lambda x: -x[1])[:20]:
        print("  comp %d: +%d" % (comp, n))
    print("Belgium 111 entries now:", len(cur.get(111, [])) + added.get(111, 0))
    if not a.apply:
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(a.world), "native-fill-" + stamp)
    os.makedirs(backup, exist_ok=True)
    shutil.copy2(
        os.path.join(db, "CompetitionEntry.bin"),
        os.path.join(backup, "CompetitionEntry.bin"),
    )
    open(os.path.join(db, "CompetitionEntry.bin"), "wb").write(
        pesdb.wesys_pack(bytes(ents), eh)
    )
    print("written", backup)


if __name__ == "__main__":
    main()
