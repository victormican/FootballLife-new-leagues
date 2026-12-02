"""Three heads inside the group the game already has, with the classics hanging from them.

Classic Teams (the group of teams in no competition) gets three heads -- Classic Clubs,
Classic Nations, Brands -- and every classic team its own entry under its head, the same way
the world lists its regional selections.  cids from 2000, regulation ids from 20000, slots
from 362 up: nothing of the game's is used.  The tables and the world file are backed up.
"""

import json, os, re, shutil, sys

sys.path.insert(0, r"C:\Users\viarm\test-carpeta\footballlife-next\tools")
import pesdb, mkleague as M
M.CID_WIDE = True

ROOT = r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica"
DB = os.path.join(ROOT, "common", "etc", "pesdb")
WF = os.path.join(ROOT, "fl26world.txt")
MOD = r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"
rep = json.load(
    open(
        r"C:\Users\viarm\test-carpeta\footballlife-next\out\classics-final.json",
        encoding="utf-8",
    )
)
HEADS = (("Classic Clubs", 1), ("Classic Nations", 2), ("Brands", 3))
REGION = 222


def load(n):
    d = open(os.path.join(DB, n + ".bin"), "rb").read()
    return d[:3], bytearray(pesdb.wesys_unpack(d))


ch, comp = load("Competition")
rh, regs = load("CompetitionRegulation")
eh, ents = load("CompetitionEntry")
lines = open(WF, encoding="utf-8", errors="replace").read().splitlines()

used_cid = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
used_rid = {
    int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
    for o in range(0, len(regs), M.REG)
}
used_slot = set()
for l in lines:
    m = re.search(r"\bslot=(\d+)", l)
    if m:
        used_slot.add(int(m.group(1)))
for o in range(0, len(ents), 12):
    used_slot.add(ents[o + 9] | ents[o + 10] << 8)
cid = 2000
rid = 20000
slot = 362


def nxt():
    global cid, rid, slot
    while cid in used_cid:
        cid += 1
    while rid in used_rid:
        rid += 1
    while slot in used_slot or slot < 362:
        slot += 1
    c, r, s = cid, rid, slot
    used_cid.add(c)
    used_rid.add(r)
    used_slot.add(s)
    cid += 1
    rid += 1
    slot += 1
    return c, r, s


made = 0
for name, tier in HEADS:
    teams = [m for m in rep["made"] if m["level"] == name]
    c, r, s = nxt()
    M.add_league(
        comp,
        regs,
        ents,
        c,
        r,
        M.enc_region(REGION),
        name,
        "FL_CX%s" % tier,
        [],
        quiet=True,
        tier=tier,
    )
    lines.append(
        "league %d cid=%d region=%d country=208 conf=0 slot=%d tier=%d promote=0 demote=0 clubs=0 legs=1 kickoff=166 name=%s"
        % (r, c, REGION, s, tier, name)
    )
    for t in teams:
        c, r, s = nxt()
        M.add_league(
            comp,
            regs,
            ents,
            c,
            r,
            M.enc_region(REGION),
            t["name"],
            "FL_CXT%d" % r,
            [t["id"]],
            quiet=True,
            tier=tier,
        )
        lines.append(
            "league %d cid=%d region=%d country=208 conf=0 slot=%d tier=%d promote=0 demote=0 clubs=1 legs=1 kickoff=166 name=%s"
            % (r, c, REGION, s, tier, t["name"])
        )
        made += 1
print("heads 3, teams", made, "cids up to", cid, "slots up to", slot, flush=True)
for n, h in (
    ("Competition.bin", (ch, comp)),
    ("CompetitionRegulation.bin", (rh, regs)),
    ("CompetitionEntry.bin", (eh, ents)),
):
    p = os.path.join(DB, n)
    shutil.copy2(p, p + ".before-folders")
    open(p, "wb").write(pesdb.wesys_pack(bytes(h[1]), h[0]))
shutil.copy2(WF, WF + ".before-folders")
open(WF, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
if os.path.isfile(MOD):
    shutil.copy2(MOD, MOD + ".before-folders")
    shutil.copy2(WF, MOD)
print("written", flush=True)
