# FL27 - auditoria de ligas vs slot servido (2026-12-03)

Read-only. Cada `league`: `clubs=` vs entradas reales, equipos validos, y si su slot
esta en `serveslot` (fl26clubs lo sirve desde regulacion).

- Ligas: **1806**
- `clubs=` != real: **0**
- Entradas a equipo inexistente: **0**
- Slots servidos: **64** / sin servir: **1742**

| banda | servido | sin servir |
|---|---:|---:|
| native | 2 | 34 |
| 123-361 | 1 | 232 |
| 362-1841 | 1 | 1476 |
| 1842-2047 | 60 | 0 |

CSV: `docs/research/fl27-league-slot-audit-20261203/leagues.csv`.
Las bandas `native`/`123-361` las llena el juego; las custom (`>361`) son las candidatas
a lista vieja si no estan en `serveslot`. No se modifico nada.
