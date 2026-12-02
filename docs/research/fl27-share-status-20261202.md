# FL27 world share status - 2026-12-02

Branch: [`fl27/share-2026-12`](https://github.com/victormican/FootballLife-new-leagues/tree/fl27/share-2026-12)
(fork `victormican/FootballLife-new-leagues`). Published 2026-12-02.
Scope: the test install `D:\SP Football Life 2027 - pruebas`, world `_FL26SouthAmerica`.
This document is the entry point for sharing the FL27 work: what was done, what is measured,
what is still broken and which tools reproduce it.

## Measured state

| Item | Value |
|---|---:|
| Teams (Team.bin) | 16,293 |
| Players (Player.bin) | 3,603,340 |
| Assignments (PlayerAssignment.bin) | 515,668 |
| Competition rows | 2,953 |
| Regulations | 3,654 |
| Entries | 21,285 |
| Competitions with entries | 2,751 |
| Largest competition | 48 entries |
| World league lines | 1,947 |
| Caps installed | teams 17,300 / coaches 18,000 / regulations 4,096 / players 3,922,257 |

`tools/verify_world_share.py` passes on this world: no list is truncated by the 48/63 limits,
no entry names a missing team (two team-0 placeholders remain in the Champions League and
the Copa do Brasil, which are the game's own TBD slots), and the caps are above the table
sizes.

## What was fixed in this branch

- **Classics were truncated.** A regulation stores its team count in six bits (`+0x0b & 0x3f`)
  and its club list holds 48. The three rows of 100/102/51 teams were read as 36/38/51.
  The Classics group now has 7 rows: 3 Classic Clubs rows (48+48+4), 3 Selecciones rows
  (34+34+34) and 1 Brands row with the 40 new brands. The 11 native brands stay in the native
  pool. Totals remain 100/102/40 new; every row is under 48.
- **Brazil had two Serie D.** GigaPack's 20-club `Brasileirao Serie D` (1321) sat beside the
  16 groups. Its 20 clubs (ids 70611-70630) now take their places inside the groups; the
  duplicate competition, regulation and world line were removed.
- **Colombia had two Primera C.** GigaPack's 19-club competition (703) sat beside the 27
  groups. Its 19 clubs now take their places in the groups; 703 was removed. `Primera C
  Especial` (543, 30 clubs) is the tier-3 parent of the groups and shares no club with them:
  it is not a duplicate and stays.
- **Argentina had two Primera C.** `Primera C Metropolitana` (1329, 28 clubs) sat beside the
  two zones 877/878 (14+14). The 28 clubs now take their places in the zones; 1329 was
  removed. All 96 Argentine competitions were compared; no other duplicate pair was found.
- **Oceania was one row.** The single 11-club competition became 11 one-team rows (slots
  1823-1833, group 6), one per nation, each with its own flag id.
- **No-FIFA was mixed.** The ten 30-club country leagues (slots 907-916) moved from group 7 to
  group 11 (Clubes No-FIFA, 17 leagues). Group 7 now holds national teams only.
- **Native leagues named clubs that no longer existed.** 45 old team ids (89 entry rows) were
  still referenced by Bundesliga, LaLiga, Serie B, Copa do Brasil and others. They were
  mapped by exact name (and a short alias table) to the rebuilt clubs: Leicester City,
  Wolfsburg, Zaragoza, Huesca, Tondela, Mirandes, Dender, Heidenheim, Fredericia, Livingston,
  Karagumruk, Paysandu and the rest. `tools/repair_missing_entries.py`; backup
  `livecpk/repair-entries-20261202-085326`.
- **Startup crash with fl26swiss.** The crash was `cont_begin` walking the competition owner
  before its table pool (`owner+0x78`) exists. It now returns 0 when the pool is null, so the
  first call is skipped and the later call builds normally. `tools/native/fl26swiss.dll` is
  the guarded build; the module is enabled again.
- **Regulations raised to 4,096** with the complete 866-key date plan and cup 186, so the 115
  home/continental cups keep their calendars. Caps set tracked as
  `sider/fl26caps...teams17300.coaches18000.regulations4096.m600000.f32000.lua`.
- **Native competitions guarded** by `tools/native_guard.py` and restored by
  `tools/native_lock.py`; 94 competitions present, 0 warnings.
- **Classic teams left the native pool.** The classic nibble (`Team.bin +0x4f` high nibble 1)
  was cleared on the 242 teams we created; the 11 native classics keep it. The new Classics
  group is their only menu.
- **Selections are flat.** The 14-team No-FIFA list became 14 rows (group 7: 26 rows), the
  42-team CONIFA list became 42 rows (group 8: 57), and Selecciones Sub lost its country level
  (853 teams in one list).
- **Spanish names and real flags.** confnames now carries the Spanish name from Country.bin for
  flag ids 1..255; the youth teams are `Afganistán Sub-15/17/20/23`. 50 flags were regenerated
  (Spanish regions, regional/CONIFA, No-FIFA) with their team emblems; Norfolk moved from flag
  298 to 313 and Chinese Taipei recovered 298.
- **Senior national teams in the FIFA continents.** The 200 FIFA countries of groups 0-4
  got a one-team competition holding their senior national team (cid 3002-3201, synthetic
  country ids 468-667 with the real flag and the Spanish/English name). The club leagues
  and cups moved to the new group 13, **Clubes** (840 slots); group 5 OFC is empty and the
  OFC national rows stay in group 6. `tools/add_senior_national_rows.py`; backup
  `livecpk/senior-rows-20261202-131457`. The earlier Sub Clubes pass was reverted.

## Tools

| Tool | What it does |
|---|---|
| `tools/verify_world_share.py` | Reads the tables and world file; fails on >48 entries, a team-count field above 63, a missing team id or caps below the tables. |
| `tools/repair_missing_entries.py` | Maps entry rows that name a removed team id to the club of the same name in the current Team.bin; `--apply` writes with a backup. |
| `tools/fix_world_install.py` | One-shot fix for the installed world: merges Serie D/Primera C/Argentina, splits Oceania and Classics, moves No-FIFA leagues. `--apply` writes with a backup. Do not rerun on an already fixed world (the source competitions are empty). |
| `tools/menu_layout_flat.py` | Classic nibble, Classics group, flat No-FIFA/CONIFA/Sub, Spanish confnames and youth names. |
| `tools/flatten_selection_rows.py` | Unique country ids, flags and Spanish names for the 52 one-team selection rows; works with the new DLL flatten. |
| `tools/split_nofifa_two.py` | Moves Monaco and Wallis and Futuna out of the 14-team No-FIFA row into rows of their own. |
| `tools/feed_sub_from_academy.py` | Replaces the generic players of 199 Sub teams with real Academy players of the same nationality, keeping their club. |
| `tools/add_senior_national_rows.py` | Creates the 200 senior national-team rows, moves the club slots to group 13 (Clubes), copies flags and writes the competition emblems. |
| `tools/restore_native_block.py` | Restores the 210 native competitions from the GigaPack reference, mapping every club by name. |
| `tools/fix_selection_flags.py` | Regenerates 50 flags and team emblems; moves Norfolk to flag 313 and restores 298. |
| `tools/regroup_selection_rows.py` | Writes the grouped Classics/No-FIFA/CONIFA rows (48/34/14/42) with slot:group order and tier 0. |
| `tools/make_group_rows_inert.py` | Sets the grouping rows to tier 0 so the calendar does not schedule them. |
| `tools/native_guard.py` | Checks the 94 native competitions and their regulations. |
| `tools/native_lock.py` | Restores the native competition/regulation records byte for byte (see limits below). |
| `tools/classics_layer.py` | Builds the Classics teams, squads and assignments from the NewLife pack. |
| `tools/classics_slots.py`, `classics_groups.py` | Historical slot/group builders; the current split is in `fix_world_install.py`. |
| `tools/classics_flags.py`, `classics_crests.py` | Gold flags and crests for the Classics layer. |
| `tools/national_extra.py` | Regional/CONIFA/No-FIFA/Youth national teams, slots and flags. |
| `tools/asset_map_from_world.py`, `tools/giga_visuals.py` | Map GigaPack crests/logos to the built ids. |
| `tools/patchset.py`, `tools/datecave.py` | Capacity sets and the date table for the 4,096 regulations. |
| `tools/native/fl26swiss.c` | League phase/calendar module; guarded `cont_begin`. Build with `tools/native/build-swiss.sh`. |
| `tools/native/fl26confgroups.c` | Select Team/Competition Info tree; 14 groups including Clubes and Classics. |
| `tools/test_b513_cupwinner.py`, `test_cidwide.py`, `test_league_band.py`, `test_ledger_shrunk_cup.py` | Native and data tests used during the work. |

## Reproduce

```powershell
# 1. Back up the world, tables and sider.ini first.
python tools/repair_missing_entries.py --world <world> --base <base Team.bin> --apply
python tools/fix_world_install.py --world <world> --apply
python tools/menu_layout_flat.py --world <world> --apply
python tools/fix_selection_flags.py --world <world> --apply
python tools/verify_world_share.py --world <world> --caps <fl26caps.lua>
python tools/native_guard.py --world <world>
```

`fix_world_install.py` is one-shot for the pre-fix world. It refuses to lose a GigaPack club:
if any club has no place in its groups it aborts before writing. Both writers keep a
timestamped backup under `livecpk/`.

## Known issues and not verified

- **The corrected menus have not been checked visually by the user yet.** The game reaches the
  FL27 `INGRESAR` screen with fl26swiss enabled, the module logs `OK: Lua module initialized`,
  and there is no APPCRASH; the Select Team rows are measured in the tables, not seen.
- **Classic Clubs are still three rows.** 100 one-club rows would need about 97 slots more than
  the 2,048-slot budget has after the nations and the splits. They stay 48+48+4 and remain the
  fictional/classic set.
- **The continent country folders still contain club leagues.** The continent level is the FIFA
  country set (56/10/35/46/54/12); the clubs under each country need a slot-to-competition map
  to move them to a separate Clubes group. Not done yet.
- **The native block is restored** from the GigaPack reference: 210 competitions, 3,111 mapped
  entries, 232 native competitions with 3,574 entries. Africa now has 54 countries, North
  America 35 and Asia 46. The old `native_guard` baseline is older (94 competitions/16 Belgian
  clubs), so its report is not the reference for this world.
- **Sub Clubes is a new group 13** with the 34 Academy youth leagues/cups; the continent
groups no longer list them. The native senior club leagues remain under their countries.
- **653 Sub teams still have generic players.** The Academy pack covers 104 nationalities;
  199 teams have 26 players and were filled, the rest keep their previous rosters.
- **The world takes minutes to load.** It has 1,745 leagues. The Swiss club-list watch was
  disabled and INGRESAR arrives in about 220 s with the native block, but the main menu still
  takes minutes.
- **Heligoland (flag 288) keeps its old placeholder.** No usable flag file was found; the rest
  of the 50 flags were regenerated.
- **Native lock can duplicate memberships.** It restores records byte for byte and can leave a
  club in two leagues or collide a RID with a new calendar. The guard omits CID 1 and 24, so its
  `94 present` is not a full existence check.
- **Country.bin expansion is not validated.** The file has 255 rows; the isolated test started
  with 256/257 rows, but Edit, a match and a save were not checked. `_FL26CountryTest` is
  disabled.
- **Teamwide15 is not verified.** A test world/tools exist (`prepare_teamwide_test.py`,
  `run_teamwide_test.ps1`, 17,060/17,300 sets) but real 15-bit handles above 16,380 were not
  proven.
- **Assets are not complete by identity.** 38 Classics crests had an exact modern twin; 102 had
  no exact-name match. Kits and badges for every merged club still need a visual pass.
- **Matches, a full season and saves are not verified.** Only startup and table integrity are.
- **The build is not fully reproducible from staging.** The last Classics/fusion pass wrote to
  the installed world; `out/world-unified` and `native_lock` exist, but a clean staged build has
  not been re-run end to end.
- **Some plans are historical.** `docs/research/final-world-plan.md` is the 2026-12-01 plan
  (40-player clubs, Classics 250); the current decisions are 30 real players per Classic club,
  26 per nation, 100/102/50 and caps 17,300/4,096.

## Sharing checklist

- Branch: `fl27/share-2026-12`; push with `git push -u origin fl27/share-2026-12`.
- Generated capacity variants are ignored: `patches/teams-coaches-*.json` and
  `sider/fl26caps.teams-coaches-*.lua`. The canonical 17,300/4,096 set stays tracked.
- The world tables, assets and the game itself are not in this repository. Share the built
  world separately and keep the game's assets and credits with it.
- No game executable, CPK, save or licence file is committed.

## Commits used

- `9a80319` share status, limits, known issues and reproduction
- `6814539` branch cover and published links
- `bd593af` flat menus, classic pool split and 50 real flags
- `e81ac49` world verifier, native-entry repair and teamwide tools
- `1156495` build, caps and slot tooling update
- `36c7afb` fusion of Serie D/Primera C/Argentina, Oceania/No-FIFA/Classics grouping, Swiss guard
- `e672425` startup evidence and workaround
- `55cafa1` three Classics grouping slots
- `7997000` Classics header slot 0 crash
- `288eab9` Classics three levels and PES United
- `8d26b40` caps 17,300 teams / 4,096 regulations
- `615c838` native competition lock and asset map
- `7dc5956` native restore and no competition recycling

Backups from this pass: `livecpk/fix-world-20261202-080501`,
`livecpk/fix-entry-clean-20261202-080713`, `livecpk/repair-entries-20261202-085326`.
