# Hito 5 - fusión de los duplicados nativa/mundo (plan)

## Qué se pretende, en orden

1. **Mapa y auditoría (solo lectura, lo primero).**  Emparejar cada competición nativa (cid < 256)
   con su copia del mundo por nombre y comprobar que los clubes se corresponden **1 a 1 por
   nombre**.  Salida: la lista de pares y de clubes (nativo -> mundo) y cualquier anomalía
   (nombres repetidos dentro de una liga, club sin pareja).  Sin tocar nada.
2. **Decisión sobre las anomalías** (si las hay): los pares que no casen 1 a 1 se apartan y se
   revisan a mano; el resto sigue.
3. **Staging**: copia del mundo y las tablas; aplicar allí, nunca en el instalado.
4. **Reescritura**: por cada club nativo N -> mundo W:
   - entradas de competición con N pasan a W (incluidas las copas, si alguna);
   - los jugadores asignados a N quedan **libres** (se borra su asignación), no se fusionan en W
     (W ya tiene su plantilla);
   - las líneas del mundo que nombren N (`nopool`, `fans`, `fansx`) pasan a W;
   - los clubes nativos quedan **huérfanos** (sin competición) en esta fase.
5. **Verificación**: ninguna liga con dos clubes del mismo nombre; copas intactas;
   `verify_world_share` PASS; `native_guard` 244/0; partido de prueba.
6. **Limpieza opcional**: borrar los clubes huérfanos (2.214 ids) cuando lo anterior esté estable.
   Es el paso con riesgo (las filas de `Team.bin` se desplazan), por eso va al final y aparte.

## Alcance medido

- 88 pares por nombre de reglamento con copia en el mundo (**1.328 clubes nativos**), todos con
  **conjuntos de nombres idénticos** (0 anomalías en la comprobación 1 a 1).
- El listado amplio de duplicados (`fl27-duplicates-20261202.md`) habla de 151 pares y 2.214
  clubes: la diferencia son pares cuyo nombre de línea del mundo no coincide con el de la
  regulación; el script de fusión usará el nombre de la regulación (el que ve el juego) y
  reportará los que queden fuera.
- Los clubes del mundo son los que usan las copas y los calendarios; los nativos solo su liga.

## Criterio de aceptación

- Un solo club por nombre en todo el mundo (salvo los clásicos, que son otra cosa).
- Ninguna competición pierde equipos: las nativas conservan su nombre y sus entradas, ahora con
  los ids del mundo.
- Copas, calendarios y `native_guard` sin cambios.
- Backups: tablas y mundo antes de cada fase.

## Lo que NO se hace en este hito

- No se borran competiciones nativas (se quedan, con los clubes del mundo).
- No se tocan escudos, kits ni plantillas del mundo.
- No se borran equipos hasta la fase 6.

### Paso 1 hecho: mapa y auditoría (2026-12-02)

`tools/merge_duplicates_map.py` (solo lectura) empareja cada competición nativa con su copia
del mundo por nombre y casa los clubes por nombre exacto:

- **91 pares**, **1.344 clubes nativos**, **1.342 casados 1 a 1**.
- **141 competiciones nativas sin copia en el mundo**: se quedan como están (las grandes:
  Premier, LaLiga, Serie A, Bundesliga, Ligue 1, Jupiler...).
- **2 anomalías, en un solo par**: `Superliga BetPlay` (cid 124) tiene dos copias en el mundo
  (1551 y 1591) y sus dos clubes (Independiente Santa Fe, Junior FC) no aparecen en la elegida;
  ese par se aparta para revisarlo a mano.
- El resto de pares casa al 100% (A-League 12/12, Bahrain 12/12, Bangladesh 13/13, ...).

Salida: `out/merge-map.json` (pares y mapa club nativo -> club del mundo) y `out/merge-map.txt`.

### Anomalía de la Superliga resuelta (2026-12-02)

La `Superliga BetPlay` del juego (cid 124) es la de **mayores** (Santa Fe, Junior); las dos de
nuestro mundo con el mismo nombre eran las **juveniles** (U17 y U19, Águilas Doradas y Alianza).
Se dejan como estaban las de mayores y se renombran las juveniles:

- cid 1551 -> `Superliga BetPlay U17`
- cid 1591 -> `Superliga BetPlay U19`

Con eso el mapa queda en **90 pares, 1.342 clubes, 1.342 casados 1 a 1, 0 anomalías**, y la
Superliga de mayores queda fuera de la fusión (no tiene copia nuestra).  Backup
`livecpk/superliga-names-20261202-212403`.

### Fusión aplicada (2026-12-02)

`tools/merge_duplicates_apply.py` sobre una copia (staging), verificado y luego instalado:

- **1.210 clubes** nativos repointados a su gemelo del mundo (1.210 filas de entrada, mismas
  cuentas por liga: 21.139 entradas antes y después).
- **31.246 asignaciones** de jugadores de esos clubes quedan **sin fila**: sus jugadores pasan a
  agentes libres, no se fusionan en la plantilla del mundo (la tabla representa al agente libre
  por ausencia de fila, no por un equipo centinela).
- **0 líneas del mundo** (`nopool`/`fans`) nombraban esos clubes.
- Los clubes nativos quedan **huérfanos**: 16.293 equipos, 12.779 en competición, **3.514
  huérfanos** (1.210 de esta fusión; el resto venían de antes).
- `verify_world_share` PASS; ninguna competición con un nombre de club repetido (las 5 que hay ya
  estaban); `native_guard` con el mismo aviso previo (cid 51 renombrado por el Academy), ninguno
  nuevo.
- Backup: `livecpk/merge-before-20261202-213009`; staging: `merge-staging-20261202-212849`.

Pendiente de este hito: la comprobación en juego.  La revisión posterior
(`fl27-review-20261202.md`) encontró que el plan original hablaba de 114 pares de cids y este
hito cubrió 90: quedan **25 pares internos** (los dos cids en 0..255), fuera del alcance de este
mapa, más 312 grupos de clubes duplicados entre competiciones.

### Limpieza de huérfanos (2026-12-02)

`tools/merge_cleanup_orphans.py` borró de `Team.bin` los equipos que no tenían entrada, ni
asignación de jugador, ni línea `nopool`/`fans` del mundo: **1.212 filas** (16.293 -> 15.081).

Al comprobar las referencias que quedaban aparecieron dos cosas que el primer barrido no veía:

- `Tactics.bin` guarda el club en `+0x04` (dos filas por club) y `TacticsFormation.bin` cuelga
  de la clave de táctica (33 filas por clave).  Los 1.212 equipos tenían **2.424 tácticas** y
  **79.959 filas de formación**; `tools/merge_cleanup_tactics.py` las quitó y comprobó que toda
  táctica viva nombra un equipo que existe y que cada clave conserva sus 33 filas.
- Las **31.246 asignaciones** de los clubes fusionados se habían dejado con equipo
  `0xFFFFFFFF`, un valor que la tabla no usa nunca; el juego representa un agente libre con
  **ausencia de fila**, así que se borraron las filas (backup
  `livecpk/assignments-before-20261202-214036`).  `merge_duplicates_apply.py` ya lo hace así.
  Quedan 484.422 asignaciones y **3.128.361 agentes libres**.

El campo `Team.bin +0x34` que dio 5 coincidencias con ids borrados **no es una referencia**:
es la base del presupuesto de Master League (`leaguebuilder.py:9284`), no un equipo.  El resto
de tablas no nombraba a ninguno de los 1.212.

Estado tras la limpieza: **15.081 equipos**, 21.139 entradas, 27.020 tácticas, 891.660 filas de
formación, 484.422 asignaciones; `verify_world_share` PASS y `native_guard` con el mismo aviso
previo (cid 51).  Backups: `cleanup-before-20261202-213546` (Team.bin) y
`tactics-before-20261202-214111`.