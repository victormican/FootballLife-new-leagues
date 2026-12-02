# Selection crests and group icons - 2026-12-02

Scope: `D:\SP Football Life 2027 - pruebas`, world `_FL26SouthAmerica`.

## What was missing

The selection groups (Oceania, No-FIFA, CONIFA, Regional and Sub) are one-team competitions.
Select Team draws a league's row with the emblem of its competition, `emb_<cid>*.png`, and a
team with the crest of its own id, `e_<tid>_r*.png`.  Neither existed for our creations:

- the 910 selection competitions had no `emb_<cid>` at all, so every row fell back to the
  generic CUSTOM CUP, and the group header rows (`+ Oceania`, `+ No-FIFA`, ...) had no emblem
  either (`emblems=` only carried the Classics row);
- 853 teams (the Sub set) had no `e_<tid>` crest, so their team panel showed a placeholder.

## What the pass writes

`tools/selection_emblems.py` (idempotent; also called at the end of
`tools/build_world_combined.py`):

1. **853 crests** for the teams without one, from the flag of their country
   (`flag_<fid>_ll.png`), in the three sizes the game reads (128/256/512).
2. **910 competition emblems**, six variants each, from the team's crest (or its country flag),
   so every selection row and the big panel show the flag.
3. **Four group emblems** `emb_9906..9909` (No-FIFA, CONIFA, Regional, Sub) and the
   `emblems=` field of the confgroups line:
   `6:9905,7:9906,8:9907,9:9908,10:9909,12:2900` (Oceania wears the OFC logo, `emb_9905`).

## Measured

- Emblems on disk after the pass: 15,299 (was 9,999); crests: 78,849 (was 76,290).
- In game: Oceania opens with Nueva Zelanda's flag as the big icon and Samoa Americana,
  Islas Cook and Fiyi with their flags in the list.
- The club rows of the confederation groups are untouched: the pass writes pictures only.

## The clubs that list one team

`+ UEFA`, `+ CONMEBOL`, `+ CONCACAF` and `+ AFC` are the club browsers and they are back to
their pre-`0e6f865` state.  Some of their leagues list a single club in Select Team; that is
the known slot-to-competition issue recorded in `fl27-share-status-20261202.md` ("the clubs
under each country need a slot-to-competition map"), not something this pass changes: the
counts measured before and after are identical (LaLiga 1/1, Premier League 1/1, Serie A 20/20).

## Backup

`livecpk/menu-restore-20261202-135203` holds the tables and world of the previous state; the
pictures are additive and no file was replaced.