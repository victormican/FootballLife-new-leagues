# Plan del mundo final (2026-12-01)

> **Historical plan.** The current decisions and measured state are in
> [fl27-share-status-20261202.md](fl27-share-status-20261202.md). The numbers below for
> 40-player clubs and Classics 250 are not the installed world: Classics use 30 real players
> per club, 26 per nation, 100 clubs / 102 nations / 50 brands and caps 17,300 / 4,096.

## Objetivo

Dejar el mundo real con:

- **Classics 250**: 100 clubes + 100 países + 50 marcas (54 clubes y 11 marcas nativos; 185 nuevos).
- **40 jugadores** en todos los clubes de todas las ligas actuales.
- **26 jugadores** en selecciones FIFA y en Classics Nations.
- **50 ligas × 20 × 40** solo como **capacidad reservada**; no se construyen.
- Set de capacidad **17.300 / 3.922.257** (17 mod 32) con teamwide15.

## Estado de partida

- Mundo real _FL26SouthAmerica: 16.051 equipos (14.890 clubes + 1.161 selecciones), 3.598.840 jugadores, 450.997 asignaciones.
- fl26caps real: teams=16100, coaches=18000, regulations=2600, players=3639985.
- Set 17.300 / 3.922.257 generado en sider/; no instalado.
- Test en _FL26TeamwideTest; no activo.
- Classics 3 niveles: nl-feeder/out/NewLife-1.5b10-Classics-3Levels.zip (207 equipos, 6.210 jugadores; se amplía a 250/8.600).

## Números

| Concepto | Equipos | Jugadores | Asignaciones |
|---|---:|---:|---:|
| Actuales (clubes a 40) | 14.890 | 595.600 | 625.786 |
| Classics Clubes (100 × 40) | 100 | 4.000 | 4.000 |
| Classics Países (100 × 26) | 100 | 2.600 | 2.600 |
| Marcas (50 × 40) | 50 | 2.000 | 2.000 |
| **Total construido** | **16.236** | **3.782.229** | **634.386** |
| Capacidad futura 50 ligas | 1.000 | 40.000 | 40.000 |
| **Capacidad** | **17.236 de 17.300** | **3.822.229 de 3.922.257** | **674.386** |

- Free para las 50 ligas: 1.064 equipos (1.000 + 64), 140.028 jugadores (40.000 + 100.028), 40.000 asignaciones.
- 16.236 < 16.380: **el mundo construido no necesita el 15 bits**; lo necesita la capacidad de las 50 ligas (17.236 > 16.380).
- Plantilla máxima 40 confirmada (changelog-0.2.4: "40 at most").
- Selecciones y clubes comparten jugador: PlayerAssignment.bin tiene una fila por jugador y equipo.

## Fases

### 0. Línea base
- Backup del mundo real, sider.ini, fl26caps.lua y modules.
- Commit del set 17.300, del inventario 15 bits y de las herramientas de test.
- No tocar _FL26SouthAmerica hasta que el build de staging pase.

### 1. Clubes a 40 jugadores
- Construir las asignaciones que faltan: 174.789 desde el pool de 3.147.843 sin asignar.
- Respetar orden/dorsal de PlayerAssignment.bin (16 bytes; +0x0c).
- Total 634.386 asignaciones; comprobar el cap del array y el máximo de plantilla 40.
- Verificar: cada club con 40, cada selección con 26, sin duplicados por equipo.

### 2. Classics 250
- Ampliar el pack a 100 clubes / 100 países / 50 marcas.
- 54 clubes y 11 marcas nativos: reutilizar sus registros; 46 clubes + 100 países + 39 marcas nuevos (185).
- 8.600 jugadores: 4.000 clubes + 2.600 países + 2.000 marcas.
- 3 grupos/competiciones; slot Classic Teams (750 ids; 250 caben).
- Nibble clásico (Team.bin +0x4f = 1) para el slot 5.
- Assets: escudos, kits y banderas de los 185.

### 3. Selecciones FIFA y Classics Nations
- FIFA actuales: 1.161 × 26 = 30.186; comparten jugador **solo con los clubes modernos**.
- Classics Nations: 100 × 26 = 2.600 **propios**; **no se unen ni comparten** con las FIFA ni con los clubes modernos.
- Classics Clubs/Brands: 150 × 40 = 6.000 **propios**.
- La única doble asignación es **FIFA ↔ club moderno**. Los Classics son un mundo aparte.
- Verificar el límite de 26 en FIFA y Classics Nations por separado.

### 4. Módulos del layout 17.300
- fl26caps 17.300/18.000/2.650/3.922.257.
- Regenerar constantes de fl26swiss/fl26join (TODAY_OFF, tabla, contadores).
- Revisar fl26clubs, fl26match, fl26chain, fl26regen y los offsets del bloque.
- Mantener fl26comptab, fl26confgroups, fl26catlist, fl26editlist (estáticos).
- Prueba de carga y Select Team.

### 5. Assets
- Escudos/kits de los 185 nuevos.
- Banderas de las 100 Classics Nations.
- Nada de las 50 ligas (no se construyen).

### 6. Build e instalación
- Construir en staging (world-combined-final), no sobre el mundo activo.
- Tablas: Team/Player/PlayerAssignment/Competition/Regulation/Entry.
- Ids, slots, cids, regs y caps coherentes.
- Instalar en copia; verificar antes de promover.

### 7. Verificación
- Arranque, Select Team, Classics 250, 40 por club, 26 por selección.
- Partido, temporada y guardado/carga.
- Capacidad: 1.000 equipos/40.000 jugadores libres.

### 8. Capacidad futura (no construir)
- 50 ligas × 20 × 40: 1.000 equipos, 40.000 jugadores, 40.000 asignaciones.
- 17.236 > 16.380 → **teamwide 15 bits** para cuando se construyan.
- El mundo actual 16.236 funciona con el handle de 14 bits.

### 9. Documentación
- docs/known-issues.md, docs/research/teamwide15-inventory.md, Obsidian.
- Commits locales; sin push.

## Riesgos

- El **empaquetado** del handle de 15 bits sigue sin localizar; el mundo construido no lo necesita, la capacidad futura sí.
- El array de PlayerAssignment y el máximo de plantilla 40 hay que comprobarlos con 634.386.
- Los módulos dependientes del bloque necesitan las constantes del layout 17.300.
- Los 54 clubes/11 marcas nativos de Classics no deben duplicarse.
- La capacidad de las 50 ligas no se construye; solo se reserva.
