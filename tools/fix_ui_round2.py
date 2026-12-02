"""Fix Belgium 18, Sub age folders and the Classics row flags.

python fix_ui_round2.py --world <world> [--apply]
"""

import argparse, os, re, shutil, struct, sys, time
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M, pesdb, mkcountryflag as CF

M.CID_WIDE = True
C, R, E = M.COMP, M.REG, M.ENT
AGE_CIDS = {15: 350, 17: 351, 20: 352, 23: 353}
CLASSICS_FLAG = 360
CLASSICS_EMBLEM_CID = 2900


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


def png(text, path, bg=(14, 22, 48), fg=(255, 215, 0)):
    im = Image.new("RGB", (640, 400), bg)
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype("arialbd.ttf", 96)
    except Exception:
        f = ImageFont.load_default()
    b = d.textbbox((0, 0), text, font=f)
    d.text(
        ((640 - (b[2] - b[0])) / 2, (400 - (b[3] - b[1])) / 2 - b[1]),
        text,
        fill=fg,
        font=f,
    )
    im.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    world, db = a.world, os.path.join(a.world, "common", "etc", "pesdb")
    wf = os.path.join(world, "fl26world.txt")
    th, team = load(db, "Team")
    ch, comp = load(db, "Competition")
    rh, regs = load(db, "CompetitionRegulation")
    eh, ents = load(db, "CompetitionEntry")
    text = open(wf, encoding="utf-8-sig", newline="").read().replace("\r\n", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    conf_i = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[conf_i]

    # Belgium: add the two clubs the base has and the current table lost
    present = {
        pesdb.entry_rows(ents[o : o + E])[0]["team"]
        for o in range(0, len(ents), E)
        if pesdb.entry_rows(ents[o : o + E])[0]["comp"] == 111
    }
    missing = []
    max_eid = max(struct.unpack_from("<I", ents, o)[0] for o in range(0, len(ents), E))
    order = max(
        (
            pesdb.entry_rows(ents[o : o + E])[0]["slot"]
            for o in range(0, len(ents), E)
            if pesdb.entry_rows(ents[o : o + E])[0]["comp"] == 111
        ),
        default=16,
    )
    for t in missing:
        order += 1
        max_eid += 1
        ents += pesdb.entry_pack(t, max_eid, 111, order)
    print(
        "Belgium entries added:",
        missing,
        "total",
        sum(
            1
            for o in range(0, len(ents), E)
            if pesdb.entry_rows(ents[o : o + E])[0]["comp"] == 111
        ),
    )

    # Sub age folders: each group-10 slot gets a country id for its age
    countries = pairs(conf, "countries")
    age_slots = {}
    for i, line in enumerate(lines):
        if not line.startswith("league "):
            continue
        m = re.search(
            r"\bcid=(\d+)\b.*\bcountry=(\d+)\b.*\bslot=(\d+)\b.*\bname=(.*)$", line
        )
        if not m:
            continue
        slot = int(m.group(3))
        if slot not in {s for s, g in pairs(conf, "slots") if g == 10}:
            continue
        age = re.search(r"Sub-(15|17|20|23)$", m.group(4))
        if not age:
            continue
        cid = AGE_CIDS[int(age.group(1))]
        age_slots.setdefault(cid, []).append(slot)
        countries = [(s, c) for s, c in countries if s != slot] + [(slot, cid)]
    print("Sub folders:", {k: len(v) for k, v in age_slots.items()})
    conf = setp(conf, "countries", countries)

    # Classics rows: one Classics country instead of France (208)
    for i, line in enumerate(lines):
        if not line.startswith("league "):
            continue
        m = re.search(r"\bcid=(\d+)\b.*\bslot=(\d+)\b", line)
        if not m:
            continue
        cid, slot = int(m.group(1)), int(m.group(2))
        if slot >= 1842 and slot <= 1848:
            lines[i] = re.sub(r"\bcountry=\d+\b", "country=%d" % CLASSICS_FLAG, line)
    # group 12 emblem
    conf = setp(conf, "emblems", [(12, CLASSICS_EMBLEM_CID)])

    # confnames
    cm = next((i for i, l in enumerate(lines) if l.startswith("confnames ")), None)
    have = {}
    if cm is not None:
        for part in lines[cm][len("confnames ") :].split("|"):
            if ":" in part:
                k, v = part.split(":", 1)
                if k.strip().isdigit():
                    have[int(k)] = v
    for age, cid in AGE_CIDS.items():
        have[cid] = "Sub-%d/Sub-%d" % (age, age)
    have[CLASSICS_FLAG] = "Classics/Classics"
    if cm is not None:
        lines[cm] = "confnames " + "|".join(
            "%d:%s" % (k, have[k]) for k in sorted(have)
        )
    else:
        lines.append(
            "confnames " + "|".join("%d:%s" % (k, have[k]) for k in sorted(have))
        )
    lines[conf_i] = conf

    if not a.apply:
        print("dry run")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(world), "ui2-" + stamp)
    os.makedirs(backup, exist_ok=True)
    for n in ("Team", "Competition", "CompetitionRegulation", "CompetitionEntry"):
        shutil.copy2(os.path.join(db, n + ".bin"), os.path.join(backup, n + ".bin"))
    shutil.copy2(wf, os.path.join(backup, "fl26world.txt"))
    # flags for the age folders and Classics
    cache = os.path.join(os.path.dirname(HERE), "out", "ui2-flags")
    os.makedirs(cache, exist_ok=True)
    for age, cid in AGE_CIDS.items():
        p = os.path.join(cache, "sub%d.png" % age)
        png("SUB %d" % age, p)
        CF.write_flag(p, world, cid)
    p = os.path.join(cache, "classics.png")
    png("CLASSICS", p, bg=(20, 20, 20), fg=(255, 215, 0))
    CF.write_flag(p, world, CLASSICS_FLAG)
    # group emblem emb_2900 (128/256/512)
    emb_dir = os.path.join(world, "common", "render", "symbol", "emblemLc")
    os.makedirs(emb_dir, exist_ok=True)
    for size, suf in ((128, ""), (256, "_l"), (512, "_ll")):
        im = Image.new("RGB", (size, size), (20, 20, 20))
        d = ImageDraw.Draw(im)
        try:
            f = ImageFont.truetype("arialbd.ttf", size // 5)
        except Exception:
            f = ImageFont.load_default()
        b = d.textbbox((0, 0), "CLASSICS", font=f)
        d.text(
            ((size - (b[2] - b[0])) / 2, (size - (b[3] - b[1])) / 2 - b[1]),
            "CLASSICS",
            fill=(255, 215, 0),
            font=f,
        )
        im.save(os.path.join(emb_dir, "emb_%04d%s.png" % (CLASSICS_EMBLEM_CID, suf)))
    write(db, "Team", th, team)
    write(db, "Competition", ch, comp)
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

