# Build performance: measuring and shortening a world Build

Status: Phase 0 implemented 30.11.2026. This note records the baseline, the
instrumentation now in the tree, the optimization plan and the incremental
design.

## Baseline (combined FL27 world, 30.11.2026)

| Stage | Time |
|---|---|
| `--plan-only` (832 leagues) | 2 min 34 s |
| full Build, plan phase | 2 min 18 s |
| full Build, `leaguebuilder.build` | > 30 min (CPU-bound, one core) |
| previous full Build | killed after ~1 h 40 min |

The process was CPU-bound: 1,812 s of CPU and 1.9 GB RAM at 11:37.
`leaguebuilder.build` used to receive `log=build_log`, a list; its `lap`
lines were collected and then discarded, so a long Build looked frozen and the
phase split was invisible.

## Phase 0: instrumentation (done)

- `leaguebuilder.build` prints each `lap` as it closes when
  `FL26_BUILD_TIMES` is set:
  `time: clubs and tables N s`, `squads`, `players`, `faces`,
  `cups and the world file`, `pictures and kits`, `regions and the swap`.
- `tools/build_world_combined.py` sets `FL26_BUILD_TIMES=1` and prints
  `[time] <phase> <delta> (total)` after every major stage: load plans,
  recipes, Argentina/Brazil merges, game clubs/swaps, coverage/pyramids/cups,
  Academy, OFC expansion, fit players, write recipe, plan, tiers/cups, write
  plan, visual map, `B.build`, post-build, modules/assets.
- After `B.build` the buffered `time:` line is printed, so the per-phase
  split survives even when the Build log is buffered.
- `--profile` runs the whole script under `cProfile` and writes
  `<OUT>/build-profile.out` plus the top 40 by cumulative time.
- `tools/install_world_combined.py` prints `[time]` marks for the copy,
  modules, GigaPack assets, GigaPack visuals, OFC visuals, Argentina assets,
  emblems and switch-on.

### How to use

```powershell
.venv\Scripts\python.exe -u tools\build_world_combined.py --plan-only
.venv\Scripts\python.exe -u tools\build_world_combined.py
.venv\Scripts\python.exe -u tools\build_world_combined.py --profile
.venv\Scripts\python.exe -u tools\install_world_combined.py --assets-only
```

## Optimization plan

### Phase 1: players (largest cost)

Suspects in `tools/lbplayers.py`:

- `fill_newlife` / `fill_tiers` deep-copy the 6,188-club players dict and walk
  every league x club.
- `apply` builds `first = {key: squad_of(tid) ...}` for every new club;
  `squad_of` sorts and rebuilds the club column index.
- `_keep_ids` builds `old_of/new_of/where`; `renumber` in `apply` still scans
  every assignment per changed id.
- `fit_places`, formations and lineups per club.

Actions:

1. Profile with `cProfile` and attack the five highest `cumtime` functions.
2. Replace `deepcopy` with a shallow dict copy and shared values (clubs are
   edited, not the original).
3. Cache `squad_of(tid)` per club; invalidate only the club that moved.
4. Turn `renumber` into one `old -> new` map and a single pass over
   `PlayerAssignment.bin`.
5. Precompute `place_before` and `first` once.
6. Evaluate `multiprocessing` over league partitions (CPU-bound) only if
   profiling confirms `apply` dominates.
7. Install `numpy` and vectorize the TID/PID/PACK columns.

### Phase 2: faces and portraits

- `lbfaces.install` reads and copies every face; parallelize with a thread pool
  (I/O) and only copy faces whose id changed.
- `player_portraits` converts with PIL per portrait; use a process pool and a
  cache keyed by `(source, size)`.
- Add `--no-faces` / `--no-portraits` for iteration builds.

### Phase 3: assets and install

- `copy_giga_assets` and `giga_visuals.carry` scan the same zip twice; merge
  into one pass and share the manifest.
- Parallelize GigaPack/OFC/Argentina copies (thread pool or `robocopy /MT`).
- Precompute `giga-visual-map.json` and an `ofc-visual-map.json`; do not
  reopen 280 MB plans on every build or install.
- Precompute the destination set instead of calling `os.path.exists` per file.

### Phase 4: plans and JSON

- `RE.inject` loads the OFC plan again, `giga_visuals.make_map` loads
  Giga+final, `author_assets` loads author+final. Pass the plans already
  loaded by `build_world_combined.main()`.
- Cache `recipe_from_plan(plan)` beside the plan, keyed by mtime+size.
- Install `orjson` or `msgspec` for the 220-280 MB dumps.
- Do not write `combined-recipe.json` (221 MB) unless `--dump-recipe` is given.

### Phase 5: incremental builds

- Asset-only changes: `install_world_combined.py --assets-only` copies pictures
  and kits into the installed world without rebuilding tables.
- Picture-only league changes: `leaguebuilder.pictures_only` (already used by
  `B.build` when the plan only changes pictures).
- Table changes: keep the previous world's `Player.bin` /
  `PlayerAssignment.bin` as the starting `db` and feed `lbplayers.apply` only
  the clubs whose recipe hash changed. This avoids rebuilding ~6,000 squads for
  one new league.
- Keep a per-club hash file (`players-hash.json`) after each Build; diff the
  new recipe against it.
- For a few added leagues, reuse the previous plan and pin the existing ids;
  only the new leagues need fresh ids.

### Phase 6: infrastructure

- Staging and `%TEMP%` on NVMe; a RAM disk for the two 500 MB JSON files.
- `PYTHONOPTIMIZE=1`, GC disabled in the hot loops (bigjson already does it).
- Measure Python 3.13 vs 3.11; consider PyPy only for the CPU phase.

## Acceptance targets

- `--plan-only` < 60 s (today 2 min 34 s).
- Full Build < 25 min (today > 1 h 40 min without finishing).
- Install < 10 min.
- Every run prints the phase split.
- Same plan -> same ids and assets.


## Measured phases and hotfixes (30.11.2026, run 3)

Phase 0 revealed the plan phase is not the problem:

| Mark | Time |
|---|---|
| coverage/pyramids/cups | 0.3 s |
| academy pack | 1.2 s |
| OFC expansion | 6.3 s |
| fit player changes | 0.1 s |
| write combined recipe | 33.6 s |
| plan | 14.3 s |
| tiers/cups | 3.0 s |
| write plan | 43.2 s |
| visual map + crests | 17.8 s |
| **plan phase total** | **151.1 s** |

Inside `B.build`: `clubs and tables` 85 s, `squads` 305 s. The
`players` phase then exposed two quadratic loops (py-spy stacks):

1. `lbplayers.name_fillers` walked the whole candidate list for every filler
   (hundreds of thousands). Fixed with the deterministic first candidate plus a
   per-region sequential cursor. Benchmark: 5,000 fillers in 1.4 s, 0 duplicates.
2. `lbplayers.squad_of` rebuilt and compared the whole club column
   (`PlayerAssignment.bin`, 160k records) on every call, once per new club.
   Fixed by keeping the column index built by `placed` and rebuilding only when
   the table length changes; the drop compaction invalidates it explicitly.

These two fixes are the first real answer to "do not rebuild the whole world":
without them a full Build never left `players`. The next step is the
per-club delta Build described in Phase 5.


## Regulations 4096 with the full calendar (30.11.2026)

The 115 home and continental cups needed more than the 2,176 regulations the old
caps set allowed. The cap was raised to **4,096** by regenerating the full patch
set with the 866 date keys and 867 offsets of the active set, so no cup was
removed:

- `patches/...regulations4096...json` and `sider/...regulations4096...lua`
- `Caps: teams=16000 coaches=18000 regulations=4096 players=3598865 pk32=1`
- `date_keys 866, date_offsets 867, cup_keys [186]`
- generated with `FL26_WIDE_BAND=1 FL26_CIDWIDE=1 FL26_TOPBAND=1 FL26_SLOTS=1898`
- `fl26world.BASE_ID_LIMIT = 4096` when WIDE; `datecave.WIDE_TABLE_SIZE` stays
  2176 because the extra regulations are stage ids and the date table maps base
  ids, so the calendar remains safe.
- The Build uses `FL26_CAPS_LUA=<set>.lua`; the installer copies it to
  `modules/fl26caps.lua`.


## Parallelism and realistic names (30.11.2026)

The build and install keep every phase; the slow ones now use more than one
thread/process:

- **Names**: `name_fillers` no longer forces global uniqueness. Football has
  homonyms and the game finds a player by **id**, not by name. The default gives
  each filler its deterministic regional name and allows duplicates; set
  `FL26_UNIQUE_FILLER_NAMES=1` to restore the old uniqueness pass. Benchmark:
  5,000 fillers in 1.2 s, 1,012 duplicate names (realistic).
- **Pictures**: `leaguebuilder.pictures` runs its independent draw jobs in a
  `ProcessPoolExecutor` (`FL26_JOBS`, default CPU count - 1) with a sequential
  fallback.
- **Install**: `copy_giga_assets` reads the zip under one lock and writes the
  41k files in a thread pool; `author_assets` copies the 3,066 Argentina
  kits/crests in a thread pool.
- **JSON**: `orjson` writes the 220-280 MB recipe/plan when available.
- **Squads**: `fill_tiers`/`fill_newlife` cache `(place, level)` ability
  dicts (314 s -> 62 s in the measured run).
- **`squad_of`** keeps the club-column index built by `placed` instead of
  rebuilding it on every call.

- **Slim rows**: `line_up`/`best_eleven` read only the abilities, the 13
  position ratings, the registered position and the weak foot; `Slims.slim_row`
  builds those 40 fields instead of the full 97, with identical results.

The name change removes **no** process: each filler still gets a regional,
deterministic name; only the artificial global-uniqueness check is gone, because
football has homonyms and the game finds a player by id. `FL26_UNIQUE_FILLER_NAMES=1`
restores the old check.
