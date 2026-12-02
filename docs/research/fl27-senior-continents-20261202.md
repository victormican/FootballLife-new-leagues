# FL27 senior national teams in the FIFA continents - 2026-12-02

Scope: `D:\SP Football Life 2027 - pruebas`, world `_FL26SouthAmerica`.

## The problem

The continent rows of Select Team (UEFA, CONMEBOL, CONCACAF, AFC, CAF, OFC) were built
from the world's leagues.  Those leagues are the club competitions, so opening a country
showed its club divisions and cups, not its senior national team.  The OFC national teams
were the exception: group 6 (Oceania) already held eleven one-team rows.

## What changed

- **200 senior national-team rows.**  Every FIFA country of groups 0-4 got a one-team
  competition holding its senior national team (the same shape as the OFC rows of group 6:
  `tier=0 clubs=1`).  The competitions are `cid` 3002-3201, regulations 10111-11310,
  entries 1 each.  The Spanish country name is the competition name.
- **A synthetic country id per row.**  The rows use country ids 468-667, with the real
  country's flag copied to `flag_<id>[_l|_ll].png` and the Spanish/English name added to
  `confnames`.  The id is unique to the row, so `fl26confgroups` can flatten a
  country of one league to the league row directly (the same mechanism the OFC and Sub
  rows use).  Using the real id would have counted the country's club rows too and kept
  the extra country level.
- **Clubs moved to group 13, "Clubes".**  Every slot that was in groups 0-5 (840 slots:
  club leagues and the club cups that have a Select Team slot) moved to group 13, keeping
  its country.  Group 5 (OFC) is now empty; the OFC national rows stay in group 6
  (Oceania).  Groups 0-4 list only senior national teams.
- **DLL.**  `fl26confgroups.c`: `NG` 13 -> 14, the new group name "Clubes"/"Clubs",
  and the flatten branch now covers groups 0-10 (it was 6-10).  Group 13 is not flattened,
  so it keeps the country level over the club leagues.

## Measured

| Group | Slots | Contents |
|---|---:|---|
| 0 UEFA | 55 | senior national teams |
| 1 CONMEBOL | 10 | senior national teams |
| 2 CONCACAF | 35 | senior national teams |
| 3 AFC | 46 | senior national teams |
| 4 CAF | 54 | senior national teams |
| 5 OFC | 0 | empty (clubs moved to 13) |
| 6 Oceania | 11 | OFC senior national teams |
| 7 No-FIFA | 15 | unchanged |
| 8 CONIFA | 16 | unchanged |
| 9 Regional | 15 | unchanged |
| 10 Selecciones Sub | 853 | unchanged |
| 11 Clubes No-FIFA | 17 | unchanged |
| 12 Classics | 7 | unchanged |
| 13 Clubes | 840 | club leagues and cups |

Tables after the pass: 2,953 competitions, 3,654 regulations, 21,285 entries; 1,947
world leagues; largest competition 48.  Caps unchanged: 17,300 teams / 18,000 coaches /
4,096 regulations / 3,922,257 players.

## Verification

- `tools/verify_world_share.py`: PASS (max row 48, no empty rows, caps).
- `tools/native_guard.py`: the game's 244 competitions are there, 0 warnings.
- `test_confgroups`: 107 checks, 0 failed (with `-DFL26_CONFGROUPS_NO_FLATTEN`).
- Game log: `confgroups: ok -- ... (1974 slots, 1964 of them by country ...)`; the
  module initialized with the 14 groups.  `fl26comptab` appended the 200 new rows.
- In-game visual check: see the screenshot of the run after this pass.

## Tools and backup

- `tools/add_senior_national_rows.py`: creates the 200 rows, rewrites `confgroups`,
  writes the tables, copies the flags and builds the competition emblems from the senior
  team's crest.
- Backup: `livecpk/senior-rows-20261202-131457` (world file and the three tables).
- The old `tools/move_academy_subclubs.py` pass was reverted before this one; the Academy
  youth leagues are back in the continents' old slots and are now part of group 13 with
  the rest of the clubs.

## Pending

- The in-game visual check of a continent country (e.g. España) and of the new Clubes
  group.
- The country rows of group 13 still carry the club count in the row text; the club menu
  is the full club world, by country.
