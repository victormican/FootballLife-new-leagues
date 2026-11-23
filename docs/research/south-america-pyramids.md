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

## Estado

Los 10 países CONMEBOL entran en el mundo fusionado (218 ligas). Cada país
tiene sus ligas agrupadas en carpetas de Select Team. Queda por cotejar en
juego el quinto nivel de Chile (requiere `fl26rank.lua`) y los niveles 5-8 de
Perú (ligas departamentales/provinciales/distritales).
