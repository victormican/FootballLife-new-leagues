# Plan: las competiciones del juego nunca se tocan + Classics en 3 carpetas

Fecha: 2026-12-01. Estado: plan aprobado, pendiente de ejecucion.

## Regla numero uno

**Las competiciones del juego se copian byte a byte y no se modifican nunca.**

- Tablas base: out/conmebol-base — **94 competiciones, 217 regulaciones, 1.389 entradas**.
- Sus cids, sus regulaciones, sus entradas y sus slots quedan **identicos**. Ninguna liga nuestra
  puede ocupar un cid, una regulacion, una entrada ni un slot nativo.
- game_replace del plan queda **vacio**. Nada de vaciar el 155 (Jupiler), ni el 17, 18, 19, 20,
  21, 22, 29, 30, 50, 67, 79, 115, 117, 118, 119, 134, 147, 162.
- Los slots nuestros empiezan en fl26world.SLOT_BASE = 362; el rango nativo 1..361 no se usa.
  Total de slots del juego: mkslots.NMAX = 2048.

## Lo que hay hoy (medido)

| | competiciones | regulaciones | entradas |
|---|---:|---:|---:|
| Juego (base) | 94 | 217 | 1.389 |
| Mundo instalado | 1.731 | 2.349 | 11.623 |

De las 1.731 del mundo:

- **838** son ligas de verdad (las que queremos).
- **893** son **ligas de 1 equipo** (clubs=1 legs=1 tier=0 conf=0 region=222), una por seleccion
  juvenil (X U15/U17/U20/U23) y por seleccion-region (Andalucia, Micronesia, Navarre, Raetia,
  Donetsk PR...). Las crea tools/national_extra.py (lineas 104 y 480-487) y **cada una toma un
  slot**, incluidos slots nativos.

Consecuencia: las listas de clubes de los slots nativos las sirve el mundo con 1 equipo
("Navarre" en el slot de la Premier, "China PR U20" en el de la Jupiler, etc.). Por eso las
nativas no se ven. Y el plan del mundo no tiene primera division belga: el 155 se vacio y no lo
tomo nadie.

## Fases

### 0. Congelar las nativas (linea base)

1. tools/native_baseline.py: de out/conmebol-base saca y guarda out/native-base.json con las 94
   competiciones (cid, region, slot, conf, regulation) y el sha256 de su regulacion y de sus
   entradas.
2. tools/native_guard.py --world <staging>: compara y **falla** si una sola de las 94 cambio, si
   una desaparecio o si una competicion nuestra pisa su cid, su slot o su regulacion.
3. Se engancha al final de build_world_combined.py y a verify_world_combined.py.

### 1. Quitar las 893 ligas de 1 equipo

tools/national_extra.py:

- **No** crear liga por equipo. Se van make_league y lines.append("league ... clubs=1 ...") de
  las lineas 480-487.
- Las selecciones juveniles y regionales siguen existiendo como **equipos** (Team.bin: bit
  nacional + pais + abreviatura), sin competicion: Select Team las lista por su pais, que es el
  sitio de una seleccion.
- Las 3 cabeceras de grupo (slots 9/10/11, regiones 229/230) se mantienen solo si hacen falta
  carpetas; si se mantienen, van a slot >= 362, nunca al rango nativo.

### 2. Repartir slots sin tocar los nativos

- leaguebuilder._free_slots y el plan: el conjunto de slots ocupados arranca con **todos los
  slots nativos** (1..361, de la linea base) y solo se reparten los >= 362.
- game_replace = [] en build_world_combined.py.
- Presupuesto: 2.048 slots; nativos 361; nuestras ligas 838; margen 849 para carpetas y Classics.

### 3. Belgica y las demas nativas

- La **Jupiler Pro League (cid 155)** se queda como esta en el juego: es la primera division belga
  y no se toca.
- Si el mundo quiere su piramide belga, va **encima** (Challenger 263, Nationale 1 261/715,
  Division 2/3 1105-1111) sin pisar la nativa.
- Lo mismo con Premier, LaLiga, Serie A, Bundesliga, Ligue 1, Eredivisie, Liga Portugal, J1,
  Saudi, Super Lig, Liga Profesional, Brasileirao, MLS, etc.

### 4. Reconstruir el mundo en staging

    python tools/build_world_combined.py --plan-only      # plan + native_guard
    python tools/build_world_combined.py                  # mundo completo en out/world-combined
    python tools/verify_world_combined.py                 # nativas intactas + 40/26 + caps

No se instala nada hasta que native_guard y verify_world_combined pasen.

### 5. Classics en 3 carpetas

- **Classic Clubs (100)**, **Classic Nations (100)**, **Brands (7)** como **3 carpetas** del
  Select Team, con el mecanismo de cabecera de grupo (una competicion de 0 equipos por carpeta,
  slot >= 362) y los equipos listados dentro.
- 207 equipos, **30 jugadores** cada uno; 3.924 jugadores nuevos + 2.286 reutilizados.
- Naciones sin bit de seleccion: **no se mezclan con las FIFA**.
- Las 11 Classic nativas del juego (ids 900-910) se quedan donde estan y conviven.

### 6. Instalacion y verificacion

1. Copia del mundo actual a .old; instalar el nuevo en _FL26SouthAmerica.
2. Select Team: **Belgica** muestra Jupiler Pro League, Challenger, Nationale 1 VV/ACFF,
   Division 2/3; **Inglaterra** Premier League; **Espana** LaLiga; **Alemania** Bundesliga;
   **Italia** Serie A; **Francia** Ligue 1; **Japon** J1 League; **Arabia** Saudi Pro League.
3. Classics: 3 carpetas con 100/100/7 equipos.
4. Plantillas: 30 en los clubes del mundo, 26 en las selecciones FIFA.
5. Partido, temporada y guardado.
6. native_guard en verde y caps teams=16258 players=3602764 dentro del set
   teams=17300 players=3922257.

### 7. Documentacion y commit

- docs/research/world-defects-2026-12-01.md (diagnostico, ya escrito).
- Este plan y el resultado de la verificacion.
- Un commit local, sin push.

## Riesgos y como se cubren

| Riesgo | Cobertura |
|---|---|
| Una liga nuestra pisa un cid/slot nativo | native_guard falla el build |
| Quitar las 893 ligas deja equipos invisibles | se listan por pais (bit nacional) + pool por continente |
| 893 equipos sin competicion rompen la temporada | son equipos de exhibicion: no juegan liga |
| Faltan slots | 2.048 - 361 nativos - 838 ligas = 849 |
| El mundo nuevo rompe partidas | se instala con copia .old y se puede volver |
