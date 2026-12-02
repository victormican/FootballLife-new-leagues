# Combined FL27 world: GigaPack base, OFC donor, Argentina PR171 and Academy

Draft for a future pull request. It documents what the branch adds and how to
build, install and verify it.

## Summary

One playable FL27 world, `_FL26SouthAmerica`, built with **GigaPack 1.0 as the
immutable base** and **GigaPack OFC as a donor**:

- every GigaPack league, club, cup, id and asset stays;
- every OFC-only league, squad entry, crest, emblem, kit and trophy missing from
  GigaPack is carried forward and re-mapped to the final ids;
- Wikipedia/2026 Canadian names are kept as standalone aliases of the real OFC
  pyramid;
- Argentina PR171 supplies its 86 leagues and its real kits and crests;
- the Global Youth Academy pack adds 50 youth leagues, 852 clubs, squads, kits
  and crests;
- the requested non-FIFA rows are synthesised because `Country.bin` is full;
- the limits are raised (cids 4096, base ids 2176, slots 1898, rows 4096,
  regulations 2176);
- the CONIFA menu has the Non-FIFA Clubs group and the youth group;
- names are bilingual through `fl26lang.txt`.

## New and changed files

- `tools/requested_expansion.py`: OFC league/squad donor, Canadian aliases,
  rowless leagues, confgroups/finish, exclusive pictures.
- `tools/author_assets.py`: Argentina PR171 kits and crests. The author writes
  uniform folders as `team_id - 65536`; the module maps them by
  `newlife_tid` and then by league+name to the final plan.
- `tools/build_world_combined.py`: GigaPack base, Argentina/Brazil merges,
  Academy, OFC injection, limit constants, Phase 0 timers.
- `tools/install_world_combined.py`: GigaPack/OFC/Argentina assets, wide
  modules, backups, `--assets-only`.
- `tools/academy_pack.py`: Academy pack into the recipe.
- `tools/national_extra.py`, `tools/add_national_groups.py`: national/youth
  groups and flags.
- `tools/native/fl26confgroups.c`: 12 groups including Non-FIFA Clubs.
- `sider/experimental/fl26catlist.wide.lua`, `fl26comptab.wide.lua`,
  `fl26editlist.wide.lua`: 4095 links, 4096 rows, 1898 slots.
- `patches/...regulations2176...json` and its Lua: raised caps.

## Build

```powershell
$env:TEMP='D:\opencode-world-build\temp'
$env:TMP='D:\opencode-world-build\temp'
$env:FL26_WORLD_OUT='D:\opencode-world-build\world-combined-final'
$env:FL26_GIGA_PLAN='C:\Users\viarm\AppData\Local\Temp\opencode\gigapack\SiderAddons\livecpk\_FL26Megapack\leaguebuilder-plan.json'
$env:FL26_GIGA_ZIP='C:\Users\viarm\Downloads\GigaPack-1.0.zip'
$env:FL26_CAPS_GAME='D:\SP Football Life 2027 - pruebas'
.venv\Scripts\python.exe -u tools\build_world_combined.py
```

`--plan-only` writes the plan and stops. `--profile` writes
`build-profile.out`. The Build prints `[time]` marks per phase and the
`leaguebuilder` `time:` line.

## Install

```powershell
.venv\Scripts\python.exe -u tools\install_world_combined.py
.venv\Scripts\python.exe -u tools\install_world_combined.py --assets-only
```

The installer only touches `D:\SP Football Life 2027 - pruebas`, keeps the
old world as `.old`, and activates `_FL26SouthAmerica` in `sider.ini`.
`--assets-only` copies pictures and kits into the installed world without
rebuilding tables.

## Verification

- 832 leagues, unique rid/cid/slot/name.
- 60 OFC-only leagues, 3 Canadian aliases, 17 rowless rows.
- Group 11 `Non-FIFA Clubs`; youth group 10; flags and `confnames` written.
- 50 Academy leagues, 852 clubs, 25,713 player changes.
- Argentina: 438/438 uniform folders mapped, 3,066 assets.
- OFC: 5,988 exclusive pictures/kits; trophies already shared with GigaPack.
- Caps: `regulations2176`, `NSLOTS=1898`, `LINKS_MAX=4095`,
  `MAX_ROWS=4096`.
- Modules: `fl26caps.lua`, `fl26match.lua`, `fl26confgroups.lua/.dll`,
  `fl26lang.txt`, the wide Lua/DLL set, `fl26swiss.lua`.
- Game: load the test copy, check Select Team, CONIFA menu, kits, crests and
  names in Spanish and English.

## Known limits

- OFC leagues whose new clubs have no `players` entries in the OFC plan get
  generated 30-player squads. Their `Player.bin` records have new ids that are
  not in the base; importing them would need recreating the 97 fields.
- `giga-visual-map.json` has 0 clubs and 317 competitions because `plan()`
  now stores team ids in `prev_teams`; `_map_ids` and `author_assets.team_map`
  read `prev_teams` as a fallback.
- The combined world is large; a full Build is CPU-bound (see
  `build-performance.md`). Use `--assets-only` for picture-only updates.

## Checklist for the PR

- [ ] `python -m py_compile` on the touched tools.
- [ ] `--plan-only` with the plan above.
- [ ] Full Build and install in the `- pruebas` copy.
- [ ] Select Team, CONIFA menu, Non-FIFA Clubs, youth group.
- [ ] Argentina kits, OFC crests, GigaPack trophies.
- [ ] Spanish and English names.
- [ ] No GigaPack league, club, cup, id or asset lost.

## Limit raised: regulations 4096

The combined world uses 115 home/continental cups and needs more than the old
2,176 regulation rows. The caps set was regenerated at **regulations=4096** with
the complete 866-key date plan and cup 186, so every cup keeps its calendar.
`BASE_ID_LIMIT` is 4096 when WIDE; `datecave.WIDE_TABLE_SIZE` stays 2176 (the
extra regulations are stage ids, the date table maps base ids).
