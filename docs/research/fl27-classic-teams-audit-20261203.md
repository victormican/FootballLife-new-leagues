# FL27 - auditoría del menú nativo Classic Teams (2026-12-03)

Classic Teams nativo = slot 5. Un equipo entra si `Team.bin +0x4F` tiene el **nibble
alto = 1** (valores vistos en el mundo: 16, 18, 23 = 0x10|bajos, 0x12|bajos, 0x17).
Aparte hay equipos con `0x4F == 1` (nibble bajo), que NO son clásicos por esa regla.

- Equipos con nibble alto 1 (Classic Teams): **265**
  - 11 clásicos nativos del juego (ids 900-910)
  - **254** genéricos `CLASSIC EXTRA` añadidos por `tools/add_native_classic_extras.py`
- Equipos con `0x4F == 1` (nibble bajo, no clásicos): **36**

## Classic Teams nativo (nibble alto 1, no CLASSIC EXTRA)

| id | equipo | competición actual |
|---|---|---|
| 900 | Rainmakers Classics | — (sin competición) |
| 901 | Fireblast Classics | — (sin competición) |
| 902 | Warmstorm Classics | — (sin competición) |
| 903 | Powerball Classics | — (sin competición) |
| 904 | Wildcats Classics | — (sin competición) |
| 905 | Screambeem Classics | — (sin competición) |
| 906 | Meanmachine Classics | — (sin competición) |
| 907 | Predators Classics | — (sin competición) |
| 908 | Thunderstrike Classics | — (sin competición) |
| 909 | Monsters Classics | — (sin competición) |
| 910 | Titans Classics | — (sin competición) |

## Equipos con 0x4F == 1 (nibble bajo; revisar si el juego los mete en Classic Teams)

| id | equipo | competición actual |
|---|---|---|
| 116 | Ajax Amsterdam | cid 13 Eredivisie (sin línea); cid 19 KNVB Cup (sin línea); cid 174 UEFA Conference League (sin línea) |
| 136 | Vasco da Gama | cid 24 Copa do Brasil (sin línea); cid 21 Brasileirão Série A (sin línea) |
| 150 | FC Tokyo | cid 41 J1 League (sin línea); cid 44 The Emperor's Cup (sin línea) |
| 213 | LOSC Lille | cid 12 Ligue 1 (sin línea); cid 18 Coupe de France (sin línea); cid 2 UEFA Champions League (sin línea) |
| 245 | SC Heerenveen | cid 13 Eredivisie (sin línea); cid 19 KNVB Cup (sin línea) |
| 256 | PEC Zwolle | cid 13 Eredivisie (sin línea); cid 19 KNVB Cup (sin línea) |
| 271 | Lokomotiv Moskva | cid 114 Mir Russian Premier Liga (sin línea); cid 115 Russian Cup (sin línea) |
| 274 | Cruzeiro EC | cid 516 Copa Sudamericana (sin línea); cid 24 Copa do Brasil (sin línea); cid 21 Brasileirão Série A (sin línea) |
| 344 | Excelsior Rotterdam | cid 13 Eredivisie (sin línea); cid 19 KNVB Cup (sin línea) |
| 418 | AS Saint-Étienne | cid 68 Ligue 2 BKT (sin línea); cid 18 Coupe de France (sin línea) |
| 1036 | Tajikistan | — (sin competición) |
| 1217 | CSKA Moskva | cid 114 Mir Russian Premier Liga (sin línea); cid 115 Russian Cup (sin línea) |
| 1242 | CA Rosario Central | cid 22 Liga Profesional de Fútbol (sin línea); cid 49 Copa Argentina AXION (sin línea) |
| 1246 | Botafogo | cid 24 Copa do Brasil (sin línea); cid 21 Brasileirão Série A (sin línea); cid 5 Copa Libertadores (sin línea) |
| 1255 | São Paulo FC | cid 516 Copa Sudamericana (sin línea); cid 24 Copa do Brasil (sin línea); cid 21 Brasileirão Série A (sin línea); cid 5 Copa Libertadores (sin línea) |
| 1706 | FC Basel 1893 | cid 109 Swiss Super League; cid 506 Schweizer Cup (sin línea); cid 1416 Swiss Super League Super Cup (sin línea) |
| 2191 | Universidad Católica | cid 23 Liga de Primera (sin línea); cid 56 Copa Chile (sin línea) |
| 2194 | Cúcuta Deportivo | cid 122 Liga BetPlay DIMAYOR (sin línea); cid 123 Copa BetPlay Dimayor (sin línea) |
| 2216 | Sporting Cristal | cid 850 Liga 1 Perú; cid 441 Copa de la Liga Perú (sin línea); cid 232 Liga 1 Perú (sin línea) |
| 2709 | Deportes Concepción | cid 23 Liga de Primera (sin línea); cid 56 Copa Chile (sin línea) |
| 2726 | Independiente Rivadavia | cid 22 Liga Profesional de Fútbol (sin línea); cid 49 Copa Argentina AXION (sin línea) |
| 4218 | Carrarese Calcio | cid 69 Serie BKT (sin línea); cid 16 Coppa Italia (sin línea) |
| 5028 | FC Famalicão | cid 535 Taça da Liga (sin línea); cid 14 Liga Portugal Betclic (sin línea); cid 20 Taça de Portugal (sin línea) |
| 5063 | Minnesota United FC | cid 40 Major League Soccer (sin línea) |
| 5137 | EC Juventude | cid 24 Copa do Brasil (sin línea); cid 90 Brasileirão Série B (sin línea) |
| 5988 | Laos | — (sin competición) |
| 69710 | Ulsan HD FC | cid 782 K League 1; cid 368 Korea Cup (sin línea); cid 8 AFC Champions League (sin línea); cid 102 Pre-season friendly Cup (sin línea); cid 159 K League 1 (sin línea) |
| 71212 | Sharjah FC | cid 790 UAE Pro League; cid 379 UAE President's Cup (sin línea); cid 1632 UAE League Cup (sin línea); cid 8 AFC Champions League (sin línea); cid 167 UAE Pro League (sin línea) |
| 80750 | Laos Sub-15 | cid 1781 Laos Sub-15 |
| 80751 | Laos Sub-17 | cid 1782 Laos Sub-17 |
| 80752 | Laos Sub-20 | cid 1783 Laos Sub-20 |
| 80753 | Laos Sub-23 | cid 1784 Laos Sub-23 |
| 80838 | Tayikistán Sub-15 | cid 1869 Tayikistán Sub-15 |
| 80839 | Tayikistán Sub-17 | cid 1870 Tayikistán Sub-17 |
| 80840 | Tayikistán Sub-20 | cid 1871 Tayikistán Sub-20 |
| 80841 | Tayikistán Sub-23 | cid 1872 Tayikistán Sub-23 |

## Valores presentes de 0x4F en Team.bin

0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 16, 18, 23, 83


## Menú NO nativo: nuestro grupo 12 «Classics» (creado por nosotros)

Grupo 12 (confnames `360:Classics`). **242 equipos** en 5 filas:

- `Classic Clubs` cid 2900: **100 clubes** (los 56 pedidos + 44 relleno; **todos los 100 pedidos
  de `out/classics-100.txt` están presentes**, coincidencia exacta).
- `Selecciones 1/3`, `Selecciones 2/3`, `Selecciones 3/3` cids 2903-2905: 34 + 34 + 34 = 102
  selecciones clásicas.
- `Brands` cid 2906: 40 marcas.

**Equipos uruguayos / con nombre uruguayo en el grupo 12:** `Peñarol 1966 Clásico`,
`Peñarol 1987 Clásico`, `Nacional 1988 Clásico`, `Atlético Nacional 1989 Clásico`,
`Atlético Nacional 2016 Clásico`, `Uruguay Classics`. Son **variantes clásicas del paquete
NewLife**, no clubes que salieron de sus ligas (no tienen pool=1 y sí pueden pertenecer a
competiciones normales además). 

Ninguno de estos 242 tiene pool=1: solo aparecen en este grupo, no en el nativo Classic Teams.

## ¿Por qué no ves los Classics pedidos?

- En los datos los 100 pedidos **sí están** en `Classic Clubs`. Posibles causas de no verlos en
  pantalla, por orden de probabilidad:
  1. **Demasiada lista**: `Classic Clubs` tiene **100** entradas; si el menú pagina/límite
     (~48 por vista) o el orden no es por id, los pedidos pueden caer fuera de la vista. El
     documento `fl27-menu-layout-20261202` recomendaba **filas <= 48**.
  2. **Ruido del grupo**: el grupo 12 mezcla 100 clubes + 102 selecciones + 40 marcas; los
     equipos uruguayos/clásicos citados son extras, no sustitutos.
  3. **Juego no reiniciado** tras el último cambio, o una captura del menú nativo (slot 5) en
     vez del grupo `Classics`.
