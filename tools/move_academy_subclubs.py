"""Move the Academy U17/U19 leagues and cups out of the continents to group 13.

python move_academy_subclubs.py --world <world> [--apply]
"""

import argparse, os, re, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

GROUPS = (1284, 1319), (1531, 1657)
SUB_CLUBS = 13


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
    wf = os.path.join(a.world, "fl26world.txt")
    text = open(wf, encoding="utf-8-sig", newline="").read().replace("\r\n", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    conf = lines[ci]
    slots = pairs(conf, "slots")
    moved = []
    for line in lines:
        if not line.startswith("league "):
            continue
        m = re.search(r"\bcid=(\d+)\b.*\bslot=(\d+)\b.*\bname=(.*)$", line)
        if not m:
            continue
        cid, slot = int(m.group(1)), int(m.group(2))
        if not any(lo <= cid <= hi for lo, hi in GROUPS):
            continue
        slots = [(s, SUB_CLUBS if s == slot else g) for s, g in slots]
        if not any(s == slot for s, _g in slots):
            slots.append((slot, SUB_CLUBS))
        moved.append((slot, cid, m.group(3)))
    conf = setp(conf, "slots", slots)
    lines[ci] = conf
    print("moved to Sub Clubes:", len(moved))
    for x in moved[:12]:
        print("  ", x)
    if not a.apply:
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(os.path.dirname(a.world), "subclubs-" + stamp)
    os.makedirs(backup, exist_ok=True)
    shutil.copy2(wf, os.path.join(backup, "fl26world.txt"))
    open(wf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    shutil.copy2(
        wf,
        os.path.join(
            os.path.dirname(os.path.dirname(a.world)), "modules", "fl26world.txt"
        ),
    )
    print("written", backup)


if __name__ == "__main__":
    main()
