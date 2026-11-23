# FL27 South America test world — integration notes

Status: local branch `fl27/south-america-draft`. Nothing was pushed. PR #161 is still a
draft upstream and issue #167's Brazilian Expansion is **not** integrated as shipped code:
its single attachment contains source and a recipe delta but not the nine BIN tables it
needs. This pack is an offline reconstruction with verifiable club names, documented
below as a reconstruction rather than a faithful copy.

## 1. Goal

Bring Nissin's draft PR #161 into FL Mod Studio 0.4.0 / FL27 without losing any 0.4.0
feature, then build a test world with Uruguay, Bolivia, Colombia, Brazil, Ecuador **and
the missing Argentine divisions**. Brazil Série A and Série B are deliberately **not**
created again — GigaPack already ships them (cid 21 and the B partner, regulation 163).
The exact Colombian promotion rule is kept (§4), all club names for the new Brazilian and
Argentine leagues come from published 2026 Wikipedia lists, and the world is installed
only in a throwaway FL27 copy.

## 2. Commits, in order

| Commit | What |
|---|---|
| `51af616` | Merge of `upstream/pr-161` (Brazil Serie C/D, Carabao `kcup`) into 0.4.0; all conflicts resolved by hand |
| `a9e3dcd` | `fl26catlist.lua`: replace `next(down)` with a `pairs()` count — `next` is not in Sider's sandbox |
| `cd02630` | Colombia Primera C / B engines, with promotion for every octavista but the worst loser |
| `bd5eb7b` | Offline recipe and world builder for the five countries |
| `16c12cc` | Wire promotions, the `xline` knockout and the real group sizes |
| `662bb96` | Extract Wikipedia's 27 Primera C groups; installer restricted to the `- pruebas` copy |
| `ec10d0b` | Complete bracket through the champion; align 2026 club counts with Wikipedia |
| `51af616`…`7c0714a` | Further local integration, removed A/B duplication, audit of issue #167 (see below) |
| `7d2db1f` | Collect verifiable Brazilian state, Série D and Argentine club names |
| `3db2379` | Audit issue #167 expansion BIN dependencies |
| `b78ef09` | Rebuild CONMEBOL world with real clubs and full Brazilian and Argentine pyramids |

Vault entries: 439–443 and the entry for this reconstruction.

## 3. What was integrated from PR #161

The merge is an **open merge**, not a cherry-pick. 0.4.0 features were kept:
`CLUBS_MAX=32`, `ROUNDS_MAX=54`, `CUPWIN_N=512`, configurable Apertura, `group_sets`,
`below_of`, `seasonsum_lines`, `confgroups_lines`, `cal_left`, `join_why`, `rg_reapply`
and `rlate_door`. On top of that we added `group_of`, `group_label`, `sibling`,
`lphase`, `kcup` and Brazil's Série C/D engines.

Collisions resolved:

* `QR1_TEXT = 0x3a2fff6`
* `KCI_TEXT = 0x3a2ffe0`, `KCE_TEXT = 0x3a2ffe1`, `KCT_TEXT = 0x3a2ffe2`
* our own export `fl26_swiss_promoted_all` instead of relying on
  `south_america_integration.h`, which references symbols that do not exist and is
  therefore **not wired in** (it is kept as an `xline` contract only)
* `fl26_col_b_sem` is not wired in either

### Why issue #167 is not integrated as shipped

`out/fl27-brazil-source-issue-167.patch` (25 files, 9,565 insertions) applies cleanly only
on the exact base `11916e0`, in an isolated worktree. Its Lua only activates for a world
called `_FL26Brasil...`, and its runtime expects `Team.bin`, `Player.bin`,
`PlayerAssignment.bin`, `Coach.bin`, `Tactics.bin`, `TacticsFormation.bin`,
`Competition.bin`, `CompetitionEntry.bin` and `CompetitionRegulation.bin` from the
author's 5,802-team / 149,525-player expansion. None of those nine tables is attached to
the issue or its only comment (`7075523250`). The audit in
`out/brazil-reconstruction-167/dependency-audit.json` found 478 missing club identities in
the state picker and 82 in Série D against GigaPack's 5,239-team `Team.bin`. Applying the
source alone would therefore produce a broken or generic pack. We kept the *catalog* of
formats and federation sizes from the issue and rebuilt the leagues with real names
instead.

## 4. The Colombian promotion rule

> All clubs that reach the round of 16 (octavos) except the worst of that round go up
> from Primera C to Primera C Especial; Primera C Especial then selects the 15 worst
> clubs of its all-play-all system to go back down.

Implementation:

* `tools/native/col_octavos_rule.h` — pure comparison of the eight losers of octavos:
  tie points, tie goal difference, tie goals scored, campaign points per match
  (cross-multiplied, no division), then tie number for a stable result.
  `pc_pick_octavos(winners, losers, out, 15)` returns the 8 winners + the 7 best losers.
* `tools/native/colombia_primera_c_engine.h` — seven two-legged rounds on regulation
  314: Segunda, Tercera, Cuarta (octavos), Quinta, Sexta, Semifinales, Final.
  `xline fl26_col_pcko <R> <ng> <group regs> <fill x7> <days x14>` configures it.
* `tools/native/fl26chain.c` — a `gset` `low` value of `255` delegates the promoted
  clubs to `fl26_swiss_promoted_all` instead of taking each group's top club.
* `tools/native/fl26join.c` — `uint32_t up[16]`, `prom(..., 16)`.
* `tools/conmebol_world_lines.py` — writes the `xline` and marks the first group of the
  Primera C `gset` with `255`, the other 26 with `0`. Idempotent.
* `tools/native/test_col_octavos.c` — 10 assertions on the rule itself.
* `tools/test_col_bracket_model.py` — regression test for the 64-qualifier model and
  the complete bracket.

Primera C Especial is regulation 113, 30 clubs, one leg, `exchange=15`.

### Why 64 qualifiers and not the real 88

Wikipedia's 2026 tournament sends 88 clubs into the knockout (2–5 per group). The game
bracket is 64 clubs, and — more importantly — only a 64-club bracket has an eight-tie
Cuarta Fase, i.e. the octavos on which the requested rule is defined. We therefore send
**the top two of each of the 27 groups (54) plus the 10 best third-placed clubs by
reclasificación = 64**. All 27 real groups and all 221 published club names still take
part. This is a deliberate model choice, not a truncated bracket.

Two engine bugs were found and fixed in `ec10d0b`:

1. Qualification used size-based quotas (2–5) and then cut the list at 64, silently
   dropping the last 24 clubs.
2. Semifinales made only one tie, so `n != 2 * pc_need(5)` always failed and no
   champion was ever declared. It now uses the two Sexta Fase winners plus its two
   losers (the "mejor perdedor" idea from the real format), giving two ties and a final.

## 5. The world

`_FL27ConmebolTest`, **109 leagues**, 417 world-file lines, competition ids up to 247 and
regulation ids up to 337. Generated offline in
`out/world-conmebol-game/SiderAddons/livecpk/_FL27ConmebolTest`.

| Country | Leagues |
|---|---|
| Uruguay | Liga AUF Uruguaya (16, Apertura/Clausura + Intermedio), Segunda (14), Primera Divisional C (28), Divisional D (12), Copa AUF Uruguay |
| Bolivia | División Profesional (16), Copa Simón Bolívar (8×8 lower set), Copa Bolivia, Asociaciones Departamentales |
| Colombia | Liga BetPlay (20), Primera B (16), Primera C Especial (30), Primera C (27 groups, 221 clubs), Copa Colombia |
| Brazil | **Série A/B reused from GigaPack**; Série C (20, `above=163`), Série D (16 groups × 6 = 96 real 2026 clubs), **27 state top flights** (Acreano … Tocantinense, 8–16 clubs each from Wikipedia federation categories), Copa do Brasil |
| Argentina | GigaPack's Primera División and both Primera Nacional zones kept; Torneo Federal A (2 zones of 17, below regulation 333), Primera C (28 clubs, below 335), Regional Federal Amateur (8 zones, 230 clubs) |
| Ecuador | LigaPro Serie A (16 with 6/4/6 split), Serie B (12), Segunda Categoría (8×6 = 48), Copa Ecuador |

### Wikipedia sources (oldids and data files)

* Colombia Primera C 2026 — `Q137381631`; 221 club names in `tools/data/primera_c_2026.json`.
* Uruguay — AUF `176391039`, Segunda `176389209`, Primera C `176388219`,
  Divisional D `176346835`, Copa AUF `176386612`.
* Bolivia — Profesional `176243386`, Copa Bolivia `176363714`, Simón Bolívar
  `176320662`, associations `174287014`.
* Ecuador — Serie A `176401101`, Serie B `176365550`, Segunda Categoría `176363762`,
  Copa Ecuador `176376848`.
* Brazil — Série A `176387063`, Série B `176359961`, Série C 2026 `176349530`,
  Série C 2027 `176303034`, Série D 2026 `176142654`, Copa do Brasil `176221431`.
* Brazil state clubs — `tools/fetch_state_clubs.py` → `tools/data/brazil_state_clubs.json`,
  one category per federation (`Clubes de futebol do estado de São Paulo`, etc.). 481
  distinct names across 27 UFs; RR was completed from the 2026 Roraimense participant list.
* Brazil Série D 2026 — `tools/fetch_serie_d_2026.py` → `tools/data/serie_d_2026.json`,
  96 clubs in the 16 published group templates, names expanded from `{{Futebol ...}}`.
* Argentina 2026 — `tools/fetch_argentina_2026.py` → `tools/data/argentina_2026.json`,
  participant tables from Spanish Wikipedia for Federal A, Primera C and the 230-team
  Regional Federal Amateur (28 first-division / 35 Nacional / 43 Primera B names are
  also collected for reference but those leagues stay as GigaPack ships them).

### Model limitations (documented, not hidden)

This is a **reconstruction**, not the Brazilian Expansion's own pack:

* **State championships** use real club names from each federation's Wikipedia category,
  not the #167 roster tables (which were never published). They are verifiable fields,
  not a claim of exact 2026 participants. Federation and opening sizes follow #167's
  catalog (8–16 clubs); a few small states (RR 2, RO 6, DF 9 in their category) were
  completed with published 2026 participants or a shorter field.
* **Série D** uses the real 96 2026 participants in 16 groups of six. The engine's
  promotion/assignment model is our own, not the expansion's `brseriedgroup` runtime.
* **Argentina** adds only the divisions GigaPack lacks; Federal A, Primera C and the
  Regional Federal Amateur use real names but not the exact AFA competition format.
  Federal A is two 17-club zones so it stays within the 32-club builder limit.
* Uruguay, Bolivia and Ecuador keep the generic club names of the earlier five-country
  world. They are inherited, not presented as faithful 2026 rosters.
* The builder only expresses a **two-way exchange** between adjacent divisions:
  * Uruguay C sends two clubs down to D, although Wikipedia says there are no descents
    from C to D (D only promotes two).
  * Bolivia's 9 associations × 8 clubs = 72 (69 effective) feeding a 24-club national
    phase cannot be expressed as a funnel; the 8×8 set stands in for it.
  * Brazil Série C has 20 clubs and `above=163`; the six promotions are balanced by six
    descents in this builder, unlike the real 24→28 transition of the #167 patch.
  * Colombia remains a 64-club model (§4), not the real 88-club knockout.
* Nothing is published for Brazil 2028 — no claim is made about it.
* Full gameplay (matches, champions, rollover, save/load) is **not** verified (§7).

## 6. Build, verify and install

Python virtualenv: `.venv` in the repo. Native tests need
`ZIG=C:\Users\viarm\test-carpeta\tools\zig-x86_64-windows-0.16.0\zig.exe`.

```
python tools/prepare_conmebol_base.py           # GigaPack teams + shipped comps + ARG cids 218-220
python tools/check_world_conmebol.py            # OK 109 leagues 6 gsets
python tools/build_world_conmebol.py            # rebuild + wire, 417 lines
python tools/install_conmebol_test.py           # - pruebas ONLY
```

`prepare_conmebol_base.py` copies GigaPack's player and team tables but keeps the shipped
competition tables and inserts Argentina's cids 218/219/220 as regulations 333/334/335.
This leaves room for 109 new leagues while the built world still rides on GigaPack's
roster. `install_conmebol_test.py` uses the builder's own `install_modules` and
`switch_on`, so every replaced file gets a restore point, and it refuses to write to the
original `D:\SP Football Life 2027`. Destination used: `D:\SP Football Life 2027 - pruebas`.
`- copia` is reserved for a clean Mod Studio install.

After installation, `fl26world.txt` must contain:

```
xline fl26_col_pcko 314 27 <27 group regs> 210 230 250 270 290 310 330 <14 days>
gset ... up=113:15 ... low=<first reg>:255,<other 26>:0,...
```

## 7. Verification

Sixteen relevant suites were run; the fifteen that need no extra game-folder argument
exit 0 (`FAILED=0`). `test_conmebol_modern.py` needs a FL27 game folder argument and is
excluded from this pack's smoke check.

`test_lbpack` (9), `test_dll_check` (28), `test_pack_guard` (8),
`test_b494_colombia_chain` (13), `test_col_octavos` (10),
`test_col_bracket_model` (13), `test_chain_groups`, `test_group_assign`,
`test_group_zones` (8), `test_cal_exchange`, `test_group_ours`,
`test_kickoff_wide` (18), `test_b470_ci_helpers`, `test_conmebol_auto_allocation`,
`test_b335_argentina_calendar`.

Pack: 47 modules, 11 DLLs, face-pool md5 `251cb278935327164e4b6ec86e98b0b6`.
Installed `fl26swiss.dll` md5 `E52D45DC0307ED4EDB311048CD3CAD7F` matches the freshly
compiled one.

**Runtime smoke test**: the rebuilt 109-league world was installed in `- pruebas` and
FL27 was launched through `FL 2027 start.exe`. Sider produced 1,564,109 bytes of log with
**zero error/failed/exception/traceback lines**, including
`fl26swiss: league calendars for 109 leagues of the world file`,
`league-phase draw -- countries of 109 league slot(s)` and
`104 league(s) on a real calendar`. The game was then closed.

**Verification boundary**: there is no desktop-UI automation in this environment, so a
full match, season rollover, save/load or championship cycle was not played through.
Startup is clean for the 109-league build; that is as far as automated verification goes.

`test_b494_colombia_chain.py` skips the GigaPack beta 3 world because
`E:/FL/objava_b4/_FL26Megapack-beta3.zip` is not present.

## 8. File inventory

New: `tools/mkworld_conmebol.py`, `tools/build_world_conmebol.py`,
`tools/check_world_conmebol.py`, `tools/conmebol_world_lines.py`,
`tools/extract_primera_c.py`, `tools/data/primera_c_2026.json`,
`tools/install_conmebol_test.py`, `tools/test_col_octavos.py`,
`tools/test_col_bracket_model.py`, `tools/native/colombia_primera_c_engine.h`,
`tools/native/col_b_engine.h`, `tools/native/col_octavos_rule.h`,
`tools/native/brasil_engine.h`, `tools/native/conmebol_ecu_bol_uru.h`,
`tools/native/south_america_integration.h` (contract only, not wired),
`tools/prepare_brazil_expansion.py`, `tools/prepare_conmebol_base.py`,
`tools/make_south_america_zip.py`,
`tools/fetch_state_clubs.py`, `tools/fetch_serie_d_2026.py`,
`tools/fetch_argentina_2026.py`, `tools/data/brazil_state_clubs.json`,
`tools/data/serie_d_2026.json`, `tools/data/serie_d_raw.json`,
`tools/data/argentina_2026.json`,
`docs/developers/fork/brasil-serie-c-d.md`,
`docs/developers/fork/fl27-baseline-2026-11-20.md`.

Modified: `tools/native/fl26swiss.c`, `fl26chain.c`, `fl26join.c`,
`tools/lbplayers.py`, `tools/leaguebuilder.py`, `tools/test_kickoff_wide.py`,
`sider/experimental/fl26swiss.lua`, `sider/experimental/fl26catlist.lua`,
`sider/fl26joindll.lua`, `docs/developers/fork/world-file.md`.

Generated (not committed): `out/world-conmebol-game/.../fl26world.txt`,
`out/conmebol-base/`, `out/lbpack-south-america/`, `out/primera_c_2026.wiki`,
`out/fl27-south-america.zip` (shareable bundle with this README).
