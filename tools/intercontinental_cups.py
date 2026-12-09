"""FIFA Intercontinental Cup (senior) by phases, as separate cups feeding the next.

    python tools/intercontinental_cups.py --target <staging root> [--apply]

Real structure (2026 FIFA Intercontinental Cup, wiki): the AFC and OFC champions play the
"African-Asian-Pacific Cup play-off"; the CAF champion meets its winner for the African-Asian-Pacific
Cup; in parallel the Copa Libertadores champion meets the CONCACAF Champions Cup winner in the Derby
of the Americas; both winners play the Challenger Cup; its winner meets the UEFA Champions League
champion in the Intercontinental Cup final. Each phase is its own one-match cup (the Recopa Sudamericana
template), fed by the champion token <knockout reg>:0 of the previous cup -- the same token the CAF
Super Cup (2282:0) and the Recopa (10:0) already use in this world. No entry rows: the ccup line's
entry tokens put the clubs in, as in those two cups.

Champion tokens (stage-03 knockout regs of each continental cup in this world):
UEFA Champions League 4, Copa Libertadores 10, AFC Champions League (native top cup) 16,
CAF Champions League 2282, OFC Champions League 2291, CONCACAF Champions Cup 3058.
Adaptacoes: the 2026 AFC entrant is the Champions League Elite winner (our played top AFC cup here
is the native AFC Champions League) and the OFC entrant comes from the OFC Professional League
(our world plays the OFC Champions League); dates are an annual December window so each season's
continental champions feed the next edition, as the Recopa does. The Sub-20 version already exists
as the tcup reg 654 (UEFA Youth League champion v Copa Libertadores Sub-20 champion, one match).
Dry run by default.
"""

import argparse
import re
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb
import mkleague as M

M.CID_WIDE = True
WORLD = "_FL26SouthAmerica"
TEMPLATE_RID = 2300  # Recopa Sudamericana: one-match cup, entry = <ko reg>:0 tokens

UCL, LIB, AFC, CAF, OFC, CONC = 4, 10, 16, 2282, 2291, 3058

# (code, name, conf for menu region, match day-of-year, entry token template)
# {PO}/{AAP}/{DER}/{CHA} are filled with the new rids allocated to those cups.
PHASES = [
    ("INTPO", "African-Asian-Pacific Cup Play-off", 5, 329, "%d:0,%d:0" % (AFC, OFC)),
    ("INTAAP", "African-Asian-Pacific Cup", 5, 337, "%d:0,{PO}:0" % CAF),
    ("INTDER", "Derby of the Americas", 6, 337, "%d:0,%d:0" % (LIB, CONC)),
    ("INTCHA", "Challenger Cup", 2, 345, "{AAP}:0,{DER}:0"),
    ("INTFIN", "FIFA Intercontinental Cup", 2, 353, "{CHA}:0,%d:0" % UCL),
]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--target", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    tw = Path(args.target) / "SiderAddons/livecpk" / WORLD
    if not tw.exists():
        tw = Path(args.target)
    lines = (
        (tw / "fl26world.txt")
        .read_text(encoding="utf-8", errors="replace")
        .splitlines()
    )
    existing = {
        re.search(r"name=(.*)$", L).group(1)
        for L in lines
        if L.startswith("ccup ") and re.search(r"name=(.*)$", L)
    }
    for _code, nm, _conf, _day, _tpl in PHASES:
        if nm in existing:
            print("already present, nothing to do:", nm)
            return

    db = tw / "common/etc/pesdb"
    comp = bytearray(pesdb.wesys_unpack((db / "Competition.bin").read_bytes()))
    regs = bytearray(
        pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    )

    def comp_off(cid):
        for o in range(0, len(comp), M.COMP):
            if M.comp_cid(comp, o) == cid:
                return o
        return None

    def reg_off(rid):
        for o in range(0, len(regs), M.REG):
            if int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little") == rid:
                return o
        return None

    tro = reg_off(TEMPLATE_RID)
    assert tro is not None, "template reg %d not found" % TEMPLATE_RID
    t_cid = M.reg_cid(regs, tro)
    tco = comp_off(t_cid)
    assert tco is not None, "template comp %d not found" % t_cid
    t_reg = bytes(regs[tro : tro + M.REG])
    t_comp = bytes(comp[tco : tco + M.COMP])

    taken_cids = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)}
    taken_regs = {
        int.from_bytes(regs[o + M.R_ID : o + M.R_ID + 2], "little")
        for o in range(0, len(regs), M.REG)
    }

    def free_rid():
        r = 300
        while r in taken_regs:
            r += 1
        taken_regs.add(r)
        return r

    def free_cid():
        c = 1
        while c in taken_cids:
            c += 1
        taken_cids.add(c)
        return c

    # menu region per confederation (most common in this world's league lines)
    conf_count = {}
    for L in lines:
        if L.startswith("league "):
            mf = re.search(r"\bconf=(\d+)", L)
            mr = re.search(r"\bregion=(\d+)", L)
            if mf and mr:
                conf_count.setdefault(int(mf.group(1)), Counter())[
                    int(mr.group(1))
                ] += 1
    conf_region = {k: v.most_common(1)[0][0] for k, v in conf_count.items()}

    plan = []
    rids = {}
    for code, nm, conf, day, tpl in PHASES:
        rid, cid = free_rid(), free_cid()
        rids[code] = rid
        entry = tpl.format(
            PO=rids.get("INTPO", 0),
            AAP=rids.get("INTAAP", 0),
            DER=rids.get("INTDER", 0),
            CHA=rids.get("INTCHA", 0),
        )
        fill = day - 7
        days = ",".join(str(day + 2 * i) for i in range(7))
        line = "ccup %d ko=%d groups=0 entry=%s fill=%d national=1 days=%s name=%s" % (
            rid,
            rid,
            entry,
            fill,
            days,
            nm,
        )
        plan.append((code, nm, conf, rid, cid, line))
        print("plan %-22s rid=%d cid=%d entry=%s" % (nm[:22], rid, cid, entry))

    if not args.apply:
        print("dry run done (no files written)")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = tw.parent / ("intercontinental-backup-" + stamp)
    backup.mkdir(exist_ok=True)
    for name in ("Competition.bin", "CompetitionRegulation.bin"):
        shutil.copy2(db / name, backup / name)
    shutil.copy2(tw / "fl26world.txt", backup / "fl26world.txt")
    print("backup:", backup)

    new_lines = []
    for code, nm, conf, rid, cid, line in plan:
        grow = bytearray(t_reg)
        grow[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
        M.set_reg_cid(grow, cid)
        M.put_names(grow, 0, nm)
        regs.extend(grow)
        crow = bytearray(t_comp)
        M.set_comp_cid(crow, cid)
        M.put(crow, M.CODE_OFF, "FL_" + code, M.COMP - M.CODE_OFF)
        region = conf_region.get(conf)
        if region is not None:
            crow[M.REGION_OFF] = M.enc_region(region)
        comp.extend(crow)
        new_lines.append(line)

    for name, blob in (("Competition.bin", comp), ("CompetitionRegulation.bin", regs)):
        head = (db / name).read_bytes()[:3]
        (db / name).write_bytes(pesdb.wesys_pack(bytes(blob), head))
    (tw / "fl26world.txt").write_text(
        chr(10).join(lines + new_lines) + chr(10), encoding="utf-8"
    )
    print("applied: %d phase cups written; backup %s" % (len(new_lines), backup))


if __name__ == "__main__":
    main()
