# FL27 world fusion - 2026-12-02

Scope: D:\SP Football Life 2027 - pruebas, world _FL26SouthAmerica.

## What was wrong

- A regulation stores its team count in six bits (+0x0b & 0x3f), and the club list holds 48. The three Classics competitions had 100, 102 and 51 entries: the game read 36, 38 and 51.
- Brazil had two Serie D competitions: GigaPack's 20-club Brasileirao Serie D (1321) and the 16 groups (1013-1022, 1024-1029). The same clubs existed twice with different team ids.
- Colombia had GigaPack's 19-club Primera C (703) beside the 27 groups (986-1012), again with two ids per club. Primera C Especial (543, 30 clubs) is the tier-3 parent of the groups and shares no club with them: it is not a duplicate.
- Argentina had Primera C Metropolitana (1329, 28 clubs) beside the two zones 877/878 (14 + 14). An audit of all 96 Argentine competitions found no other duplicate pair.
- Oceania was one 11-club competition on one slot, so the group did not list its nations.
- The No-FIFA group held ten 30-club country leagues beside its national teams.

## What was written

tools/fix_world_install.py --world <world> --apply:

- Serie D: every GigaPack club (70611-70630) replaced its duplicate in the groups; 1321 and its regulation were emptied and its world line removed.
- Primera C Colombia: the 19 GigaPack clubs replaced their duplicates in the 27 groups; 703 removed.
- Argentina Primera C: the 28 GigaPack clubs replaced their duplicates in 877/878; 1329 removed.
- Oceania: 11 one-team competitions (2600-2610, slots 1823-1833) under group 6, each with the nation's flag id; competition 4000 removed.
- Classics: 3 + 3 + 2 rows of at most 48 (2611-2618, slots 1834-1841) under group 12; the three oversized competitions 2568-2570 removed. Totals stay 100 / 102 / 51.
- No-FIFA: slots 907-916 moved from group 7 to group 11; group 7 keeps national teams only.
- Entries of removed competitions were dropped from the table, not left as competition 0.
- The empty 0-club Non-FIFA Clubs row (1819) was unmapped from group 11.

Backups: livecpk/fix-world-20261202-080501 (tables and world file) and livecpk/fix-entry-clean-20261202-080713 (entry table).

## Verified

- No competition has more than 48 entries; Classics totals 100/102/51 in 8 rows.
- All 20 Serie D, 19 Primera C and 28 Argentina GigaPack ids sit in their groups, with no duplicate team id in a group.
- Groups: 6 = 11 slots, 7 = 12 single teams + the 14-team No-FIFA list, 11 = 17 leagues, 12 = 8 rows.
- native guard: the game's 94 competitions are there (0 warnings).
- Game started with fl26swiss enabled and the null-table guard; process alive, no APPCRASH, module initialized. Menu and the corrected lists still need the user's visual check.

## Native entries repaired

45 team ids that no longer existed were still referenced by 89 rows of the game's own
competitions (Leicester City, Wolfsburg, Zaragoza, Huesca, Tondela, Mirandes, Dender,
Heidenheim, Fredericia, Livingston, Karagumruk, Paysandu and others). `tools/repair_missing_entries.py`
read the old name from the base `Team.bin` and mapped it to the rebuilt club with the same name;
backup `livecpk/repair-entries-20261202-085326`. Two team-0 placeholders remain in the Champions
League and the Copa do Brasil, which are the game's own TBD slots.

`tools/verify_world_share.py` now passes: 2,433 competitions with entries, largest 48, no entry
names a missing team, caps 17,300 / 18,000 / 4,096 / 3,922,257 above the tables.

## Not done here

- Synthetic flags for regional/CONIFA/No-FIFA nations are still placeholders (Croatia / flag 200) and Norfolk Island still uses Chinese Taipei's flag id 298.
- The 14-team No-FIFA list and the 42-team CONIFA list are still single competitions; they may be split into per-nation rows like Oceania if that is wanted.