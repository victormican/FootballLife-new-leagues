# FL27 world audit - 2026-12-02

Scope: `D:\SP Football Life 2027 - pruebas`, world `_FL26SouthAmerica`, caps set
`fl26caps.lua` (teams 17,300 / coaches 18,000 / regulations 4,096 / players 3,922,257).

## Tables

| Table | Rows | Cap | Free |
|---|---:|---:|---:|
| Team | 16,293 | 17,300 | 1,007 |
| Player | 3,603,340 | 3,922,257 | 318,917 |
| PlayerAssignment | 515,668 | - | - |
| Competition | 2,807 | cid space 4,096 | 1,469 cids |
| CompetitionRegulation | 3,508 | 4,096 | 588 rows |
| CompetitionEntry | 21,139 | - | - |
| Country | 255 | 255 (hard) | 0 |

- Competition ids: 2,627 used, highest 3,153; in the band 130..2047 only **3** are free, the
  rest of the space is 2048..4095.
- Regulation ids: 3,328 distinct, highest 64,001; 62,208 free of the 16-bit space.
- Select Team slots: 2,048 available, **1,827 used**, 156 free from 362 to 2047.

## World

- 1,799 `league` lines.
- Group slots: `0=305, 1=268, 2=92, 3=67, 4=71, 5=37, 6=11, 7=26, 8=57, 9=15, 10=853,
  11=17, 12=7`.
- Competitions with entries: 2,603; largest row 48; one team-0 placeholder (the game's own).
- Every league's `clubs=` equals its entries (0 mismatches); every entry names a team that
  exists in `Team.bin` (0 missing).
- Two competitions with no entries are the group header rows of groups 9 and 10
  (`Regional and historic`, `Youth teams`, cids 2565/2566): they exist for the emblem.

## Selections and assets

- Selection rows (groups 6-10): 962 competitions, **960 teams**, one per row; 0 teams without
  crest.
- Classics: 100 clubs in rows 48+48+4 (56 real + 44 `Classics N`); **62 without crest**
  (pending, the modern club's crest can be inherited).
- Group emblems: `emb_9900..9909` and `emb_9800..9803` written in their six variants (the game
  reads `_l/_ll/_b_l/_b_ll/_w_l/_w_ll`, there is no base file).

## Duplicates (Hito 5, partly done 2026-12-02)

- 3,905 team names repeated (native/world copies and Classics clones), 151 duplicate name rows
  over 114 competition-id pairs.  The native/world merge repointed 1,210 clubs in 90 pairs and
  deleted the orphan copies; see `fl27-duplicates-20261202.md` and
  `fl27-merge-plan-20261202.md`.
- **25 pairs remain** (both cids in 0..255) and **312 club-level groups** are duplicated across
  competitions; the full review is `fl27-review-20261202.md`.

## What the audit says

The world is complete for what was built: no missing teams, no league whose declared clubs
differ from its entries, the group tree holds the expected counts, and the caps have room
(1,007 teams, 318,917 players, 588 regulations).  The id bands to watch are the competition
ids in 130..2047 (3 free) and the Country.bin table (full at 255).
## Post-merge state (Hito 5, 2026-12-02)

After the native/world merge (`fl27-merge-plan-20261202.md`) and the orphan cleanup:

- Team: **15,081** rows (1,212 orphan doubles deleted; 2,219 ids free of 17,300, and 1,299 rows
  below the 16,380 handle ceiling).
- PlayerAssignment: **484,422** rows; **3,128,361** free agents.
- Tactics: **27,020** rows; TacticsFormation **891,660** rows; every tactics row names a team
  that exists and every formation key has its tactics row.
- CompetitionEntry: 21,139 rows, unchanged, every one naming an existing team.
- 1,210 duplicated clubs resolve to their world twin in 90 competition pairs; the game's
  Superliga BetPlay (cid 124, first division) stays out of the merge because our two namesakes
  are the U17/U19 cups (now renamed).