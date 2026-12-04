# FL27 — fuentes de verdad por recurso (2026-12-03)

Inventario reproducible de **ligas, clubes y copas**. CSVs en `docs/research/resource-inventory-20261203/`:

- `<Recurso>_leagues.csv`: `cid,name,clubs,country,slot,tier`
- `<Recurso>_clubs.csv`: `cid,league,team_id,club` (clubes por liga; las copas tienen su propio CSV)
- `<Recurso>_cups.csv`: `kind,name` (`ccup`,`kcup`,`poff`,`qround` o, en Academy, vacío)

Generado por `tools/resource_inventory.py` (script usado). No se modifica ningún mundo ni se fusiona nada.

## Orígenes (fuentes de verdad)

| Recurso | Origen real | Mundo/pack |
|---|---|---|
| **Gigapack Original** | `D:\GigaPack-1.0.zip` | `SiderAddons/livecpk/_FL26Megapack/fl26world.txt` + `common/etc/pesdb/*.bin`; `docs/gigapack.md`. GigaPack by MatoZanato 1.0, FL27. |
| **Gigapack OFC** | `D:\OFCGigapack.zip` | mismo `_FL26Megapack`; variante con Oceanía/OFC añadida; `README` + `fl26worldpack.json`. |
| **Academy** | `D:\Global-Youth-Academy-Expansion-1.1 league pack.fl26pack` | `manifest.json` + `recipe.json` (FL Mod Studio `fl26pack`, autor slightlybored, v1.1). |
| **Argentina** | `D:\Argentina-FL27-world.zip` (+ `D:\Argentina-FL27-modules.zip`) | `SiderAddons/livecpk/_FL26ArgentinaPack/fl26world.txt` + `common/etc/pesdb/*.bin`. |
| **Mundo actual** | `D:\SP Football Life 2027 - pruebas` | `SiderAddons/livecpk/_FL26SouthAmerica`, rama `fl27/share-2026-12`. |

(No se usa `F:\FL27`, ni `_FL26ArgentinaPack.old`, ni `_FL26Classics`, ni `_FL26Megapack` montado a la vez; la fuente de verdad activa es `_FL26SouthAmerica`.)

## Números medidos

| Recurso | Ligas (`league`) | Clubes en ligas | Equipos totales `Team.bin` | Copas | Notas |
|---|---|---|---|---|---|
| **Gigapack Original** | **317** | 4.583 entradas | **5.239** | **149** | `docs/gigapack.md`: 317 leagues + 5.239 clubs. `GigapackOriginal_*`. |
| **Gigapack OFC** | **377** | 5.387 entradas | **6.043** | **149** | original 317 + **60 OFC**; `GigapackOFC_*`. |
| **Academy** | **50** | **852** | 852 recipe | **0** | `manifest.leagues` + `recipe.club_names`; U17/U19; 24 países; sin lista de copas. `Academy_*`. |
| **Argentina** | **89** | 438 entradas | **1.183** | **0** | `Argentina_*`; `_FL26ArgentinaPack`. |
| **Mundo actual** | **1.805** | **11.804** entradas | **15.341** | **192** | `clubs=`==real==0 desajustes; `CurrentWorld_*`. |

## Semántica para fusionar (antes de A/B/C)

- **Clubes = `Team.bin`, no nombres.** Un club es un id; nombre coincidente no basta. 
- **Liga = `league` line + `Competition`/`CompetitionRegulation` + `CompetitionEntry`.** `clubs=N` debe == entradas reales. 
- **Copa = competición referenciada** (`ccup`,`kcup`,`poff`,`qround`,`cupdraw`, `serveslot`, `confsub`, `confsubnames`, `lphase`/`lpre`). Un club de una copa puede pertenecer también a una liga. 
- **Academy** no trae `fl26world.txt`; su verdad es `manifest.json`/`recipe.json`. 
- **No tocar Classics**, ni los 242 del grupo 12, ni los 254 `CLASSIC EXTRA`, ni CHECK 1/7/8. 
- CSVs son de **lectura** para decidir fusionar A/B/C; no son autorización.

## Cruce rápido para la fusión

- **A**: dentro de un mundo, H oculta cid<256 sin `league` + V visible + **mismo set de ids**; revisar referencias antes de borrar. 
- **B**: duplicado entre competiciones ≥256; sobreviviente por regla; no automático si el set de equipos difiere. 
- **C**: mismo nombre+país entre ligas; **caso a caso**; ver `CurrentWorld_clubs.csv` vs `CurrentWorld_clubs.csv`. 

Inventarios: `docs/research/resource-inventory-20261203/*`. 
