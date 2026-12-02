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
- 2,433 competitions with entries; the largest has 48 entries.
- Caps 17,300 teams / 18,000 coaches / 4,096 regulations / 3,922,257 players.
- `tools/verify_world_share.py` passes; 45 old native team ids (89 rows) repaired.

## Tools

- `tools/verify_world_share.py` - check a built world before sharing.
- `tools/repair_missing_entries.py` - map entry rows to the rebuilt club of the same name.
- `tools/fix_world_install.py` - one-shot fusion/regrouping of the installed world.
- `tools/native_guard.py` - check the game's 94 native competitions.
- `tools/classics_*.py` - Classics teams, flags and crests.

## Known issues

- The corrected menus are measured in the tables but not yet checked visually by the user.
- Synthetic regional/CONIFA/No-FIFA flags are still placeholders; Norfolk shares flag id 298
  with Chinese Taipei.
- The 14-team No-FIFA and 42-team CONIFA lists are still one row each.
- Country.bin expansion, teamwide15 and a full match/season/save are not verified.

The world tables, game assets and the game itself are not in this repository. Share the built
world separately and keep the game's assets and credits with it.
