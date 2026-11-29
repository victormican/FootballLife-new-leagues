# FL27 South America test world — integration notes

Status: local branch `fl27/south-america-draft`, based on upstream `main` `1fab2da`
(FL Mod Studio 0.4.0). Nothing was pushed. PR #161 by Nissin is still a draft upstream;
this is a local integration, not a claim that it is playable upstream.

## 1. Goal

Bring Nissin's draft PR #161 into FL Mod Studio 0.4.0 / FL27 without losing any 0.4.0
feature, then build a test world with Uruguay, Bolivia, Colombia, Brazil and Ecuador,
each with its full pyramid and cup. Add the exact Colombian promotion rule (see §4),
use the engines shipped in `Descargas` where they apply, check the real 2026 Primera C
composition against Wikipedia, and install the world in a throwaway FL27 copy.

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

Vault entries: 439–443 in `C:\Users\viarm\Documents\Obsidian Vault\SpotiFLAC\`.

## 3. What was integrated from PR #161

The merge is an **open merge**, not a cherry-pick. 0.4.0 features were kept:
`CLUBS_MAX=32`, `ROUNDS_MAX=54`, `CUPWIN_N=512`, configurable Apertura, `group_sets`,
`below_of`, `seasonsum_lines`, `confgroups_lines`, `cal_left`, `join_why`, `rg_reapply`
and `rlate_door`. On top of that we added `group_of`, `group_label`, `sibling`,
`lphase`, `kcup` and Brazil's Serie C/D engines.

Collisions resolved:

* `QR1_TEXT = 0x3a2fff6`
* `KCI_TEXT = 0x3a2ffe0`, `KCE_TEXT = 0x3a2ffe1`, `KCT_TEXT = 0x3a2ffe2`
* our own export `fl26_swiss_promoted_all` instead of relying on
  `south_america_integration.h`, which references symbols that do not exist and is
  therefore **not wired in** (it is kept as an `xline` contract only)
* `fl26_col_b_sem` is not wired in either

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

`_FL27ConmebolTest`, 73 leagues, 113 world-file lines, competition ids up to 314.
Generated offline in `out/world-conmebol-game/SiderAddons/livecpk/_FL27ConmebolTest`.

| Country | Leagues |
|---|---|
| Uruguay | Liga AUF Uruguaya (16, Apertura/Clausura + Intermedio), Segunda (14), Primera Divisional C (28), Divisional D (12), Copa AUF Uruguay |
| Bolivia | División Profesional (16), Copa Simón Bolívar (8×8 lower set), Copa Bolivia, Asociaciones Departamentales |
| Colombia | Liga BetPlay (20), Primera B (16), Primera C Especial (30), Primera C (27 groups, 221 clubs), Copa Colombia |
| Brazil | Série A (20), Série B (20), Série C (20), Série D (16×6 = 96), Copa do Brasil |
| Ecuador | LigaPro Serie A (16 with 6/4/6 split), Serie B (12), Segunda Categoría (8×6 = 48), Copa Ecuador |

### Wikipedia sources (oldids)

* Colombia Primera C 2026 — `Q137381631`; wikitext via MediaWiki API. The infobox says
  219 participants after 15 withdrawals and 7 expulsions at the 4 September cut-off,
  but the 27 group tables list **221** clubs. We use the 221 published names. Groups:
  Centro 1–16, Caribe 17–24, Santanderes 25–27; 5 to 11 clubs each. Repeated names are
  disambiguated by city (`Academia F. C. (Pasto)`, `Flamengo (Cúcuta)`, …).
* Uruguay — AUF 2026 `176391039`, Segunda `176389209`, Primera C `176388219`,
  Divisional D `176346835`, Copa AUF `176386612`.
* Bolivia — Profesional `176243386`, Copa Bolivia `176363714`, Simón Bolívar
  `176320662`, associations `174287014`.
* Ecuador — Serie A `176401101`, Serie B `176365550`, Segunda Categoría `176363762`,
  Copa Ecuador `176376848`.
* Brazil — Série A `176387063`, Série B `176359961`, Série C 2026 `176349530`,
  Série C 2027 `176303034`, Série D 2026 `176142654`, Copa do Brasil `176221431`.

### Model limitations (documented, not hidden)

The builder only expresses a **two-way exchange** between adjacent divisions. As a
result:

* Uruguay C sends two clubs down to D, although Wikipedia explicitly says there are
  no descents from C to D (D only promotes two).
* Bolivia's 9 associations × 8 clubs = 72 (69 effective) feeding a 24-club national
  phase in 6 groups of 4 cannot be expressed as a 72 → 24 funnel. The 8×8 lower set
  stands in for the departmental phase, with one promotion to Profesional.
* Brazil Série C sends six clubs down to Série D instead of the real two, because Série
  D's six promotions must be balanced. Série C is 20 clubs in 2026; the 24-club single
  round robin is the 2027 format.
* Nothing is published for Brazil 2028 — no claim is made about it.

## 6. Build, verify and install

Python virtualenv: `.venv` in the repo. Native tests need
`ZIG=C:\Users\viarm\test-carpeta\tools\zig-x86_64-windows-0.16.0\zig.exe`.

```
python tools/lbpack.py out/lbpack-south-america   # 47 modules, 11 DLLs
python tools/check_world_conmebol.py              # OK 73 leagues 4 gsets
python tools/build_world_conmebol.py              # rebuild + wire, ~113 lines
python tools/install_conmebol_test.py             # - pruebas ONLY
```

`install_conmebol_test.py` uses the builder's own `install_modules` and `switch_on`,
so every replaced file gets a restore point, and it refuses to write to the original
`D:\SP Football Life 2027`. Destination used: `D:\SP Football Life 2027 - pruebas`.
`- copia` is reserved for a clean Mod Studio install.

After installation, `fl26world.txt` must contain:

```
xline fl26_col_pcko 314 27 <27 group regs> 210 230 250 270 290 310 330 <14 days>
gset ... up=113:15 ... low=<first reg>:255,<other 26>:0,...
```

## 7. Verification

Fourteen relevant suites, `FAILED=0`:

`test_lbpack` (9), `test_dll_check` (28), `test_pack_guard` (8),
`test_b494_colombia_chain` (13), `test_col_octavos` (10),
`test_col_bracket_model` (13), `test_chain_groups`, `test_group_assign`,
`test_group_zones` (8), `test_cal_exchange`, `test_group_ours`,
`test_kickoff_wide` (18), `test_b470_ci_helpers`, `test_conmebol_auto_allocation`.

Pack: 47 modules, 11 DLLs, face-pool md5 `251cb278935327164e4b6ec86e98b0b6`.
Installed `fl26swiss.dll` md5 `E52D45DC0307ED4EDB311048CD3CAD7F` matches the freshly
compiled one.

**Runtime smoke test**: FL27 was started in `- pruebas`, Sider loaded every module
without a single error in `sider.log`, and the builder registered 73 leagues of
`_FL27ConmebolTest` in the Kick Off list. The game was then closed.

**Verification boundary**: there is no desktop-UI automation in this environment, so
a full match, season rollover, save/load or championship cycle was not played through.
Startup is clean; that is as far as automated verification goes.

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
`docs/developers/fork/brasil-serie-c-d.md`, `docs/developers/fork/fl27-baseline-2026-11-20.md`.

Modified: `tools/native/fl26swiss.c`, `fl26chain.c`, `fl26join.c`,
`tools/lbplayers.py`, `tools/leaguebuilder.py`, `tools/test_kickoff_wide.py`,
`sider/experimental/fl26swiss.lua`, `sider/experimental/fl26catlist.lua`,
`sider/fl26joindll.lua`, `docs/developers/fork/world-file.md`.

Generated (not committed): `out/world-conmebol-game/.../fl26world.txt`,
`out/lbpack-south-america/`, `out/primera_c_2026.wiki`,
`out/fl27-south-america.zip` (shareable bundle with this README).
