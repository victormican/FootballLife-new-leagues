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
