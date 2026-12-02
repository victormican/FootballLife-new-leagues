# FL27 menu layout and selection flags - 2026-12-02

> **Update after the audit (2026-12-02, later):** the 102 one-club Classic Nations rows below
> were regrouped into 3 rows of 34 because a country row listing one club was the wrong menu.
> The final layout is in [fl27-audit-20261202.md](fl27-audit-20261202.md): Classics 7 rows,
> No-FIFA 14 in one row and CONIFA 42 in one row.

Scope: `D:\SP Football Life 2027 - pruebas`, world `_FL26SouthAmerica`.

## What changed

- **Classic teams left the native pool.** The 242 teams we created had the classic nibble
  (`Team.bin +0x4f` high nibble = 1), so the game also listed them in its own Classic Teams
  pool. The nibble was cleared for those 242; the 11 native classics (900-910) keep it.
  The new Classics group is now their only menu.
- **The Classics group is flat for nations.** It has 106 rows: 3 rows of Classic Clubs
  (48+48+4, the 48-entry list limit), **102 rows of Classic Nations** (one per nation, no
  country submenus) and 1 Brands row with the 40 new brands. The 11 native brands stay in
  the native pool and are not repeated.
- **No-FIFA and CONIFA are flat.** The 14-team No-FIFA list became 14 rows (group 7 now 26
  rows) and the 42-team CONIFA list became 42 rows (group 8 now 57).
- **Selecciones Sub has no country level.** The 853 youth teams are one list under the group;
  the country folders were removed.
- **Spanish names.** `confnames` now carries the Spanish name from `Country.bin` column 0 for
  flag ids 1..255 (`Afganistán`, `Brasil`, `Países Bajos`...). The youth competitions and
  teams were renamed to `<country> Sub-15/17/20/23`.
- **Real flags.** 50 flags were regenerated from the game's own `sider/flags`, Wikipedia page
  images and Wikimedia Commons: the 14 Spanish regions, the regional/CONIFA teams, the 12
  No-FIFA teams and the 14-team list flags. Team emblems `e_<id>_r*.png` were written too.
  Norfolk Island moved from flag 298 (Chinese Taipei) to 313; flag 298 was restored to
  Chinese Taipei.

## Measured

| Group | Rows before | Rows after |
|---|---:|---:|
| 6 Oceania | 11 | 11 |
| 7 No-FIFA | 13 | 26 |
| 8 CONIFA | 16 | 57 |
| 9 Regional | 15 | 15 |
| 10 Selecciones Sub | 853 + country level | 853, flat |
| 11 Clubes No-FIFA | 17 | 17 |
| 12 Classics | 8 | 106 |

- Team classic nibble: 11 (only the native classics).
- Tables: 16,293 teams, 3,603,340 players, 515,668 assignments, 2,625 competitions,
  3,157 regulations, 19,358 entries; 2,585 competitions with entries, largest 48.
- `tools/verify_world_share.py`: PASS.
- Game started with `fl26swiss` enabled, no APPCRASH; the corrected menus still need the
  user's visual check.

## Tools

- `tools/menu_layout_flat.py`: one-shot layout pass (classic nibble, group 12, No-FIFA/CONIFA
  split, Sub flattening, Spanish names).
- `tools/fix_selection_flags.py`: downloads/regenerates the 50 flags and team emblems; moves
  Norfolk to 313.

Backups: `livecpk/menu-flat-20261202-092509` and
`livecpk/flags-fix-20261202-093241`.

## Limits

- Classic Clubs still cannot be one row per club: 100 rows would need about 97 slots more
  than the 2,048-slot budget allows after the nations and the splits. They stay in three
  rows of at most 48.
- Heligoland (flag 288) keeps its old placeholder; no usable flag file was found.
- A few CONIFA identity names have no official flag page and keep the previous art.
- The game's corrected menus have not been seen by the user yet.
