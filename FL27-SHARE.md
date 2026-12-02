# FL27 world share

Branch: [`fl27/share-2026-12`](https://github.com/victormican/FootballLife-new-leagues/tree/fl27/share-2026-12)
on the fork `victormican/FootballLife-new-leagues`. Published 2026-12-02.

This branch collects the FL27 work on the test world `_FL26SouthAmerica`:
the competition fusion, the Classics rows, the Oceania/No-FIFA split, the native-entry
repair and the tools used to measure it.

## Start here

- [docs/research/fl27-share-status-20261202.md](docs/research/fl27-share-status-20261202.md):
  measured state, what was fixed, known issues, tools, reproduction and sharing checklist.
- [docs/research/fl27-world-fusion-20261202.md](docs/research/fl27-world-fusion-20261202.md):
  the Serie D / Primera C / Argentina merge, the 48-entry and six-bit limits, Oceania and No-FIFA.
- [docs/research/fl27-startup-20261202.md](docs/research/fl27-startup-20261202.md): the Swiss
  null-table crash and its guard.
- [docs/research/limits.md](docs/research/limits.md): the engine's size limits.

## Measured

- 16,293 teams, 3,603,340 players, 515,668 assignments.
- 2,751 competitions with entries; the largest has 48 entries; the native block is restored
  (244 native competitions, 3,574 entries; Africa 54 countries, North America 35, Asia 46).
- 200 senior national-team rows in the FIFA continents (55 UEFA, 10 CONMEBOL, 35 CONCACAF,
  46 AFC, 54 CAF); the club leagues and cups moved to the new group 13, Clubes.
- Caps 17,300 teams / 18,000 coaches / 4,096 regulations / 3,922,257 players.
- `tools/verify_world_share.py` passes; 45 old native team ids (89 rows) repaired.
- Classics: 3 club rows (48+48+4) + 3 selection rows (34+34+34) + 1 brands row; the 242 new
  teams are out of the native pool and the 11 native classics stay in it.
- 50 real flags regenerated; Spanish country names and `Sub-15/17/20/23` labels.

## Tools

- `tools/verify_world_share.py` - check a built world before sharing.
- `tools/repair_missing_entries.py` - map entry rows to the rebuilt club of the same name.
- `tools/fix_world_install.py` - one-shot fusion/regrouping of the installed world.
- `tools/restore_native_block.py` - restores the 210 native competitions from the GigaPack reference.
- `tools/flatten_selection_rows.py` - unique ids/flags for the 52 one-team selection rows.
- `tools/split_nofifa_two.py` - Monaco and Wallis and Futuna as rows of their own.
- `tools/feed_sub_from_academy.py` - 199 Sub teams with real Academy players and clubs.
- `tools/add_senior_national_rows.py` - 200 senior national-team rows and the Clubes group.
  (The earlier `tools/move_academy_subclubs.py` pass was reverted.)
- `tools/menu_layout_flat.py` - flat selections, Classics rows and Spanish names.
- `tools/fix_selection_flags.py` - 50 real flags, team emblems and Norfolk 313.
- `tools/native_guard.py` - check the game's 94 native competitions.
- `tools/classics_*.py` - Classics teams, flags and crests.

## Known issues

- The senior continents and the Clubes group are measured in the tables; the in-game
  visual check is the next step.
- Heligoland (flag 288) keeps its old placeholder; Classic Clubs are still 3 rows (48+48+4)
  because the slot budget does not allow 100 one-club rows.
- Country.bin expansion, teamwide15 and a full match/season/save are not verified.

The world tables, game assets and the game itself are not in this repository. Share the built
world separately and keep the game's assets and credits with it.
