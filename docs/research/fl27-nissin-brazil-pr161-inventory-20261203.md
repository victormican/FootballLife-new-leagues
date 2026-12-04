# FL27 — fuente de verdad: PR de Brazil de Nissin (#161)

Recurso extraído. **No se modifica nada.**

## Origen (fuente de verdad)

- **PR:** [Matozanato/FootballLife-new-leagues #161](https://github.com/Matozanato/FootballLife-new-leagues/pull/161) — *"Brazil's Série C and Série D, FL27 (draft, on top of #156)"*.
- **Autor:** **Nissin (`nissindiaz`)**. Pedido explícito de crédito en PR #146 también. 
- **Rama:** `nissindiaz/FootballLife-new-leagues`, `fl27-brasil-cd`, sha **`11916e0ef854ffd544fcee482afd23cc51fd5337`**. 
- **Base:** Matozanato `main`. **Stacked on #156** (Carabao Cup, `kcup`); esta rama contiene ese commit; **solo el último commit `11916e0` es nuevo**. 
- **Estado:** *draft*, no mergeable (`mergeable=false`, `dirty`), sin revisión. **No incluye DLLs compiladas; source-only.** 
- **Doc principal (verdad):** `docs/developers/fork/brasil-serie-c-d.md`. 
- **Líneas:** `docs/developers/fork/world-file.md`. 
- **Código nuevo:** `tools/native/brasil_engine.h`. 

### Archivos del PR (10)
`docs/developers/fork/brasil-serie-c-d.md`, `docs/developers/fork/world-file.md`, `sider/experimental/fl26swiss.lua`, `sider/fl26joindll.lua`, `tools/lbplayers.py`, `tools/leaguebuilder.py`, `tools/native/brasil_engine.h`, + integración `fl26swiss.c` y Lua. 

### Cuarteto donde vive el código
`brasil_engine.h` (knockout maker), mover regional + `rlate` en `fl26join`, menús/pantallas `fl26swiss`, lectores `xline`/`jline`. 

## Formatos (lo que se garantiza)

### Série C, 2027 (transición)
- Una tabla de **24**, round-robin simple.
- Top 8 → **dos quadrangulares** `1-4-5-8` y `2-3-6-7`, ida y vuelta. 
- Primeros dos de cada grupo suben. 
- Final a **dos legs** entre ganadores. 
- **Dos clubes bajan**. 
- En 2027 el **Grupo B está vacío por diseño**; `zdiv_install` protege división por 0. 

### Série C, 2028+
- **Dos grupos regionales de 14**, ida y vuelta. 
- **Tres bajan** por grupo. 
- Mejores 4 por grupo → quadrangulares; **composición [a confirmar]**. 
- `rshape` cambia C a dos grupos de 14; `lphase`/`lpname`. 

### Série D
- **96 clubes**, **16 grupos de 6**. 
- Knockout todo a dos legs: **64, 32, 16, QF, SF, final**. 
- **Repescagem**: perdedores de QF, **1v4** y **2v3** por campaña; empate agregado → **campaña, sin penaltis**. 
- **Seis suben**: 4 semifinalistas + 2 ganadores repescagem (`fl26_swiss_promoted`). 
- Campaña: puntos, victorias, GD, goles; mejor campaña juega la vuelta en casa. 
- Sin campeonatos estatales por ahora. 

### Pirámide New Year (`fl26join`)
- **Série B**: cid **163**, tier **10**. 
- C tier **11**; D tier **12**. 
- `rgroup`/`rhome`/`rmap`; cada club va a su estado. 
- `fl26_join_rpool` rellena D; `up=255` → `fl26_swiss_promoted`; `fl26_join_rdown`; `rshape`. 

## Ligas / competiciones (fuente de verdad + mundo lab)

Ligas propias del recipe:
- **Brasileirao Serie B** nativa cid **163**. 
- **Série C** `Brasileirao Serie C`. 
- **Série C Grupo B**. 
- **Quadrangular A** / **Quadrangular B** (4 placeholders cada una; `CLUBS_MIN=4`; `rlate` hasta el fill day; `cqleague`). 
- **Série D 16 grupos** `Grupo A1`…`Grupo A16`. 

### Mundo lab exacto (cids del ejemplo; no son obligatorios en nuestro mundo)

| id | name | clubs | legs | nota |
|---|---|---:|---:|---|
| 163 | Série B (nativa) | 20 | 2 | `rgroup` tier=10 |
| **219** | Brasileirao Serie C | **24** | **1** | host; `lphase 219 220 3`; `219 221 4`; `219 222 4` |
| **220** | Brasileirao Serie C Grupo B | 7 | 2 | `lpname Grupo B`; vacío en 2027; 14 en 2028 |
| **221** | Brasileirao Serie C Quadrangular A | 4 | 2 | placeholder; `rlate`; `cqleague` |
| **222** | Brasileirao Serie C Quadrangular B | 4 | 2 | placeholder; `cqleague 221 222` |
| **223..238** | Brasileirao Serie D … D A16 | **6** | **2** | 16 grupos; `lphase 223 224 3`…; `lpname Grupo A1..A16`; `above=219` |
| **314** | Mata-mata | knockout | 2 | `xline fl26_swiss_sdko 314 16 223 … 238`; `lpname Mata-mata`; kinds `0x20..0x35` |
| **315** | Final (C) | final | 2 | `xline fl26_swiss_cquad 221 315 2 219 220 …`; `lpname Final` |

### `lphase` / `lpname`
`lphase 219 220 3`, `219 221 4`, `219 222 4`, `223 224 3`…, `lpname Grupo B`, `Grupo A1..A16`, `lpname 32987 Quadrangulares` (`0x8000+219`), `Final`, `Mata-mata`. 

### `xline` (fl26swiss)
- `fl26_swiss_sdko R ng groups… fill… days…` 
- `fl26_swiss_cquad R F ns src… fill days… final d1 d2` 
- `fl26_swiss_cqleague A B` 
- `fl26_swiss_rshape reg year clubs legs…` 

### `jline` (fl26join) + `rgroup`/`rhome`/`rmap`/`rtie`/`reserve`
`fl26_join_rflags`, `fl26_join_rdown`, `fl26_join_rshape`, `fl26_join_rpool`, `fl26_join_rlate`, `fl26_join_regional`. 

### Copas
- **No crea una copa independiente nueva para Série C/D.** 
- **Quadrangulares + Final** y **Mata-mata + Repescagem** son **fases/rondas dentro de la competición**. 
- **Knockout D** copia regulación **Copa Libertadores fase previa**; **final C** una regulación. 
- **Carabao Cup (`kcup`/`stcup`)** viene de **#156**, **no es Nissin #161**. 
- **No hay campeonatos estatales**. 
- `kcup` y `stcup` (#156/#138 incluido) existen en Lua, no son copas nuevas de Brasil #161. 

## Clubes
- **Lista de clubes NO incluida en el PR.** 
- **C 2027: 24 clubes. D: 96 clubes.** **8 placeholders** quadrangular (4+4). **Grupo B** vacío en 2027 / 14 en 2028. 
- Reserva no publicada: `fl26_join_rpool <team ids>`. 
- `rhome` club→estado, `rmap` no publicados. 
- **Fuentes declaradas** por Nissin: **CBF regulations, Wikipedia, NewLife 1.6, Transfermarkt**. 
- **Script que escribe líneas/clubes NO incluido**: *"lab-only and depends on the Carabao world's ids"*. 
- No reutilizar sin verificar ids contra nuestro `_FL26SouthAmerica`. 
- En nuestro mundo actual no se toma como fusión; PR draft no mergeable. 

## Probado / no probado (según PR)
**Probado FL27 lab:** 2027 D 7 rondas + 6 up; C tabla 24 + quadrangulares + final 4 up; 2028 B/C/D; C dos grupos 14; D completa + 4 reserva; quadrangulares como ligas reales (12+12, final day 291, 4 up); 96 participantes; menús; `Grupo B` vacío no crashea. 

**No probado:** 2027→2028 con quadrangulares como ligas; dates 2028 `[a confirmar]`; composición quadrangulares 2028 `[a confirmar]`; fusión/draft no mergeable. 

## Uso para nuestra fusión
- Reutilizar **núcleo reutilizable**: `brasil_engine`, `lphase`, `lpname`, `xline`, `jline`, `rgroup`, `rgroup`-pyramid, `CLUBS_MIN=4`, `group_of`, `sibling`, `level`, `cqleague`, `rshape`, `kcup` base #156. 
- **No copiar clubes sin lista/fuente.** 
- No mezclar con Classics ni con nuestra fusión A/B/C hasta garantizar integridad. 

Fuentes: PR #161 + `docs/developers/fork/brasil-serie-c-d.md` + `world-file.md` + `brasil_engine.h`.
