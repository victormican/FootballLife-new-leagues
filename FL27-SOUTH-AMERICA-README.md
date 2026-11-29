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
The same applies to Colombia's Liga BetPlay (shipped cid 122 / regulation 168) and to
Argentina's top three divisions (shipped cids 22, 218/219 and 220): they are referenced
as `above`, never duplicated. The exact Colombian promotion rule is kept (§4), the
Argentine clubs come from Ligas Argentinas' 2027 dataset for **both branches**
(Metropolitana and Federal), the Bolivian pyramid from the 2026 FBF/Wikipedia tables,
and the world is installed only in a throwaway FL27 copy.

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
| `30d44b4`…`dbba1ae` | Rebuilt pack, zip and documentation for the 109-league world |
| `4123524` | 2027 Argentina (both branches), researched Bolivia, Colombia chain without a duplicate Primera A |

Vault entries: 439–443 and the entries for these reconstructions.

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

Primera C Especial is regulation 121 in the current build, 30 clubs, one leg,
`exchange=15`; its `above` is Primera B (regulation 114), which in turn hangs off the
shipped Liga BetPlay I (regulation 168).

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

`_FL27ConmebolTest`, **114 leagues**, 461 world-file lines, 7 group sets, competition ids
up to 252 and regulation ids up to 342. Generated offline in
`out/world-conmebol-game/SiderAddons/livecpk/_FL27ConmebolTest`.

| Country | Leagues |
|---|---|
| Uruguay | Liga AUF Uruguaya (16, Apertura/Clausura + Intermedio), Segunda (14), Primera Divisional C (28), Divisional D (12), Copa AUF Uruguay |
| Bolivia | División Profesional (16 real names), Copa Simón Bolívar Nacional A–C (3×8: 4 real national qualifiers + 4 promoted departments each), 9 Copa Simón Bolívar departmental leagues (69 effective clubs, 7–8 each), Copa Bolivia |
| Colombia | **Liga BetPlay reused from GigaPack** (cid 122 / reg 168); Primera B (16), Primera C Especial (30), Primera C (27 groups, 221 clubs), Copa Colombia |
| Brazil | **Série A/B reused from GigaPack**; Série C (20, `above=163`), Série D (16 groups × 6 = 96 real 2026 clubs), **27 state top flights** (Acreano … Tocantinense, 8–16 clubs each from Wikipedia federation categories), Copa do Brasil |
| Argentina 2027 | GigaPack's top three divisions kept. **Metropolitana:** Primera C (29, one leg, below reg 335), Promocional Amateur (16). **Federal:** Torneo Federal A (17+16, below reg 333), new Torneo Argentino del Interior (4), Regional Federal Amateur (9 zones, 245 clubs). The 1,109 Ligas Regionales are a catalog only (§5.1) |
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
* Argentina 2027 — `tools/fetch_argentina_2027.py` → `tools/data/argentina_2027.json`,
  hydrated from the `YEARS`/`TEAMS`/`historia`/`afiliacion` arrays in the site's
  `9311.e408b4e1.chunk.js` bundle. Counts: Liga Profesional 29, Primera Nacional 35,
  Primera B 23 (Metropolitana), Federal A 33, Primera C 29 (Metropolitana),
  Torneo Argentino del Interior 4, Promocional Amateur 16 (Metropolitana),
  Regional Federal Amateur 245 and Ligas Regionales 1,109 (Federal). The season has not
  been played: the site repeats the 2026 roster until the AFA confirms it.
* Bolivia 2026 — `tools/fetch_bolivia_2026.py` → `tools/data/bolivia_2026.json`, from the
  FBF announcement `arranca-la-copa-simon-bolivar-2026` and Wikipedia: 16 Primera clubs,
  9 associations with 69 effective clubs (72 declared minus three withdrawals) and the
  24-club national phase in six groups of four. FBF circular 21/2026 sends the directly
  relegated Primera club into the first phase from 2027.

### 5.1 The Argentine sixth tier is a catalog, not a playable league

`Ligas Regionales` has 1,109 clubs in the source. The FL27 caps set allocates a minimum
of 22 player records per new club and the base already holds 135,094 players out of
180,017, leaving room for about 2,041 new clubs. Adding 1,109 squads would consume most
of that headroom and leave no margin for the other reconstructed leagues. The names are
kept in `tools/data/argentina_2027.json` for reference and are **not** presented as an
implemented pyramid. The same dataset is only a snapshot: the 2027 pyramid has nine
levels, with Torneo Argentino del Interior as the new fourth federal tier.

### Model limitations (documented, not hidden)

This is a **reconstruction**, not the Brazilian Expansion's own pack:

* **State championships** use real club names from each federation's Wikipedia category,
  not the #167 roster tables (which were never published). They are verifiable fields,
  not a claim of exact 2026 participants. Federation and opening sizes follow #167's
  catalog (8–16 clubs); a few small states (RR 2, RO 6, DF 9 in their category) were
  completed with published 2026 participants or a shorter field.
* **Série D** uses the real 96 2026 participants in 16 groups of six. The engine's
  promotion/assignment model is our own, not the expansion's `brseriedgroup` runtime.
* **Argentina** adds only the divisions GigaPack lacks, using the 2027 lists of both
  branches. Federal A is 17+16 clubs so it stays within the 32-club builder limit; the
  Regional Federal Amateur is split into nine zones. Exact AFA formats (zones,
  play-offs, promotion counts) are not reproduced. The 1,109-club sixth tier is a
  catalog only (§5.1).
* Bolivia now uses the real 16 Primera names and all 69 effective departmental clubs.
  Uruguay and Ecuador still keep the generic club names of the earlier five-country
  world; they are inherited, not presented as faithful 2026 rosters.
* The builder only expresses a **two-way exchange** between adjacent divisions:
  * Uruguay C sends two clubs down to D, although Wikipedia says there are no descents
    from C to D (D only promotes two).
  * Bolivia's 69 clubs feeding a 24-club national phase cannot be expressed as a funnel.
    The nine departmental leagues promote two each (18) into three 8-club national
    leagues, which send two each to Primera. The three national leagues stand in for the
    six real groups of four plus the octavos; six promotions a year is higher than the
    real one.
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
python tools/check_world_conmebol.py            # OK 114 leagues 7 gsets
python tools/build_world_conmebol.py            # rebuild + wire, 461 lines
python tools/install_conmebol_test.py           # - pruebas ONLY
```

`prepare_conmebol_base.py` copies GigaPack's player and team tables but keeps the shipped
competition tables and inserts Argentina's cids 218/219/220 as regulations 333/334/335.
This leaves room for 114 new leagues while the built world still rides on GigaPack's
roster. `install_conmebol_test.py` uses the builder's own `install_modules` and
`switch_on`, so every replaced file gets a restore point, and it refuses to write to the
original `D:\SP Football Life 2027`. Destination used: `D:\SP Football Life 2027 - pruebas`.
`- copia` is reserved for a clean Mod Studio install.

After installation, `fl26world.txt` must contain:

```
xline fl26_col_pcko 314 27 <27 group regs> 210 230 250 270 290 310 330 <14 days>
gset ... up=121:15 ... low=<first reg>:255,<other 26>:0,...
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

**Runtime smoke test**: the rebuilt 114-league world was installed in `- pruebas` and
FL27 was launched through `FL 2027 start.exe`. Sider produced 1,552,076 bytes of log with
**zero error/failed/exception/traceback lines**, including
`fl26catlist: world file -- 114 leagues, 4 countries of their own`,
`fl26swiss: league calendars for 114 leagues of the world file`,
`league-phase draw -- countries of 114 league slot(s)` and
`111 league(s) on a real calendar`. The game was then closed.

**Verification boundary**: there is no desktop-UI automation in this environment, so a
full match, season rollover, save/load or championship cycle was not played through.
Startup is clean for the 114-league build; that is as far as automated verification goes.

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
`tools/fetch_argentina_2026.py`, `tools/fetch_argentina_2027.py`,
`tools/fetch_bolivia_2026.py`, `tools/data/brazil_state_clubs.json`,
`tools/data/serie_d_2026.json`, `tools/data/serie_d_raw.json`,
`tools/data/argentina_2026.json`, `tools/data/argentina_2027.json`,
`tools/data/bolivia_2026.json`,
`docs/developers/fork/brasil-serie-c-d.md`,
`docs/developers/fork/fl27-baseline-2026-11-20.md`.

Modified: `tools/native/fl26swiss.c`, `fl26chain.c`, `fl26join.c`,
`tools/lbplayers.py`, `tools/leaguebuilder.py`, `tools/test_kickoff_wide.py`,
`sider/experimental/fl26swiss.lua`, `sider/experimental/fl26catlist.lua`,
`sider/fl26joindll.lua`, `docs/developers/fork/world-file.md`.

Generated (not committed): `out/world-conmebol-game/.../fl26world.txt`,
`out/conmebol-base/`, `out/lbpack-south-america/`, `out/primera_c_2026.wiki`,
`out/fl27-south-america.zip` (shareable bundle with this README).
