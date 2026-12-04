# FL27 — formatos reales de las competiciones pedidas (2026-12-03)

Documento de diseño. **No se ha modificado el mundo.** Fuente de la verdad de formato; la
implementación va por fases con respaldo.

## Estado actual en el mundo

Ya existen como `ccup` nativos/copiados:

| competición | línea actual | problema |
|---|---|---|
| UEFA Nations League | `ccup 2096 ... groups=4 entry=41:1..41:16` | solo 4 grupos; no representa Ligas A/B/C/D ni ascensos |
| Concacaf Nations League | `ccup 2101 ... groups=2 entry=41:1..41:8` | solo 2 grupos; no Ligas A/B/C |
| ASEAN Cup | `ccup 2106 ... groups=2 entry=41:1..41:8` | 8 selecciones; el formato real es 10/12 |
| AFC Champions League Two | `ccup 2059 ... groups=8 entry=...` | 8 grupos de 4 = 32: formato correcto; faltan rondas reales |
| AFC Challenge League | `ccup 2067 ... groups=8 entry=...` | 8 grupos; el real 2025/26 es **20 clubes / 5 grupos de 4** |
| Finalissima | `ccup 2115 ... groups=0 entry=41:1,41:2` | correcto |
| FIFA ASEAN Cup | no existe | crear |
| ASEAN Hyundai Cup | no existe | crear |
| Shopee Cup | no existe | crear |
| Mundial Sub-15/17/20 | no existen | crear |

## 1. FIFA ASEAN Cup (selecciones)

Formato 2025-26 anunciado: **dos divisiones** (División 1 y División 2), cada una con **dos
grupos de cuatro** a una vuelta; los campeones de grupo disputan la final de su división;
el campeón de División 2 asciende y el último de División 1 desciende.

- Participantes: selecciones ASEAN (11 + Timor-Leste), repartidas por ranking.
- Fase de grupos: 2 × 4 por división, 3 jornadas.
- Final divisional: 1 partido (o ida/vuelta si el calendario lo permite).
- Ascenso/descenso: 1 plaza.

## 2. ASEAN Hyundai Cup (ASEAN Championship, selecciones)

Formato real 2024: **10 selecciones**, dos grupos de cinco, round-robin a una vuelta;
top 2 de cada grupo → **semifinales y final a doble partido**; 3.º/4.º puesto opcional.

- 10 equipos: 9 clasificados directos + 1 ganador de previa (2 equipos).
- Grupos: 2 × 5, 4 jornadas.
- KO: semifinales ida/vuelta, final ida/vuelta.

## 3. Shopee Cup (ASEAN Club Championship)

Formato 2024-25/2025-26: **12 clubes**, dos grupos de seis, round-robin simple (6 partidos);
**top 4 de cada grupo → cuartos**; cuartos/semis/final a doble partido (final a doble).

- 12 clubes de las ligas ASEAN.
- Grupos: 2 × 6, 5 jornadas.
- KO: 8 equipos, QF/SF/final ida/vuelta.

## 4. AFC Champions League Two

Formato 2025-26: **32 clubes**, 8 grupos de 4 (4 Oeste + 4 Este), ida y vuelta;
top 2 → octavos; cuartos y semifinales a **un solo partido**; final a un solo partido.

- 32 plazas: campeones/posiciones de ligas AFC + previas.
- Grupos: 8 × 4, 6 jornadas.
- KO: R16 ida/vuelta; QF/SF/final single-leg.

## 5. AFC Challenge League

Formato 2025-26: **20 clubes**, 5 grupos de 4 en sede única (single round-robin);
**3 campeones + mejor segundo → cuartos**; cuartos/semis ida/vuelta; final single-leg.

- 20 clubes de asociaciones AFC emergentes.
- Grupos: 5 × 4, 3 jornadas.
- KO: 8 clubes; QF/SF a doble; final a un partido.

## 6. UEFA Nations League

Formato real 2024-25:
- **Liga A**: 16 selecciones, 4 grupos de 4; top 2 → fase final (semis/final).
- **Liga B**: 16, 4 grupos de 4; campeones ascienden; últimos descienden.
- **Liga C**: 16, 4 grupos de 4; campeones ascienden; dos peores descienden.
- **Liga D**: 6, 2 grupos de 3; campeones ascienden.
- Ascensos/descensos y play-offs entre segundos/terceros.
- Fase final: 4 equipos, semifinales y final a un partido.

No cabe en un solo `ccup` de 4 grupos: requiere **cuatro competiciones/regulaciones** (A/B/C/D)
con promoción entre ellas.

## 7. Concacaf Nations League

Formato real 2024-25:
- **Liga A**: 16 selecciones, 4 grupos de 4; top 2 → fase final (4).
- **Liga B**: 16, 4 grupos de 4; campeones ascienden.
- **Liga C**: 12, 2 grupos de 6; campeones ascienden.
- Fase final: semifinales y final.
- Ascensos/descensos entre ligas.

## 8. Mundial Sub-17 (FIFA 2025)

**48 selecciones**, 12 grupos de 4, round-robin; 1.º y 2.º + **8 mejores terceros** →
**ronda de 32**; eliminación directa a un partido hasta la final.

## 9. Mundial Sub-20 (FIFA 2025)

**24 selecciones**, 6 grupos de 4; 1.º y 2.º + **4 mejores terceros** → **octavos**;
eliminación directa a un partido.

## 10. Mundial Sub-15

No hay Mundial FIFA oficial Sub-15. Se usa el **formato del último Mundial grande de 48**
(Sub-17 2025): 48 selecciones, 12 grupos de 4, 1.º/2.º + 8 mejores terceros → ronda de 32,
eliminación directa. Si se prefiere un formato más corto: 24 selecciones / 6 grupos de 4 /
16 octavos.

## Clasificación (formato de clasificación)

Para los tres Mundiales Sub:
- Plazas por confederación (modelo FIFA): UEFA 16, CONMEBOL 6, CONCACAF 6, CAF 8, AFC 8, OFC 2,
  anfitrión 1 (ajustar a 48).
- Clasificación por **campeonatos continentales Sub** ya existentes en el mundo (Sub-15/17/20/23).
- Relleno por ranking FIFA Sub si faltan plazas.
- Fase final: sorteo por bombos, sin equipos del mismo país en el mismo grupo.

Para clubes:
- ACL2/Challenge/Shopee: plazas por **posición final de liga** y **campeón de copa** del país;
  previas para campeones de ligas menores.
- ASEAN Hyundai/FIFA ASEAN: ranking de selecciones ASEAN; previa para las dos últimas.

## Implementación por fases

1. **Piloto ACL2**: corregir `ccup` a 32/8 grupos y KO real; validar en juego. 
2. Challenge League: 20/5 grupos + mejor segundo. 
3. Shopee Cup: 12/2×6 + QF. 
4. ASEAN Hyundai Cup: 10/2×5 + semis/final. 
5. FIFA ASEAN Cup: dos divisiones. 
6. UEFA Nations League: A/B/C/D con promoción. 
7. Concacaf Nations League: A/B/C. 
8. Mundiales Sub-15/17/20 con clasificación por confederación. 

Cada fase: backup, `ccup`/regulación, `lpre`/calendario, logos, `serveslot`, validar `clubs=`,
arrancar juego y comprobar. No se toca lo estable sin backup.


## 11. CFU Club Shield (CONCACAF Caribe)

Formato 2025: **24 clubes**, **4 grupos de 6** en sede única; solo los **4 campeones de grupo**
pasan a **semifinales**; semifinales y final a un partido (el formato 2025 jugó 2 partidos por
club en la fase de grupos). 

- 24 plazas de las asociaciones CFU. 
- Grupos: 4 × 6, fase corta en sede única. 
- KO: 4 campeones → semifinales → final. 
- Los dos primeros del Shield ganan plaza para la **CONCACAF Caribbean Cup**. 

## 12. Carabao Cup (EFL Cup) — versión Nissin PR #156

Fuente de verdad: PR [#156](https://github.com/Matozanato/FootballLife-new-leagues/pull/156)
de **Nissin (`nissindiaz`)**, rama `fl27-carabao`, sha `9ba3304b6df6f5e7be38db83981464b465bf4d3c`
(draft; encima de `main`). 

Formato real que implementa:
- **92 clubes**. 
- **R1: 72 clubes EFL**, sorteo **North/South**. 
- **R2**: entran los clubes de **Premier League que no juegan competición europea**. 
- **R3**: entran los clubes de **Premier League en Europa**. 
- Luego **R4, cuartos, semifinales a doble partido y final a un partido**. 
- **Ronda preliminar** solo si las divisiones inferiores tienen más clubes de los que caben en R1. 
- Ganador → **play-off de Conference League**; si ya tiene plaza europea, pasa al mejor clasificado de Premier League sin plaza. Línea `uefa <reg> 0 <comp> <league>`, como la FA Cup. 
- **Una competición, una regulación** (no 10 cids/130 regs): cada ronda la crea el match maker y se guarda en la carrera. 
- `fl26chain`: el ganador del play-off de ascenso sube en lugar del club que el juego promovió por posición. 
- Menús: Fase inicial (R1/R2), Fase eliminatória (R3-final), goles, asistencias, títulos individuales, equipo del torneo y reglas. 

Pendiente del PR: mundo con 9 clubes ingleses en Europa (preliminar), regla de tarjetas (3 amarillas vs 2), plaza Conference en el cambio de temporada, goles/asistencias por edición, lista acumulada de participantes, fechas un día tarde y hub strip. 

**No se copia el PR a ciegas:** es draft, `mergeable=false`. Se porta el núcleo `kcup`/`stcup` y su formato, validando en nuestro mundo.


## 13. FIFA World Cup (selecciones, formato 2026)

- **48 selecciones**. 
- **12 grupos de 4**, round-robin a una vuelta. 
- Clasifican **1.º y 2.º de cada grupo + los 8 mejores terceros** → **ronda de 32**. 
- Eliminación directa a **un partido**: R32, octavos, cuartos, semifinales, tercer puesto y final. 
- Plazas 2026: **UEFA 16, CAF 9, AFC 8, CONMEBOL 6, CONCACAF 6, OFC 1**, anfitriones (3) y **2 plazas de play-off**. 
- Clasificación por **eliminatorias continentales** ya existentes; repesca intercontinental para las 2 últimas. 
- En el motor: el Mundial son las regulaciones **34 (grupos)** y **35 (KO)**; 48/12 grupos es edición de bits, no una competición nueva. 

## 14. FIFA Intercontinental Cup (clubes, formato 2024)

Torneo anual de **6 campeones continentales**, todo a **un partido**:
1. **Play-off AFC–OFC**: campeón AFC Champions League vs campeón OFC Champions League. 
2. **African–Asian–Pacific Cup**: campeón CAF Champions League vs ganador del play-off. 
3. **Derby of the Americas**: campeón CONMEBOL Libertadores vs campeón CONCACAF Caribbean/Champions. 
4. **Challenger Cup**: ganador African–Asian–Pacific vs ganador Derby of the Americas. 
5. **Final**: ganador Challenger Cup vs campeón UEFA Champions League. 

- 6 clubes, 5 partidos, sede neutral (Qatar 2024). 
- No confundir con el **FIFA Club World Cup** de 32 clubes (`ccup 2224`, 8 grupos), que ya está en el mundo. 
- Trofeos/segmentos: Intercontinental Cup, Challenger Cup, Derby of the Americas, African–Asian–Pacific Cup. 
- Clasificación: campeones de UEFA CL, CONMEBOL Libertadores, AFC CL, CAF CL, CONCACAF Champions/Caribbean y OFC CL de la temporada anterior. 


## 15. CAF U-23 Africa Cup of Nations (selecciones Sub-23)

Formato real:
- **8 selecciones** clasificadas por las eliminatorias de la CAF. 
- **2 grupos de 4**, round-robin a una vuelta. 
- **1.º y 2.º de cada grupo → semifinales**; final y tercer puesto. 
- **Los 3 primeros clasifican a los Juegos Olímpicos** (el cuarto juega repesca si aplica). 
- Se juega cada **4 años**, en año preolímpico. 
- En nuestro mundo: usar las **selecciones Sub-23 de la CAF** (`Selecciones Sub` → CAF → Sub-23), 8 finalistas por ranking/eliminatorias. 

## Prioridad de creación (de más lista a más compleja)

| # | Competición | Por qué | Complejidad |
|---:|---|---|---|
| 1 | **CAF U-23 AFCON** | 8 equipos, 2×4 + semis; selecciones Sub-23 ya existen | Baja |
| 2 | **Carabao Cup (Nissin #156)** | `kcup`/`stcup` ya probados; 92 clubes | Baja-media |
| 3 | **AFC Champions League Two** | `ccup 2059` ya existe; corregir KO real | Baja |
| 4 | **AFC Challenge League** | `ccup 2067` existe; pasar a 20/5×4 | Baja-media |
| 5 | **CFU Club Shield** | 24/4×6, campeones a semis | Media |
| 6 | **Shopee Cup** | 12/2×6, top 4, QF/SF/final | Media |
| 7 | **ASEAN Hyundai Cup** | 10/2×5, semis/final ida/vuelta | Media |
| 8 | **FIFA ASEAN Cup** | dos divisiones, 2×4 | Media |
| 9 | **FIFA Intercontinental Cup** | 6 campeones, 5 partidos | Media |
| 10 | **Mundial Sub-20** | 24/6×4, octavos | Media |
| 11 | **Mundial Sub-17** | 48/12×4, 32avos | Media-alta |
| 12 | **Mundial Sub-15** | 48/12×4, 32avos | Media-alta |
| 13 | **UEFA Nations League** | Ligas A/B/C/D, ascensos, fase final | Alta |
| 14 | **Concacaf Nations League** | Ligas A/B/C, ascensos, fase final | Alta |
| 15 | **FIFA World Cup 2026** | 48/12×4 + 8 mejores terceros; bits de reg 34/35 | Alta |


### Estado CAF U-23 AFCON: CREADA (2026-12-03, 23:08)

- `Competition` cid **3171**, `FL_CAFU23`, conf CAF (5), region 222. 
- Regulacion de grupos **63001** (2 grupos de 4; replicas 64025 y 65049) y knockout **63002** (4 clubes). 
- 8 selecciones Sub-23: Marruecos, Egipto, Nigeria, Senegal, Costa de Marfil, Ghana, Camerun y Sudafrica. 
- `ccup 63001 ko=63002 groups=2 entry=... national=1`. 
- `sider.log`: `cup 63001 (knockout 63002) from the world file: 2 groups, 8 entries`; juego arranca. 
- Respaldo `D:/FL27-backups/caf-u23-20261203-230851`. 


## 16. Torneo de Esperanzas de Toulon (Maurice Revello) - CREADO

Formato 2025: **8 selecciones Sub-20**, **2 grupos de 4**, top 2 -> semifinales; final y tercer
puesto. Todo Sub-20, con **Francia Sub-20** como invitada fija; el resto se sortea.

- cid **3172**, `FL_TOULON`, conf UEFA (2), region 222.
- Regulacion de grupos **63007** (2 grupos; replicas 64031/65055) y knockout **63008**.
- Invitados: Francia, Japon, Mali, Congo, Mexico, Dinamarca, Panama y Arabia Saudita
  (orden barajado con semilla 2026; Francia siempre dentro).
- `ccup 63007 ko=63008 groups=2 entry=... national=1`.
- `sider.log`: `cup 63007 (knockout 63008) ... 2 groups, 8 entries`.
- Respaldo `D:/FL27-backups/toulon-20261203-231215`.


### Toulon: sorteo por temporada

Francia Sub-20 queda fija en ntry (siempre invitada). La fase de grupos la sortea el motor de
copas en cada edicion; se anadio cupdraw 63007 random como refuerzo. No se fija a Francia en
un grupo concreto. Respaldo del world: D:/FL27-backups/toulon-random-20261203-2320.txt.


### Estado Carabao Cup: CREADA / renombrada (2026-12-03, 23:20)

El mundo ya tenia kcup reg=48 top=17 low=79,365,366 size=32 sf2=27 ... sobre la competicion
CUSTOM_CUP (cid 37, reg 48); era el prototipo de Nissin. Se renombro la competicion a
**Carabao Cup** (codigo CARABAO_CUP, conf UEFA) y la regulacion 48 a Carabao Cup, con
R_TEAMS=32. sider.log: kcup -- reg 48, top 17, 3 division(s) below, first round filled on
day 213. Respaldo D:/FL27-backups/carabao-name-20261203-232009.

No se porto aun l26chain promotion play-off del PR #156; el cup se juega con kcup.


### Estado AFC Champions League Two: YA EXISTE (2026-12-03)

- Competicion cid **515**, ccup 2059 ko=2060 groups=8, comp=8, nombre AFC Champions League Two.
- l26swiss: **cup 2059 (knockout 2060) ... 8 groups, 32 entries**. 
- Regulacion de grupos 2059 (type 2) y knockout 2060 (type 3, 16 clubes). 
- No se creo otra competicion: ya estaba en el mundo y el motor la carga. Solo queda validar en pantalla el formato de R16/QF/SF/final.


### Estado CFU Club Shield: aproximacion real por grupos (2026-12-03, 23:28)

No se puede 4x6 en un solo ccup. Se crearon **4 ligas de grupo** de 6 clubes
(cids 3180-3183, rids 63040-63043, slots 2000-2003) con 24 clubes CFU (3 por liga de
324/975/487/974/494/969/496/968), serveslot para cada slot. El **KO de 4** es un
ccup 63071 (like=23, 4 entradas 63040:1..63043:1) con semifinal y final. Se retiro la
linea vieja ccup 2069.

l26swiss: cup 63071 ... a knockout of 4. Juego arranca. Respaldo
D:/FL27-backups/cfu-shield-20261203-232832.


### CFU y Caribbean Cup (2026-12-04)

CFU Club Shield **no** alimenta la Copa Centroamericana; alimenta la **CONCACAF Caribbean Cup**.
Se modifico ccup 2072 para que sus 16 entradas incluyan 58001:0 (campeon CFU) y
58001:254 (subcampeon CFU, CUP_RUNNER), reemplazando las dos ultimas plazas de liga.
cup 2072 ... 16 entries carga correctamente. No se toco la Copa Centroamericana (ccup 2074).
