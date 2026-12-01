# Dos defectos del mundo y los Classics (2026-12-01)

## 1. Las competiciones nativas desaparecieron del Select Team

Causa medida en el mundo instalado (`_FL26SouthAmerica`):

- `national_extra.py` (linea 104 `REGION = 222`, linea 486) crea **893 ligas de 1 solo equipo**
  (`clubs=1 legs=1 tier=0 conf=0 region=222`) y les da **un slot del juego a cada una**
  (`_free_slots`, lineas 480-487). Esos slots son los que Select Team usa para dibujar la lista
  de clubes de cada competicion.
- El plan del mundo ademas declara `game_replace` sobre slots nativos
  (`155, 117, 118, 119, 134, 147, 17, 18, 19, 20, 21, 22, 29, 30, 50, 67`), que vacia la
  competicion nativa de ese slot.

Resultado en las tablas del mundo (`cid: base -> mundo`):

| cid | liga nativa | lo que hay hoy |
|---:|---|---|
| 17 | Premier League | Navarre |
| 18 | Serie A | Valencia |
| 19 | LaLiga | Murcia |
| 20 | Ligue 1 | Extremadura |
| 21 | Eredivisie | Castile and Leon |
| 50 | Bundesliga | Micronesia |
| 52 | J1 League | Nauru |
| 79 | EFL Championship | Afghanistan U23 |
| 115 | Jupiler Pro League | China PR U20 |
| 162 | Saudi Pro League | Iraq U23 |

Y el plan del mundo **no tiene primera division belga**: sus 12 ligas de Belgica son Challenger,
Nationale 1 VV/ACFF, Division 2/3 y las U17/U19 del academy. El slot 155 (Jupiler) se vacio y no
lo tomo ninguna liga nuestra, por eso Belgica solo muestra U17, U19, Challenger y Nationale 1 VV.

## 2. Las selecciones creadas como ligas

Las 852 selecciones juveniles (`X U15/U17/U20/U23`) y las selecciones-region (Andalucia,
Asturias, ..., Micronesia, Nauru, Donetsk PR, Raetia, Chameria) existen como **una competicion de
un equipo cada una**, colgando de 3 cabeceras de grupo (slots 9/10/11). Eso es lo que roba los
slots nativos. Una seleccion no necesita competicion: se lista por su pais.

## 3. Classics (hecho, capa de datos)

`tools/classics_layer.py` + `tools/run_classics_layer.ps1`:

- 207 equipos (100 clubes + 100 naciones + 7 marcas), ids 81534-81740, filas 16051-16257.
- 3.924 jugadores nuevos + 2.286 reutilizados, 6.210 asignaciones, 30 por equipo.
- Grupo **Classic Teams** (Team.bin +0x4f nibble 1), bit de seleccion **quitado** a las naciones
  para no mezclarlas con las FIFA.
- Nativas intactas: 11 del juego (900-910) y los 5.239 equipos del juego base, todos presentes.
- Caps: set 17.300 / 3.922.257 (hacia falta para 16.258 equipos).
- Capa montada como `livecpk\_FL26Classics` delante del mundo; `-Restore` la quita.

## Arreglo pendiente

1. Quitar las 893 ligas de 1 equipo (tablas + `fl26world.txt`) y devolver sus slots.
2. Restaurar las competiciones nativas de `game_replace` desde `out/conmebol-base`
   (Competition / CompetitionRegulation / CompetitionEntry).
3. Anadir la primera division belga (Jupiler) al plan, o no vaciar el 155.
4. Recolocar esos 893 equipos por su grupo (Europa 2, Asia-Oceania 3, Latinoamerica 6,
   Africa 7) sin competicion.
5. Classics en 3 carpetas (Classic Clubs / Classic Nations / Brands) con el mecanismo de
   cabeceras de grupo (slots 9/10/11), no como ligas de 1 equipo.
