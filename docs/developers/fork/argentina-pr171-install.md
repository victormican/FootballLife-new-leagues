# Argentina PR #171: author's ready-world installation

Source: <https://github.com/Matozanato/FootballLife-new-leagues/pull/171>
Reviewed commit: `e5d2bbaf4765b59334791b0887a38eba7c2dceb5`.

## Delivery

The user supplied `Argentina-FL27-world.zip` and `Argentina-FL27-modules.zip`
in Downloads. The world already contains its NewLife 1.6b4 squads. This is a
ready-world installation, not a reconstruction of its recipe or a source merge
into the South America branch.

Run `python tools/install_argentina_pr171.py` with FL27 and Sider closed.
The destination is fixed to `D:/SP Football Life 2027 - pruebas`.
The script uses Mod Studio's importer to install the world and merge kit and
scoreboard maps, activates `_FL26ArgentinaPack`, then copies the author's seven
runtime files. It checks the installed hashes and active world.

The previous modules and `sider.ini` are copied into
`SiderAddons/ModStudio/backups/before-argentina-pr171-<timestamp>/`.
Importer restore points preserve replaced files and map entries. The installation
report and archive SHA-256 hashes are under `out/argentina-pr171-<timestamp>/`.
The existing `_FL27ConmebolTest` directory is retained but is not the active world.
Restore its compatible modules before reactivating that world: the supplied
Argentina binaries are not the locally integrated Brazil/Colombia binaries.

Start a **new Master League**. The author's scenario starts in 2026 and introduces
the Torneo Argentino del Interior at the 2027 transition.

## Review of the implementation

The PR changes 36 files. Its documentation is `docs/developers/fork/argentina.md`;
`recipe-keys.md` and `world-file.md` document the integration keys.

- `tools/argentina/`: a Build hook selected by `country_rules: ["argentina"]`.
  It creates knockout regulations, phases, fixtures, cup entries, regional
  promotion rules and competition emblems.
- `leaguebuilder`, `lbpackage` and the editor: preserve/package `country_rules`,
  support regional zones of two clubs, and raise group-side capacity to 96.
- `fl26swiss`: LPF halves, knockout sources and results, interzonal fixtures,
  mid-season phases, triangular Recopa and Competition Info navigation.
- `fl26join`: promotion/relegation by results and affiliation, zone balancing,
  averages, delayed phases and the sleeping Interior.
- `fl26confgroups`: Select Team folders for divisions, regions and zones.
- Lua readers: `sline`, `jline`, `lphase`, `lpname`, `confsub`, `confsubnames`.

The exact structures replace the earlier simplified Argentine leagues only in
this standalone world. The South America source recipe remains a separate build.
A trial source merge was aborted cleanly after the supplied ready world was
located; there is no partial merge in this branch.

## Archive checks

- 89 leagues, including 70 Regional zones; all 89 use `mover: regional`.
- 438 league places; `settings.country_rules` is `["argentina"]`.
- 1,183 team records, no duplicate team IDs and no orphan CompetitionEntry team IDs.
- ZIP CRC validation passes.
- All three supplied Lua files match the PR source after newline normalization.
- The world includes 320 clubs' kits and two competitions' scoreboards.
- The module ZIP supplies four DLLs and three Lua files.

The author's two-season gameplay verification is reported in the PR, not a local
verification result. Local startup checks do not establish that matches,
championships, save/load or season rollover work.
