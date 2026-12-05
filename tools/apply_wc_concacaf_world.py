r"""python apply_wc_concacaf_world.py --world <livecpk world>

Write the CONCACAF lines into the world files after add_wc_concacaf_qualifying
has created the tables.  Binary streaming: the world is 94 MB.
"""

import argparse, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import add_wc_concacaf_qualifying as Q


def apply(path):
    tmp = path.with_suffix(path.suffix + ".new")
    new_lines = [Q.group_line(g[0], g[1], g[3], g[4], g[5]).encode() for g in Q.GROUPS]
    new_lines.append(Q.third_line().encode())
    first = Q.first_line().encode()
    playoff = Q.playoff_line().encode()
    drop = tuple(b"ccup %d " % g[1] for g in Q.GROUPS) + (b"ccup %d " % Q.REG3,)
    drop_tcup = b"sline fl26_swiss_tcup %d " % Q.REG1
    clubs = b"clubs=" + b",".join(str(x).encode() for x in Q.WC_FIXED)
    frm = b" from=" + b",".join(x.encode() for x in Q.WC_FROM)
    seen = 0
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            if s.startswith(drop) or s.startswith(drop_tcup):
                continue
            if s.startswith(b"ccup 34 "):
                s = re.sub(rb"clubs=[0-9,]+", clubs, s, count=1)
                s = re.sub(rb" from=[0-9]+:[0-9:wl,]+", frm, s, count=1)
                dst.write(s + ending)
                for n in new_lines:
                    dst.write(n + ending)
                seen += 1
                continue
            if s.startswith(b"sline fl26_swiss_tcup 58180 "):
                s = playoff
            dst.write(s + ending)
            if s.startswith(b"sline fl26_swiss_tcup 58184 "):
                dst.write(first + ending)
    if not seen:
        tmp.unlink()
        raise SystemExit("ccup 34 not found in %s" % path)
    os.replace(tmp, path)
    print(path, "written", seen)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    a = ap.parse_args()
    for p in (
        Path(a.world) / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            apply(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
