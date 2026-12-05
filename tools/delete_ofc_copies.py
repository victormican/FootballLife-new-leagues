r"""python delete_ofc_copies.py --world <livecpk world> [--dry]

Delete the four OFC Pro League copies (Suva 69652, AS Magenta 69653,
Auckland City 69654, Wellington Olympic 69655) for good: their Team.bin
rows, their 160 player assignments (the players become free agents), their
tactics/formations, any entry, and their nopool/fans world tokens.
"""

import argparse, os, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pesdb

IDS = {69652, 69653, 69654, 69655}


def filtered(data, rec, off, ids):
    out = []
    for o in range(0, len(data), rec):
        if int.from_bytes(data[o + off : o + off + 4], "little") in ids:
            continue
        out.append(bytes(data[o : o + rec]))
    return b"".join(out)


def edit_world(path, dry):
    if dry:
        return "nopool/fans/fansx tokens removed"
    tmp = path.with_suffix(path.suffix + ".new")
    changed = 0
    with path.open("rb") as src, tmp.open("wb") as dst:
        for l in src:
            ending = b"\r\n" if l.endswith(b"\r\n") else b"\n"
            s = l.rstrip(b"\r\n")
            parts = s.split()
            if parts and parts[0] in (b"nopool", b"fans", b"fansx"):
                keep = [parts[0]]
                hit = False
                for t in parts[1:]:
                    if t.isdigit() and int(t) in IDS:
                        hit = True
                    else:
                        keep.append(t)
                if hit:
                    changed += 1
                    if len(keep) == 1:
                        continue
                    s = b" ".join(keep)
            dst.write(s + ending)
    os.replace(tmp, path)
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    world = Path(a.world)
    db = world / "common" / "etc" / "pesdb"
    files = [
        "Team.bin",
        "PlayerAssignment.bin",
        "Tactics.bin",
        "TacticsFormation.bin",
        "CompetitionEntry.bin",
    ]
    raw = {f: pesdb.wesys_unpack((db / f).read_bytes()) for f in files}
    heads = {f: (db / f).read_bytes()[:3] for f in files}
    tac_keys = {
        int.from_bytes(raw["Tactics.bin"][o : o + 4], "little")
        for o in range(0, len(raw["Tactics.bin"]), 12)
        if int.from_bytes(raw["Tactics.bin"][o + 4 : o + 8], "little") in IDS
    }
    if a.dry:
        print("dry: OFC copies")
        print(
            "team rows",
            len(raw["Team.bin"]) // 1532
            - len(filtered(raw["Team.bin"], 1532, 8, IDS)) // 1532,
        )
        print(
            "assign rows",
            len(raw["PlayerAssignment.bin"]) // 16
            - len(filtered(raw["PlayerAssignment.bin"], 16, 8, IDS)) // 16,
        )
        print("tactics keys", len(tac_keys))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("ofc-copies-delete-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for f in files:
        shutil.copy2(db / f, backup / f)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    out = {
        "Team.bin": filtered(raw["Team.bin"], 1532, 8, IDS),
        "PlayerAssignment.bin": filtered(raw["PlayerAssignment.bin"], 16, 8, IDS),
        "Tactics.bin": filtered(raw["Tactics.bin"], 12, 4, IDS),
        "TacticsFormation.bin": b"".join(
            bytes(raw["TacticsFormation.bin"][o : o + 12])
            for o in range(0, len(raw["TacticsFormation.bin"]), 12)
            if int.from_bytes(raw["TacticsFormation.bin"][o : o + 4], "little")
            not in tac_keys
        ),
        "CompetitionEntry.bin": filtered(raw["CompetitionEntry.bin"], 12, 0, IDS),
    }
    for f, data in out.items():
        (db / f).write_bytes(pesdb.wesys_pack(data, heads[f]))
        print(
            f,
            len(raw[f])
            // (1532 if f == "Team.bin" else 16 if f == "PlayerAssignment.bin" else 12),
            "->",
            len(data)
            // (1532 if f == "Team.bin" else 16 if f == "PlayerAssignment.bin" else 12),
        )
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            print(p, "tokens", edit_world(p, False))
    print("backup", backup)
    return 0


if __name__ == "__main__":
    sys.exit(main())
