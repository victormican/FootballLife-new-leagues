# FL27 - auditoría de ligas: clubs= vs entradas reales (2026-12-03)

Mundo `_FL26SouthAmerica`. Criterio: para cada línea `league`, el campo `clubs=N` debe
coincidir con el número de filas `CompetitionEntry` con equipo válido de esa `cid`,
ninguna línea con clubes puede estar vacía, y ninguna entrada puede apuntar a un
equipo inexistente en `Team.bin`.

## Resultado

- Líneas `league`: **1805**
- Equipos en `Team.bin`: **15341**
- Entradas reales en las ligas del mundo: **11804**
- `clubs=` != entradas reales: **0**
- clubes>0 sin entradas: **0**
- entradas a equipo inexistente: **0**
- ligas con entrada a equipo inexistente: **0**


## Classics (grupo 12)

| slot | cid | clubes | nombre |
|---|---|---|---|
| 1842 | 3160 | 30 | Classic Clubs 1/4 |
| 1843 | 3161 | 30 | Classic Clubs 2/4 |
| 1844 | 3162 | 30 | Classic Clubs 3/4 |
| 1849 | 3163 | 10 | Classic Clubs 4/4 |
| 1850 | 3164 | 30 | Classic Country 1/4 |
| 1892 | 3165 | 30 | Classic Country 2/4 |
| 1893 | 3166 | 30 | Classic Country 3/4 |
| 1894 | 3167 | 12 | Classic Country 4/4 |
| 1845 | 3168 | 30 | Classic Brands 1/2 |
| 1846 | 3169 | 10 | Classic Brands 2/2 |
