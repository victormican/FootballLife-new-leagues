"""Flags of Brazil and its states for the Select Team folders of the state pyramids.

`level_folders` gives the `Estatales` folder Brazil's flag and each state championship
folder its own flag; the files are drawn as competition emblems (emb_<cid>) so the
DLL's folder-emblem lookup can show them.  The pictures are kept in the repository:
a Build never needs the network.
"""

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "state_flags")

BRAZIL_CID = 9700
STATE_CID_BASE = 9701

LABELS = {
    "AC": "Acreano",
    "AL": "Alagoano",
    "AP": "Amapaense",
    "AM": "Amazonense",
    "BA": "Baiano",
    "CE": "Cearense",
    "DF": "Candango",
    "ES": "Capixaba",
    "GO": "Goiano",
    "MA": "Maranhense",
    "MT": "Mato-Grossense",
    "MS": "Sul-Mato-Grossense",
    "MG": "Mineiro",
    "PA": "Paraense",
    "PB": "Paraibano",
    "PR": "Paranaense",
    "PE": "Pernambucano",
    "PI": "Piauiense",
    "RJ": "Carioca",
    "RN": "Potiguar",
    "RO": "Rondoniense",
    "RR": "Roraimense",
    "RS": "Gaucho",
    "SC": "Catarinense",
    "SE": "Sergipano",
    "SP": "Paulista",
    "TO": "Tocantinense",
}
STATE_CID = {uf: STATE_CID_BASE + i for i, uf in enumerate(sorted(LABELS))}
LABEL_UF = {re.sub(r"[^a-z0-9]", "", label.lower()): uf for uf, label in LABELS.items()}


def uf_of_label(label):
    """The UF of a folder name such as `Campeonato Carioca`, or None."""
    name = re.sub(r"^campeonato\s+", "", str(label or ""), flags=re.I)
    return LABEL_UF.get(re.sub(r"[^a-z0-9]", "", name.lower()))


def source(uf):
    """The local PNG of Brazil (`BR`) or one of its states."""
    return os.path.join(DATA, str(uf).upper() + ".png")


def jobs():
    """[(competition id, folder name, picture)] for the Build's picture jobs."""
    out = [[BRAZIL_CID, "Estatales", source("BR")]]
    for uf in sorted(LABELS):
        out.append([STATE_CID[uf], "Campeonato " + LABELS[uf], source(uf)])
    return out
