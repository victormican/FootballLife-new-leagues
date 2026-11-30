# Mod Studio panels suggested by the combined-world work

Audience: MatoZanato and Mod Studio maintainers. These panels come from the
FL27 combined world (GigaPack base + OFC donor + Argentina PR171 + Academy) and
from the Build-time analysis of 30.11.2026.

## 1. Build Timeline (highest priority)

Live list of Build phases with elapsed time and progress:

- clubs and tables
- squads
- players
- faces
- cups and the world file
- pictures and kits
- regions and the swap

Data already exists in `leaguebuilder.build` (`laps`); Phase 0 prints it.
Actions: cancel, copy timings, open the profile. ETA from the previous Build of
the same world.

## 2. Incremental Build

Checkboxes and a "Build only changes" button:

- Replan / reuse the previous plan
- Rebuild tables
- Rebuild squads (only clubs whose recipe changed)
- Rebuild faces (only changed players)
- Copy assets (GigaPack, OFC, Argentina)
- Install into the game

Show the diff: new/removed/changed leagues, clubs, players and pictures.
Backed by per-club hashes and the previous world's Player.bin.

## 3. Asset Auditor

Per source (GigaPack, OFC, Academy, Argentina):

- crests, league emblems, kits, faces, trophies: present / missing / unmapped
- ids that changed between the source plan and the final plan
- one-click "re-map ids" and "copy missing"

This would have caught the Argentina `team_id - 65536` convention immediately.

## 4. ID Map

Visual table of source id -> final id:

- NewLife id, team id, competition id, regulation id
- collisions, unmapped clubs, kept game clubs
- filter by league/country/source; export CSV

## 5. Source Import

One card per source with toggles:

- leagues, squads, kits, crests, trophies, faces, scoreboards
- "take only what the base does not have" (the GigaPack/OFC rule)
- preview counts before importing

## 6. Build Cache

Show and clear:

- parsed plans and recipes (280 MB / 220 MB)
- visual maps
- unpacked Academy pack (3.87 GiB)
- face/portrait cache
- previous world used as incremental base

Size, last use, and a "clear" button per entry.

## 7. Preflight

Run before Build and list problems with fixes:

- duplicate rid/cid/slot/name
- clubs < 30, missing 3 keepers
- regulations above the caps
- country rows missing from Country.bin
- promotions that send more clubs than the league has
- unmapped crests/kits

## 8. Profiler

Top functions by cumulative time for the last Build, with a link to the source
line and a "repeat with cProfile" button.

## Suggested order

1. Build Timeline (cheap, immediate visibility).
2. Preflight (prevents failed Builds).
3. Asset Auditor (catches the mapping bugs).
4. Incremental Build (the big win).
5. Source Import, ID Map, Build Cache, Profiler.
