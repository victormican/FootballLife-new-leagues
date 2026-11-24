# Pirámides de Bolivia, Chile, Paraguay y Venezuela

Fuentes: páginas de *league system* de Wikipedia (23/11/2026) y las temporadas 2026
cuando se publican participantes. Este documento separa **sistema** de
**implementación**: el builder admite 4..32 clubes por liga y un máximo de
cuatro niveles de pyramid sin `fl26rank.lua`.

## Bolivia — corregida

| Nivel | Sistema | Implementación |
| --- | --- | --- |
| 1 | División Profesional, 16 clubes | `Division Profesional`, 16 clubes reales |
| 2 | Copa Simón Bolívar, 37-38 clubes (3 mejores de cada Primera A + 9 ganadores del Interprovincial + 1-2 descendidos). En 2026: fase nacional de 24 en 6 grupos de 4 | `Copa Simon Bolivar A/B`, 19 clubs cada una; `group_of` sobre A |
| 3 | 9 Primera A departamentales (Beni 16, Chuquisaca 15, Cochabamba 9, La Paz 10, Oruro 12, Santa Cruz 13, Potosí 12, Tarija 15, Pando 10) + Torneo Nacional Interprovincial, 9 | 9 `Primera A <depto>` con esos tamaños y `Torneo Nacional Interprovincial` |
| 4 | Primera B de cada asociación | 9 `Primera B <depto>`, 8 clubes |

Antes había tres grupos nacionales de 8 y nueve «Copa Simón Bolívar
<departamento>» de 7-8 clubes, sin nivel 3 ni 4. Los nombres verificados de la
lista de participantes 2026 se conservan (51 de Primera A y 18 provinciales);
el relleno hasta los tamaños publicados usa marcadores numerados. Los 69
participantes efectivos y la fase nacional de 24 en 6x4 quedan documentados en
`tools/data/bolivia_2026.json`.

## Chile — investigada, no instalada

| Nivel | Sistema (2024) |
| --- | --- |
| 1 | Primera División, 16 — **ya existe** (`CHILE_D1_LEAGUE`, cid 23 / rid 67 / region 18) |
| 2 | Primera B, 16 |
| 3 | Segunda División, 14 |
| 4 | Tercera A, 14 |
| 5 | Tercera B, 28 clubes en dos zonas (14 y 14 en el borrador) |
| 6 | Asociaciones locales |

Datos preparados en `tools/data/chile_2026.json` (NewLife 1.6b4). La Wikipedia
en español (16/11/2026) confirma 28 participantes en 2026 y el sistema de dos
zonas geográficas de 2025 (14 y 13). El quinto nivel necesita
`sider/experimental/fl26rank.lua`; sin él el juego lee el nivel como 1.

## Paraguay — investigada, no instalada

| Nivel | Sistema (2024) |
| --- | --- |
| 1 | Primera División, 12 |
| 2 | División Intermedia, 16 |
| 3 | Primera B Metropolitana, 17 · Primera B Nacional, 14 · Campeonato Nacional de Interligas, 31 |
| 4 | Primera C, 12 · ligas regionales UFI (17 federaciones, 163 ligas) |
| Copa | Copa Paraguay |

Datos en `tools/data/paraguay_2026.json`. La Wikipedia en español confirma 14
clubes en la B Nacional 2026 y 12 en la Primera C (ya corregida con Valois
Rivarola). Quedan por modelar el Campeonato Nacional de Interligas y el reparto
real de las regionales UFI (el borrador agrupa cinco clubes en `Interior UFI`).

## Venezuela — investigada, no instalada

| Nivel | Sistema (2026) |
| --- | --- |
| 1 | Liga FUTVE, 14 |
| 2 | Liga FUTVE 2, 17 |
| 3 | Liga FUTVE 3, 39 clubes + 9 equipos reserva |
| Copa | Copa Venezuela (participan 1ª, 2ª y 3ª) |

Datos en `tools/data/venezuela_2026.json`. FUTVE 2 ya tiene los 17 equipos de
2026 (añadido `Zamora B`). FUTVE 3 queda con los 19 clubes verificados de
NewLife: la temporada 2026 declara 39 clubes más 9 reservas, pero no hay una
lista fiable de los 48 participantes y el motor admite 32 clubes por liga, así
que no se rellena con marcadores.

## Perú — implementada

| Nivel | Sistema 2026 | Implementación |
| --- | --- | --- |
| 1 | Liga 1, 18 clubes | `Liga 1 Peru`, 18 clubes reales NewLife + Copa Perú |
| 2 | Liga 2, 18 clubes | `Liga 2 Peru`, 18 |
| 3 | Liga 3, 36 clubes | `Liga 3 Peru A/B`, 18 cada una (sibling groups) |
| 4 | Copa Perú, fase nacional 64 clubes | `Copa Peru A/B`, 32 cada una (sibling groups) |
| 5-8 | Ligas Departamentales, Provinciales y Distritales | No implementadas: 25 ligas x varias divisiones exceden el límite de 4 niveles sin `fl26rank.lua` |

Los nombres reales de NewLife 1.6b4 (18/15/25/38) se completan con marcadores
numerados hasta los tamaños publicados. En Select Team: carpeta `Peru` con
`Liga 1`, `Liga 2`, `Liga 3` (Grupos A/B) y `Copa Perú` (Grupos A/B).

## Brazil — corregida

Série A y B siguen siendo las del GigaPack (cid 21 y su par), sin duplicar.
Série C usa desde ahora los **20 clubes reales de 2026** (`tools/data/serie_c_2026.json`)
en lugar de `Serie C 01`…`Serie C 20`. Série D mantiene sus 16 grupos de la
temporada 2026 y las 27 ligas estatales siguen agrupadas en `Campeonatos
Estaduais` dentro de Select Team.

## México — implementada

| Nivel | Sistema 2026 | Implementación |
| --- | --- | --- |
| 1 | Liga MX, 18 clubes, Apertura/Clausura + Liguilla de 8 | `Liga MX`, 18 clubes reales NewLife, `apertura={"playoff": 8}` |
| 2 | Liga de Expansión MX, 16 clubes (ascenso suspendido) | `Liga de Expansion MX`, 16; enlace simulado con 2 ascensos |
| 3 | Liga Premier Serie A, 24 clubes | `Liga Premier Serie A`, 24 reales |
| 4 | Liga Premier Serie B, 24 clubes | `Liga Premier Serie B`, 24 reales |
| 5 | Liga TDP, 247 clubes | No implementada: excede el tope de clubes y jugadores |

El juego base no trae ninguna división mexicana (no aparece en
`game_top_division_countries`), así que las cuatro se crean nuevas. Los nombres
vienen de `NewLife-1.6b4-North-America.zip` (`country=124`). En Select Team:
carpeta `Mexico` con `Liga MX`, `Liga de Expansion MX` y `Liga Premier`
(Serie A/B).

## Estados Unidos — implementada sin duplicar la MLS

| Nivel | Sistema 2026 | Implementación |
| --- | --- | --- |
| 1 | Major League Soccer, 30 | **Ya existe en el juego** (cid 166/167): solo se referencia con `above=166` |
| 2 | USL Championship, 25 | `USL Championship`, 25 clubes reales de Wikipedia 2026 |
| 3 | MLS Next Pro, 30 | `MLS Next Pro`, 30, `legs=1` (58 jornadas exceden el máximo de 54) |
| 4 | USL League One, 17 | `USL League One`, 17 |
| 5 | UPSL, 47 | `United Premier Soccer League A/B`, 24+23, hermanas |
| 6 | NPSL (9+2+1) y USSL Championship (13) | `NPSL East/South/West` y `USSL Championship`; las zonas con 1-2 clubes se rellenan hasta 4 |
| 7 | USSL D2, 8 divisiones | 7 `USSL D2 <division> Division` (Heartland y Mountain se fusionan: el campo de rank llega a 7) |

Los clubes de niveles 5-7 vienen de NewLife (`country=135`); donde la fuente
solo da 1-2 clubes se usan marcadores numerados para que la liga sea jugable
(el mínimo del builder es 4 clubes). En Select Team: carpeta `USA` con una
subcarpeta por competición y los grupos A/B de UPSL, East/South/West de NPSL y
las siete divisiones de USSL D2. No se crea ninguna competición con el nombre
`Major League Soccer`.

## Europa — niveles inferiores de seis países

Fuente: `NewLife-1.6b4-Europe.zip`, volcada en `tools/data/europe_2026.json`.
Solo se crean clubes que **no** están ya en `Team.bin` (`tools/data/europe_game_names.json`),
de modo que no se duplica ningún club del juego. Las divisiones superiores
existentes se referencian por regulation id y nunca se recrean.

| País | División superior del juego (rid) | Divisiones nuevas |
| --- | --- | --- |
| Inglaterra | Championship (79) | League One, League Two, National League y sus dos zonas, más cuatro Premier de nivel 7 |
| Francia | Ligue 2 BKT (81) | National, National 2 A-C, National 3 A-H y 25 grupos Regional 1 |
| Alemania | Bundesliga (50) | 2. Bundesliga, 3. Liga, cinco Regionalliga y 13 Oberliga |
| Italia | Serie BKT (82) | Serie C A-C, Serie D A-I y Prima Categoria |
| Portugal | Primeira Liga (22) | Liga Portugal 2, Campeonato de Portugal A-D y Liga 3 Norte/Sur |
| España | LaLiga 2 (80) | Primera Federación A/B, cinco Segunda Federación, 18 Tercera Federación y 16 Preferente |

Los grupos que comparten un padre reciben `relegate` con el número exacto de
hermanos que bajan (calculado en `mkworld_conmebol.recipe()`), y `exchange=1`
en los grupos de nivel inferior, para que el conjunto de promociones encaje.
La liga `South West Peninsula Premier West` se descarta: quedaría en nivel 8
y el campo `rank` del juego solo llega a 7. En Select Team: carpeta por país y
una subcarpeta por familia (p. ej. `National 3`, `Regionalliga`, `Serie D`).

## Estado

Los 10 países CONMEBOL más México y EE. UU. entran en el mundo fusionado
(238 ligas, 2039 clubes nuevos). Cada país tiene sus ligas agrupadas en
carpetas de Select Team. Queda por cotejar en juego el quinto nivel de Chile
(requiere `fl26rank.lua`) y los niveles 5-8 de Perú (ligas
departamentales/provinciales/distritales).
