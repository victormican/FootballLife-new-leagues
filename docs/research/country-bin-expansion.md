# Country.bin: ¿se puede ampliar por encima de 255 filas?

Investigación de solo lectura (2026-12-01) sobre FL 2027 27.1.1.0 y el mundo instalado.

## Veredicto

**Condicional.** El formato y el motor admiten más filas: no hay contador de filas, el id
va dentro de la fila en 9 bits y el motor indexa por id (orden + búsqueda binaria), no por
posición. La lista de países del Team DB reserva 400 y recorta en silencio por encima.
El tope práctico es 400 filas / id 511; el proyecto solo ha probado 255 y tiene un guard
sin medición.

## Formato (1420 B = 0x58C)

- +0x000 u32: bits 0-9 id de nombre; **bits 10-18 country/flag id (9 bits)**; bits 19-31 desconocidos.
- +0x004 u8 región (1 Asia, 2 Europa, 3 África, 4 América N, 5 América S, 6 Oceanía).
- +0x005 u8 confederación (2 UEFA, 3 AFC, 4 CONMEBOL, 5 CAF, 6 CONCACAF, 7 OFC).
- +0x094 + 70k: 18 columnas de nombre (0 español, 1/2 inglés, 3 español, 5 turco, 6 portugués;
  k=8 en +0x2C4 = código de 3 letras).
- Sin cabecera ni contador: filas = bytes descomprimidos / 1420.

## Mundo instalado

- 255 filas, 255 ids distintos, **0 filas libres**.
- 308 ids usados por equipos; **53 sin fila** (35, 252-297, 299-302, 305, 306).
- 603 equipos y 9.142 jugadores usan ids >255.
- 204 ids libres sin fila ni equipo: 0, 307-310, 313-511.
- Los ids sin fila **no crashean**: bandera por id (flag_%03d.png), nombre por Team.bin y
  confnames del módulo. Riesgo existente: las 42 filas añadidas son copia de Afganistán y
  están todas en AFC (región 1, conf 3), incluidas Oceanía y CONIFA.

## Motor (evidencia)

- Cargador de tablas 0x14125F670: cuenta = tamaño / stride, sin tope.
- Lista de países 0x1414EFF60: reserva 0x190 = 400 y recorta a 400 (0x1414F0097).
- Orden 0x1414E7BA0 y búsqueda 0x1414E35C0: comparan (row[0] >> 10) & 0x1FF.
- Guard del repo sin medición: tools/verify_world_combined.py:646 ("256 crashes the game").

## Para añadir filas

- tools/add_national_groups.py: subir el guard de 255 y crear filas para los ids sin fila.
- tools/national_extra.py: 41 naciones 261-301 sin fila.
- tools/fix_national_teams.py: escribir +4 región, +5 confederación, nombres y código +0x2C4.
- tools/verify_world_combined.py: techo 400.
- No hay que tocar caps, parches, DLL (NCTRY 1024) ni banderas.
- No copiar a ciegas los bits 0-9/19-31 de la fila 0; ids únicos y ordenados.

## Experimento mínimo (en copia del juego, nunca en el instalado)

1. Copiar el juego a D:/SP Football Life 2027 - countrytest y comprobar arranque base.
2. Añadir UNA fila id 313 (copia, +4=1, +5=3, nombres de relleno) = 256 filas. Sin tocar
   Team.bin, Player.bin ni el world file.
3. Arrancar, menú, Edit (lista de países) y Select Team; 60 s vivo y sider.log sin abortos.
4. Repetir con id 300 (Vaticano, 31 equipos): debe mostrar nombre y bandera.
5. Objetivo real: 53 filas nuevas = 308 filas; luego 400 y 401 para el techo.
6. Criterio: proceso vivo, sin ABORTED/MISMATCH, nombre y bandera visibles, ML nueva guardada.
