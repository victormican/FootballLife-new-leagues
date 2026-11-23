r"""Assemble the offline build base for the CONMEBOL world.

GigaPack's Competition.bin fills almost every regulation id, leaving too few
free ids for the reconstructed world. The game's shipped tables leave plenty of
room and already carry Brazil's Serie B (cid 163), but miss Argentina's lower
divisions. This script keeps GigaPack's player/team tables (so the world is
built on the same roster the game will load) and takes the competition tables
from the shipped base, adding only Argentina's cids 218, 219 and 220 as new
regulations on the top band (920..922).

    python tools/prepare_conmebol_base.py

Writes out/conmebol-base/*.bin.
"""

import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import mkleague as M
import pesdb

BASE = os.path.join(ROOT, "..", "pesdb", "_base")
GIGA = os.path.join(ROOT, "out", "gigapack-reference", "common", "etc", "pesdb")
GIGA_FULL = os.path.join(
    "D:/SP Football Life 2027 - pruebas",
    "ModStudio-staging",
    "GigaPack-1.0",
    "SiderAddons",
    "livecpk",
    "_FL26Megapack",
    "common",
    "etc",
    "pesdb",
)
OUT = os.path.join(ROOT, "out", "conmebol-base")
ARG_CIDS = (218, 219, 220)
TOP_REG = 333


def load(folder, name):
    raw = open(os.path.join(folder, name), "rb").read()
    return bytearray(pesdb.wesys_unpack(raw) if raw[3:8] == b"WESYS" else raw)


def save(name, data):
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(pesdb.wesys_pack(bytes(data)))


def main():
    os.makedirs(OUT, exist_ok=True)
    for name in os.listdir(BASE):
        if name.endswith(".bin"):
            shutil.copyfile(os.path.join(BASE, name), os.path.join(OUT, name))
    for name in (
        "Competition.bin",
        "CompetitionEntry.bin",
        "CompetitionRegulation.bin",
    ):
        shutil.copyfile(os.path.join(GIGA, name), os.path.join(OUT, name))
    for name in (
        "Coach.bin",
        "Player.bin",
        "PlayerAssignment.bin",
        "Tactics.bin",
        "TacticsFormation.bin",
        "Team.bin",
    ):
        shutil.copyfile(os.path.join(GIGA_FULL, name), os.path.join(OUT, name))

    comp = load(BASE, "Competition.bin")
    regs = load(BASE, "CompetitionRegulation.bin")
    ents = load(BASE, "CompetitionEntry.bin")
    gcomp = load(GIGA, "Competition.bin")
    gregs = load(GIGA, "CompetitionRegulation.bin")
    gents = load(GIGA, "CompetitionEntry.bin")

    old_eid = max(
        int.from_bytes(ents[i * M.ENT + M.E_EID : i * M.ENT + M.E_EID + 4], "little")
        for i in range(len(ents) // M.ENT)
    )
    for n, cid in enumerate(ARG_CIDS):
        c = next(
            (
                gcomp[i * M.COMP : (i + 1) * M.COMP]
                for i in range(len(gcomp) // M.COMP)
                if M.comp_cid(gcomp, i * M.COMP) == cid
            ),
            None,
        )
        g = next(
            (
                gregs[i * M.REG : (i + 1) * M.REG]
                for i in range(len(gregs) // M.REG)
                if M.reg_cid(gregs, i * M.REG) == cid
            ),
            None,
        )
        if c is None or g is None:
            raise SystemExit("GigaPack does not carry cid %d" % cid)
        comp += bytearray(c)
        row = bytearray(g)
        row[M.R_ID : M.R_ID + 2] = (TOP_REG + n).to_bytes(2, "little")
        regs += row
        count = 0
        for i in range(len(gents) // M.ENT):
            e = gents[i * M.ENT : (i + 1) * M.ENT]
            if M.ent_cid(gents, i * M.ENT) == cid:
                row = bytearray(e)
                old_eid += 1
                row[M.E_EID : M.E_EID + 4] = old_eid.to_bytes(4, "little")
                ents += row
                count += 1
        print("cid %d -> regulation %d, %d entries" % (cid, TOP_REG + n, count))

    save("Competition.bin", comp)
    save("CompetitionRegulation.bin", regs)
    save("CompetitionEntry.bin", ents)
    print(
        "base: %d competitions, %d regulations, %d entries"
        % (len(comp) // M.COMP, len(regs) // M.REG, len(ents) // M.ENT)
    )


if __name__ == "__main__":
    main()
