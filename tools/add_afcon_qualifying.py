r"""python add_afcon_qualifying.py --world <livecpk world> [--db <pesdb>] [--dry]

AFCON 2027 qualifying: 48 teams in twelve groups of four, six matchdays.  The
nine groups without a host send their top two; groups D, H and L send the best
non-host club (the host is already in the finals).  The feed (0xE000 + 2)
writes 21 clubs; the final adds Kenya, Uganda and Tanzania.

The twelve groups are the real Cairo draw, in group order A..L.  The host
groups are D (Kenya), H (Uganda) and L (Tanzania).
"""

import argparse, os, re, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M
import mkeuropo as E

M.CID_WIDE = True
CID = 3013
REG = 2723
GROUPS = 12
FINAL_REG = 2220
TEAMS = [
    32, 1056, 6090, 6080,      # A: Morocco, Gabon, Niger, Lesotho
    34, 1041, 6085, 6134,      # B: Egypt, Angola, Malawi, South Sudan
    1051, 1058, 6078, 5987,    # C: Côte d'Ivoire, Ghana, Gambia, Somalia
    37, 1059, 1061, 6076,      # D: South Africa, Guinea, Kenya, Eritrea
    1050, 6075, 6094, 1084,    # E: DR Congo, Eq. Guinea, Sierra Leone, Zimbabwe
    1044, 1042, 6086, 6071,    # F: Burkina Faso, Benin, Mauritania, CAR
    36, 6073, 6089, 1087,      # G: Cameroon, Comoros, Namibia, Congo
    33, 1082, 6083, 6061,      # H: Tunisia, Uganda, Libya, Botswana
    1040, 1083, 1081, 6070,    # I: Algeria, Zambia, Togo, Burundi
    38, 6088, 6095, 6077,      # J: Senegal, Mozambique, Sudan, Ethiopia
    1067, 1046, 6091, 6082,    # K: Mali, Cape Verde, Rwanda, Liberia
    35, 1065, 1080, 6079,      # L: Nigeria, Madagascar, Tanzania, Guinea-Bissau
]


def edit_world(path, dry):
    entry_q = ",".join(["0:0"] * 48)
    clubs_q = ",".join(str(t) for t in TEAMS)
    line_q = (
        "ccup %d ko=0 groups=%d group_size=4 entry=%s clubs=%s national=1 feed=2:12 "
        "fill=240 gdays=250,254,320,324,60,64 from=2026 until=2027 name=AFCON 2027 Qualifying".replace(
            "feed=2:12 ", "feed=2:12 order=1 "
        )
        % (REG, GROUPS, entry_q, clubs_q)
    )
    frm = ",".join("57346:254:%d:l" % i for i in range(21))
    tmp = path.with_suffix(path.suffix + ".tmp")
    n = 0
    with (
        path.open("r", encoding="utf-8-sig", newline="") as src,
        tmp.open("w", encoding="utf-8", newline="") as dst,
    ):
        for l in src:
            s = l.rstrip("\r\n")
            if s.startswith("ccup %d " % FINAL_REG):
                s = re.sub(
                    r"clubs=[0-9,]+", "clubs=1061,1082,1080 from=" + frm, s, count=1
                )
                n += 1
            dst.write(s + ("\r\n" if l.endswith("\r\n") else "\n"))
            if s.startswith("ccup %d " % FINAL_REG):
                dst.write(line_q + ("\r\n" if l.endswith("\r\n") else "\n"))
    if dry:
        tmp.unlink()
        return n
    os.replace(tmp, path)
    return n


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
    if 41 not in by or 1065 not in by:
        raise SystemExit("the native Euro group rows are missing")
    if a.dry:
        print("dry: AFCON qualifying with %d teams in %d groups" % (len(TEAMS), GROUPS))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\FL27-backups") / ("afcon-qualifying-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        shutil.copy2(db / n, backup / n)
    for p in (
        world / "fl26world.txt",
        Path(r"D:\SP Football Life 2027 - pruebas\SiderAddons\modules\fl26world.txt"),
    ):
        if p.exists():
            shutil.copy2(p, backup / (p.parent.name + "-" + p.name))
    src_c = next(c for c in C if M.comp_cid(c) == 33)
    c = bytearray(src_c)
    M.set_comp_cid(c, CID)
    M.put(c, M.CODE_OFF, "FL_AFCNQ", M.COMP - M.CODE_OFF)
    C.append(c)
    master = bytearray(by[41])
    master[M.R_ID : M.R_ID + 2] = REG.to_bytes(2, "little")
    M.set_reg_cid(master, CID)
    master[M.R_TEAMS] = (master[M.R_TEAMS] & ~0x3F) | 48
    master[0x10] = (master[0x10] & ~0x1F) | GROUPS
    M.put_names(master, 0, "AFCON 2027 Qualifying")
    R.append(master)
    for g in range(GROUPS):
        r = bytearray(by[1065])
        rid = REG + 1024 * (g + 1)
        r[M.R_ID : M.R_ID + 2] = rid.to_bytes(2, "little")
        M.set_reg_cid(r, CID)
        r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3F) | 4
        r[0x10] = (r[0x10] & ~0x1F) | GROUPS
        r[0x0A] = g
        r[0x06:0x08] = REG.to_bytes(2, "little")
        M.put_names(r, 0, "AFCON 2027 Qualifying")
        R.append(r)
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
