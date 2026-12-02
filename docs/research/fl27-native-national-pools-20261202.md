# Native national-team lists: seniors only - 2026-12-02

Scope: `D:\SP Football Life 2027 - pruebas`, world `_FL26SouthAmerica`.

## The mistake this corrects

The change of commit `0e6f865` read the confederation rows of Select Team (`+ UEFA`,
`+ CONMEBOL`, ...) as if they were the native continent menus.  It moved every club league to a
new "Clubes" group and added 200 one-team national rows to groups 0-4.  That was wrong:

- `+ UEFA`, `+ CONMEBOL`, `+ CONCACAF`, `+ AFC`, `+ CAF` and `+ OFC` are the **leagues and
  clubs** of each confederation, Academy included.  They are the user's club browser.
- **Europa, Africa, Norte y Centroamerica, America del Sur and Asia** are the game's own lists,
  and they are for **senior national teams**, one per country.
- **Oceania** is our own menu for the FIFA national teams of Oceania; CONIFA, No-FIFA,
  Regional and Sub are selection menus of their own.

The change was reverted in full (`git revert 0e6f865`): the 200 competitions, their synthetic
country ids, the "Clubes" group and the DLL's 14th group are gone, and the 840 club slots are
back in groups 0-5 with Academy where it was.

## What actually fixes the duplicated selections

The five native lists are stored by the game as one team list each.  With the world's teams
they held 288 (Europa), 301 (Africa), 189 (North/Central America), 51 (South America) and 434
(Asia) entries: every senior team **plus** its Sub-15/17/20/23 clones, the Classics sides and
the other extra selections.  The menu prints the country of each team, so the same country
appeared three, four or five times.

`fl26confgroups.dll` now keeps, per native slot, the ids the world file declares, and:

- filters a row of a native slot at init, when the game rebuilds the vector behind our back, and
  when a row is inserted after init;
- keeps the surviving teams in their original order, drops duplicates and moves the row's team
  cursor to the surviving position (0 when the team it pointed at was dropped);
- never edits the game's row: the filtered copy is built in a buffer of ours before the game's
  deep copy reads it, so the `push_back` of the insert hook is safe;
- leaves the other rows (Sub, CONIFA, No-FIFA, Regional, Classics, clubs) untouched.

The ids come from `fl26world.txt`:

```
nationals slot=0 teams=1,2,3,... name=Europa
nationals slot=1 teams=32,33,... name=Africa
...
```

written by `tools/senior_national_pools.py`.  It takes every team of `Team.bin` with the
national bit (`+0x53 & 0x80`), whose `Country.bin` confederation maps to the slot (UEFA 2 ->
slot 0, CAF 5 -> 1, CONCACAF 6 -> 2, CONMEBOL 4 -> 3, AFC 3 -> 4), excluding the teams of the
world's selection groups (Oceania, No-FIFA, CONIFA, Regional, Sub, Classics) and any name that
is a Sub/Classics/Women side.  It refuses to write if a country has more than one candidate.

## Measured

| Native row | Before | After |
|---|---:|---:|
| Europa | 288 | 55 |
| Africa | 301 | 54 |
| Norte y Centroamerica | 189 | 35 |
| America del Sur | 51 | 10 |
| Asia | 434 | 46 |

Every country appears exactly once.  Oceania keeps its 11 teams in group 6, and the Sub group
keeps its 853 rows.

## Verification

- `tools/test_confgroups_dll.py`: 144 checks of the native C drill (including the filter, the
  dedupe, the cursor remap, the late insert and a repeated init) and 70 checks of the DLL and
  loader, 0 failed.
- Runtime dump of the live game (`out/audit_native_lists.py`): the five master rows hold
  55 / 54 / 35 / 10 / 46 teams, all unique.
- `tools/native_guard.py`: the game's 244 competitions, 0 warnings.
- `tools/verify_world_share.py`: PASS (max row 48, no empty rows, caps).
- In game: Select Team > Partido de seleccion opens "Europa" with Albania, Andorra, Armenia,
  Austria... one row per country.

## Tools and backup

- `tools/senior_national_pools.py` - writes the `nationals` lines; also called at the end of
  `tools/build_world_combined.py`.
- `sider/experimental/fl26confgroups.lua` - reads them and hands them to the DLL.
- `tools/native/fl26confgroups.c` - the filter and the new exports
  `fl26_confgroups_national` / `fl26_confgroups_national_name`.
- Backup of the previous installed state: `livecpk/menu-restore-20261202-135203`.
- Tables restored from `livecpk/senior-rows-20261202-131457` (the state before `0e6f865`).