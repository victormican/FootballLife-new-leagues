# Copa: el reparto de la temporada está especializado por cid nativo

Fecha: 2026-12-07. Continuación de `fl27-cup-menu-20261205.md`.

## 1. El buscador de fase y su bit

`0x1415177e0(cid*, byte*)` recorre el array de regulaciones del bloque de edición
(`[owner+0x48]`, base y contador leídos de las instrucciones parcheadas) y devuelve el id
de una regulación de fase para esa competición:

- primero busca `kind == 3` con `+0x76 == 0xffff` y el bit 8 de `+0x304`;
- si no, `kind == 2` con el bit 8 de `+0x304` (y, si `*byte != 0`, `0x1546c70(reg) != 0`);
- si no, `kind == 5` o `kind == 6`.

En la base de datos completa el bit 8 está **a cero** en todas las filas. En una carrera
nativa el cargador del modo lo enciende en las 8 regulaciones de EURO (medido:
`+0x304` pasa de `0x0622dc07` a `0x0622dd07`).

`fl26cup.arm.dll` enciende ese único bit en las filas del cid confirmado antes del decide y
consulta al propio buscador. Medido en vivo: `arm: cid=3035 rows=4 marked=1 phase=2750`.
El gate ya devuelve nuestra fase de grupos.

## 2. Tras confirmar, el bloque del modo se reconstruye a cero

Lectura en vivo justo después de confirmar Copa Acre (`out/season/arm_after.json`):

- antes (menú): `reg_count = 4086`, cabecera con 1024 entradas sentinela;
- después: `reg_count = 0`, cabecera 1024 sentinela, pool 3600 sentinela.

O sea: el paso que reconstruye la temporada **sí corre** al confirmar, pero copia cero
regulaciones para nuestra copa. El contador no se escribe en ningún sitio con
desplazamiento literal en todo el ejecutable (barrido completo): el bloque se rellena por
copia en bloque de una imagen de temporada.

## 3. El switch por cid (hallazgo principal)

En `0x1518dd0` (dentro de una función grande que acaba en `0x1519278`):

```
mov eax, [r15+0x1787b58]     ; el cid que el decide acaba de guardar
add eax, -2
cmp eax, 0x23               ; solo cids 2..37
ja  0x1519264               ; <- epílogo: no se configura nada
movzx eax, byte [rcx+rax+0x15192dc]
mov edx, [rcx+rax*4+0x15192b8]
jmp rdx                     ; switch por cid nativo
```

Los casos (p. ej. `0x1518df7`):

- comprueban `[r15+0x1787aa0]`;
- llaman a `0x14bb000(reg)` (regulación por id);
- cuentan y recorren una colección con `0x14d62c0(selector, 0x32)` /
  `0x14d6290(selector, 0x32, i)`;
- insertan cada elemento en un contenedor con `0x140aee6e0`.

Conclusión: **la construcción de la temporada de copa tiene un caso escrito a mano por cada
cid nativo**. Para cualquier cid fuera de 2..37 se salta todo. Eso explica de una vez por qué
fallan nuestras copas **y** las nativas ocultas: no es un flag, es un switch de código.

## 4. Máquina de estados de páginas (contexto)

`0x141fa0f90` despacha 16 pasos (id 0..15 en `[estado+0x54]`). La página N llama al virtual
`vtable + 0x40 + (N-1)*8` y solo avanza si devuelve cierto. Las vtables de página
(`0x271b738`, `0x267cc48`, `0x2668140`) comparten los mismos slots: la lógica es genérica de
UI; lo específico de la copa está en el switch del punto 3.

## 5. Siguiente experimento propuesto

Sonda en `0x1518dd0` que registre `cid`, `r14`, `rdi`, `r15+0x1787aa0` y el resultado de
`0x14d62c0(r14, 0x32)` para EURO y para Copa Acre. Si `r14` es el objeto de nuestra
competición, el caso nativo se puede reutilizar llamándolo con nuestros datos; si no,
habrá que escribir el caso genérico en el módulo.

## 6. Medido después: regwalk SÍ corre en Copa (corrección)

Al seleccionar EURO en la sesión del 2026-12-07 la sonda `regwalk` registró 21 llamadas a
`0x14158f420` con las 7 regulaciones de grupos de EURO (`41, 1065, 2089, 3113, 4137,
5161, 6185`), todas desde el llamador `0x13ac37e`. La conclusión anterior ("nunca en Copa")
era falsa en este estado: la registración de la cabecera sí usa ese camino.

Cadena del llamador (`0x13ac310`):

```
0x13ac32b  call 0x1349d00      ; competición por id
0x13ac339  call 0x134a920      ; dato de la competición
0x13ac362  call 0x140227930    ; inserta en un contenedor
0x13ac379  call 0x158f420      ; regwalk(id, flag=1, 0)
```

Y el array del modo se llena desde un hilo cargador (`0x140403f20` -> `0x1414b7870`,
máquina de estados por `[obj+0x30]`), capturado con un watchpoint de hardware sobre el
contador: la reconstrucción del bloque es una carga de imagen, no un bucle del menú.

Estado tras seleccionar EURO: `reg_count = 8`, cabecera con `cid 33` y 8 tablas.
Estado tras seleccionar Copa Acre: `reg_count = 0`, cabecera sentinela.

## 7. Siguiente experimento

`fl26cup.regwalk.dll`: en el decide, tras encender el bit, llama a `0x158f420` con las filas
no-eliminatorias de nuestra copa (una vez por cid) y registra el resultado:
`arm: regwalk id=2750 cid=3035 -> N`. Si la cabecera acaba con `cid 3035`, el hub tiene
temporada aunque la copia del bloque falle.

## 8. Mapa de casos del switch (medido)

Tabla de bytes en `0x15192dc` (índice cid-2) y de desplazamientos en `0x15192b8`:

| destino | copas |
|---|---|
| `0x1518df7` | OFC |
| `0x1518e9f` | Mundial |
| `0x1518eef` | EURO |
| `0x1518f3f` | Asian Cup |
| `0x1518f8f` | AFCON |
| `0x1518fdf` | Copa América |
| `0x151902f` | Libertadores |
| `0x15190f6` | UCL, UEL, ACL, cid 4 (compartido, genérico) |
| `0x1519264` | defecto: 6,7,9..26,28..32 (no hace nada) |

Los casos leen las entradas del propio bloque (`[r15+0xd0bcec]`), las formatean con
`0x140fc7ed0` e insertan en el contenedor de la temporada (`0x140aee6e0`).

## 9. El recuento del bloque (0x14bc0a0)

Escribe cuatro contadores de una pasada: `+0xd0bce8`, `+0xd0bcec`, `+0xd0bcf0` y
`+0xd0bcf4` (el de regulaciones). Recorre las tablas internas del bloque: una de stride
`0x690`, otra de `0x258` (1300 iteraciones) y la de regulaciones, estructurada como
50 grupos × 6 huecos de `0x314` (300 huecos). Para Copa Acre escribió 0 en los cuatro;
los offsets están parcheados en runtime por el set (por eso no se ven en el estático).

## 10. Instalación de la imagen del bloque (0x14b6cf0)

Copia `[obj+0x80]` → `[obj+0x48]` (el bloque) en pasos de `0x80` bytes, `0x30ee0`
iteraciones (~24 MB) más un resto de `0x68`. Tras copiar libera el origen (`[obj+0x80]=0`).
Es la instalación de una imagen completa en el bloque, no un filtro por copa.

`fl26cup.copy.dll` añade un hook a esa función que registra por cada instalación:
`copy: obj=... src=... dst=... id=... cid=... kind=...` (identidad del primer registro).
Así se distingue la imagen completa del mundo de una imagen de una sola copa.

Medido en la sesión del 2026-12-07 (build copy2): solo hubo **una** instalación, la del
mundo completo (`src=0x7FF3FF440010 dst=bloque id=25790 cid=0 kind=0`), entre la
selección de Copa Acre y la de EURO. O sea: el recorte a las 8 filas de EURO no pasa por
ese copiador.

## 11. El registro por fila (REGONE, 0x13ac170)

`REGONE(obj, id)` busca la fila en el bloque por id (`0x1414bc860`), **exige el bit 8 de
+0x304**, clasifica por tipo (1, 2, 3, 4, 5, 6) y, si pasa, llama a `0x158f420(id, 1, 0)`
que la registra en la temporada. El bucle que lo alimenta recorre todas las filas del
bloque (`[r14+0xd0bcf4]`) y guarda los ids en un vector antes de llamarlas.

Por eso el arreglo correcto no es encender el bit en el decide (el bloque se reinstala
después y lo pisa), sino enganchar `REGONE` y encenderlo justo antes de su comprobación.
`fl26cup.regone.dll` hace eso solo para las filas de la copa confirmada por el usuario.
El log lleva ahora marca monotónica `[ms]` en cada línea para separar sesiones.

## 12. El pool de equipos no discrimina

Con las sondas encadenadas detrás de los detours de fl26swiss (`rk_install`), el pool
`0x14d62c0`/`0x14d6290` se midió con Copa Acre y con EURO en la misma sesión: el mismo
objeto responde **0 para todos los tipos** (7, 10-14, 16-18, 28, 34-121...). No es la
fuente de los equipos de la copa; queda descartado como discriminador.

## 13. El cierre del juego es un crash reproducible

Tres volcados el 2026-12-07 (15:22, 16:02, 17:07) con la **misma pila**:

```
0x1315cc0  mov edx, dword ptr [rax]      ; AV: rax basura
  <- 0x13155df  (función de registro de copas)
  <- fl26swiss (marco intermedio)
  <- 0x1300b47, 0x13071e6, thread_start
```

- `r14` apunta a un objeto del mismo arena que el bloque; `[r14]` es el vector corrupto.
- `r14 = [rbp+0x48]` dentro de la función llamada desde `0x13155da`: es un vector local
  del llamador que llega sin inicializar o corrupto.
- No hay eventos de crash de otro tipo en el registro de Windows: es este AV, no un cierre
  aleatorio.
- Volcados en `%LOCALAPPDATA%\CrashDumps\FL_2027.exe.*.dmp`.

## 14. Estado al cambiar de enfoque

Hecho y probado: gate de fase parcheado (`phase=2750`), bit 8 encendido en el decide,
remapeo del switch instalado, sondas de REGONE y del copiador del bloque, mapa completo
del flujo y del switch.

Pendiente: el paso que genera los datos de temporada de una copa arbitraria (es el que
deja el bloque a 0) y el crash del punto 13.


