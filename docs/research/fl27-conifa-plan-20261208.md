# FL27 — Plan CONIFA / No-FIFA: inventario, carpetas por continente y creación

Fecha: 2026-12-08. Estado: PLAN (no ejecutado). El build del mundo completo (1.108 ligas)
sigue corriendo; esta fase se aplica DESPUÉS, sobre el mundo ya construido, sin rehacerlo.

## 0. Lo que ya existe (no hay que reinventarlo)

- tools/national_extra.py: crea selecciones (grupo 7 No-FIFA, 8 CONIFA, 9 Regionales,
  10 Sub, 6 Oceania, 11 Clubes No-FIFA). Cada equipo: fila clonada de una seleccion FIFA
  plantilla, bandera por fid (>255, sin fila en Country.bin: 315 filas), plantilla de 26
  (3 porteros), region 222, conffgroups grupo->carpeta (401..406).
- tools/flatten_nofifa_conifa.py: aplana los grupos 7/8 (una fila por seleccion,
  competicion de 1 equipo, region 222, slots desde 362).
- tools/sub_confederations.py: patron de carpetas del grupo Sub (10): menu-pais por
  confederacion (370..375 en confnames) + carpetas confsub/confsubnames (400..423);
  la confederacion sale del campo +5 de Country.bin (2 UEFA, 3 AFC, 4 CONMEBOL, 5 CAF,
  6 CONCACAF, 7 OFC). Nada cambia en las tablas.
- Regla de plantillas: club nuevo = 30 jugadores; seleccion = 26 (lbplayers SQUAD=30,
  NATIONAL_MAX=26; leaguebuilder SQUAD_FIT=30). Commit 53a06ae.

## 1. Inventario en el mundo estable (_FL26SouthAmerica, 1.806 lineas)

Metodo: confnames (424 entradas, fid max. 467), equipos nacionales de Team.bin
(1.269 nombres: FIFA + Sub + extra), lista NATIONS de national_extra.py (47).
Cruce con la lista pedida (38 actuales + 51 anteriores = 89) normalizando tildes/alias.

### Actuales: 21 presentes / 17 ausentes
Presentes: Abjasia (Europa), Cameria/Chameria, Canton del Tesino, Chipre del Norte,
Cornualles, Dos Sicilias, Ellan Vannin, Gozo, Groenlandia, Sapmi (Laponia), Occitania,
Padania, Sicilia (= Pais Siculo, un solo equipo), Raetia (Recia, en confnames),
Karpatalja (Rutenia Subcarpatica), Kurdistan, Tamil Eelam, Tibet, Cascadia, Hawái,
Papua Occidental.
Ausentes: Agro Pontino FA, Cumann Sacair Gaeilge, Rouet-Provenza (Europa);
Cachemira, Girl Power FA, Hmong, Khalistan FA, Iniciativa de futbol para refugiados
palestinos, Panjab, Rojava, Turquestan Oriental (Asia); Cabilia, Ni-Wakati Sports FC
(Africa); Consejo de Deportes Indigenas de Alberta, SNBM (Norteamerica);
Aimara, Sao Paulo (Sudamerica). Oceania actual: completo (2/2).

### Anteriores: 30 reales presentes / 20 ausentes (+ duplicados)
Presentes: Alta Hungria (Felvidek), Armenia Occidental, Artsaj (Artsakh), Cerdeña,
CRIMEA (fid 319), Délvidék, Donetsk, Franconia, Heligoland, Islas Chagos,
Islas Ryukyu, Kiribati, Lugansk, Mapuche, Matabelelandia, Monaco, Condado de Niza,
Osetia del Sur, Jersey (Parroquias de Jersey), Romani (Pueblo Gitano), Quebec,
Isla de Elba, Rapa Nui, Sahara Occidental, Skåneland, Transnistria, Tuvalu,
Yorkshire, Zanzibar (fid 306), Sicilia (duplicado de Pais Siculo: mismo equipo).
Ausentes: Barotselandia, Barawe, Biafra, Carnia, Coreanos en Japon,
Comunidad Armenia Argentina, Darfur, Karen, Katanga, Lazistan, Mariya, Maule Sur,
Pakistan All Stars, Pueblo Arameo, Pueblo guna, Pueblo Lezguino, Pueblo Rohinya,
Somalilandia, Sotho (el equipo Lesoto FIFA NO es Sotho), Yoruba.
Yoruba NFF = duplicado de Yoruba (sale una sola vez).

### Totales unicos a crear: 37 selecciones
17 actuales + 20 anteriores unicos (Sotho cuenta como ausente; Yoruba NFF es duplicado de Yoruba).
Por continente a crear: Europa 4 (Agro Pontino, Cumann Sacair, Rouet-Provenza, Carnia)
+ Mariya por identificar; Asia 15 (8 actuales + Coreanos, Karen, Lazistan, Pakistannegro,
Arameo, Lezguino, Rohinya); Africa 10 (Cabilia, Ni-Wakati, Barotselandia, Barawe,
Biafra, Darfur, Katanga, Somalilandia, Sotho, Yoruba); Norteamerica 3 (Consejo Alberta,
SNBM, Guna); Sudamerica 4 (Aimara, Sao Paulo, Comunidad Armenia Argentina, Maule Sur);
Oceania 0.

## 2. Clasificacion final por continente (6 carpetas)

Carpeta = continente dentro del grupo 8 CONIFA (como Sub: carpeta por confederacion).
Conteo unico final (presentes + creadas), salvo Mariya/duplicados por resolver:
- Europa: 37 (18 actuales + 19 anteriores unicos; Sicilia = Pais Siculo una vez)
- Asia: 23 (11 + 12)
- Africa: 13 (2 + 11)
- Norteamerica: 5 (3 + 2: Quebec, Guna)
- Sudamerica: 5 (2 + 3: Armenia Argentina, Mapuche, Maule Sur)
- Oceania: 5 (2 + 3: Kiribati, Rapa Nui, Tuvalu)
- Total: 88 nombres en la lista; 87 entidades tras quitar Yoruba NFF duplicado
  (Mariya pendiente de identificar; si es la seleccion Mari de Rusia va a Europa).

## 3. Nivel (fuerza de la plantilla clonada)

La fila y los 26 jugadores se clonan de una seleccion FIFA plantilla: el nivel lo fija
la plantilla elegida por continente y nivel. Propuesta (ranking/actuaciones CONIFA):
- Nivel 1 (plantilla FIFA nivel medio-alto del continente): Abjasia, Chipre del Norte,
  Artsaj, Tamil Eelam, Transnistria, Sapmi, Somalilandia*, Occitania.
- Nivel 2 (plantilla FIFA media): el resto de presentes actuales/anteriores historicas
  (Padania, Dos Sicilias, Ellan Vannin, Crimea, Donetsk, Lugansk, Zanzibar, Sahara
  Occidental, Quebec, Hawái, Papua Occidental, Monaco, Jersey, Chagos...).
- Nivel 3 (plantilla FIFA baja / banda): las 36 nuevas diaspora-comunidad y micro:
  Aimara, Sao Paulo, Hmong, Karen, Rohinya, Arameo, Lezguino, Girl Power FA,
  Iniciativa Palestina, SNBM, Consejo Alberta, Comunidad Armenia Argentina,
  Coreanos en Japon, Pakistan All Stars, Yoruba, Sotho, Barotselandia, Barawe,
  Biafra, Darfur, Katanga, Cabilia, Lazistan, Panjab, Cachemira, Khalistan,
  Rojava, Turquestan Oriental, Carnia, Agro Pontino, Cumann Sacair, Rouet-Provenza,
  Maule Sur, Guna.
*Somalilandia nueva pero con diaspora fuerte: Nivel 1 por plantilla.

## 4. Carpetas (encarpetar como Sub)

1. Verificar ids libres en confnames/confsubnames del mundo construido (max fid 467 en
   el estable; carpetas Sub 400-423 ya usadas por confsub: no reutilizar).
2. Seis carpetas CONIFA (una por continente) con ids libres siguientes, mismo mecanismo
   que sub_confederations.py: menu-pais de continente (fid nuevo) + carpeta confsub.
   El loader (fl26confgroups.dll del PR) muestra CONIFA -> continente -> selecciones.
3. Aplicar con la herramienta existente adaptada: tools/flatten_nofifa_conifa.py
   da una fila por seleccion (region 222); la capa de carpetas se anade encima
   (script nuevo tools/conifa_folders.py clonando el de sub_confederations:
   slot->menu continente + carpeta), sin tocar tablas salvo el world file.
4. Nombres con pais donde aplica el patron ya homologado (Chile en Chile, etc.);
   en CONIFA el nombre visible es el del pueblo/seleccion (ES/EN en confnames).

## 5. Creacion de las 36 ausentes (pipeline, tras el build del mundo completo)

1. Anadir a NATIONS de national_extra.py (grupo 8) con fid nuevo libre (desde el maximo
   usado + 1, verificando colisiones con confnames), nombre ES/EN, continente y nivel
   (plantilla FIFA del continente/nivel en el paso de clonado: hoy clona de una plantilla
   por defecto; extender para elegir plantilla por continente+nivel).
2. Bandera: fase 1 placeholder con los colores reales de cada bandera (franjas, como
   SPANISH_COLORS) via mkcountryflag; fase 2 imagen real (Wikimedia) en sider/flags/.
   CONIFA usa flag_236.png de base en el codigo actual para Europa; para el resto,
   generar por colores o copiar la real a flag_<fid>.png.
3. Post-build sobre el mundo construido (out/world-conmebol-pr): national_extra.apply
   (crea las 36 + recrea las extra que el build desde recipe no trae: Regionales,
   No-FIFA, Sub extra), flatten_nofifa_conifa --apply, sub_confederations --apply,
   conifa_folders --apply. Todo con respaldo del mundo previo en cada paso.
4. Verificacion: conteo de equipos nacionales nuevos con 26 jugadores, cada fid con su
   bandera e_<fid>_r.png, Select Team: CONIFA -> 6 continentes -> selecciones visibles;
   un partido amistoso de prueba por continente.

## 6. Dudas a resolver antes de crear (no bloquean el plan)

- Mariya: identificar (¿Mari El, Rusia -> Europa? ¿otro pueblo?). No crear hasta saber.
- Ni-Wakati Sports FC: en la lista como seleccion africana, pero el nombre suena a club
  (Kenia). Verificar si es seleccion CONIFA o club No-FIFA (grupo 11).
- Sao Paulo: seleccion estatal de Brasil (existe como seleccion CONIFA invitada).
- Cumann Sacair Gaeilge: equipo de los Travellers irlandeses (Irish Travellers).
- Girl Power FA e Iniciativa de futbol para refugiados palestinos: equipos de refugiados
  en/con Palestina; tratar como seleccion Asia Nivel 3.
- SNBM: seleccion de la nacion Saugeen? Verificar nombre completo (SNBM = Southern Nations...).
- Artsaj/Osetia del Sur/Lazistan/Armenia Occidental: continente Asia por geografia;
  si CONIFA los tenia en Europa, mover de carpeta es solo un fid de menu, sin rehacer nada.
- Sotho != Lesoto (FIFA): crear Sotho aparte (sudafricano/lesotense).

## 7. Actualizacion 2026-12-08: dudas resueltas y seccion WUFA

Fuentes: es.wikipedia.org/wiki/ConIFA y es.wikipedia.org/wiki/World_Unity_Football_Alliance
(revisadas 2026-12-08).

- SNBM: Seleccion Nacional de Balompie Mexicano (Mexico, Norteamerica). En juego:
  ES "SNBM (Balompie Mexicano)", EN "SNBM". Se crea (estaba ausente).
- Ni-Wakati Sports FC: seleccion de Africa en la lista CONIFA actual. Se crea (N3).
- Mariya: seleccion ex-miembro en la lista CONIFA (entre Mapuche y Matabelelandia).
  Se crea en Europa (N3), nombre en juego "Mariya"; grafia del pueblo (Mari, Rusia)
  editable sin rehacer el equipo (solo confnames).
- Sahara/Sicilia/Yoruba: sin cambio (Sicilia ya es el equipo del Pais Siculo;
  Yoruba una sola vez).

### WUFA (World Unity Football Alliance), confederacion aparte

19 miembros actuales, hoy inactiva como organizacion. Seccion propia en el menu
(grupo nuevo tras Clubes No-FIFA, carpetas por continente como CONIFA/Sub, region 222).
Un solo registro de equipo por seleccion: los duales CONIFA+WUFA conservan su equipo
y se documentan con etiqueta WUFA; la seccion WUFA muestra los 4 exclusivos y, si el
loader admite doble referencia de slot sin duplicar equipo, los 19 (verificar en ejecucion).

- Europa (3): Parroquias de Jersey*, Surrey (NUEVA), Yorkshire*
- Asia (5): All Black FC Hong Kong (NUEVA), Cachemira*, Karen*, Papua Occidental*, Tamil Eelam*
- Africa (5): Barawe*, Darfur*, Islas Chagos*, Matabelelandia*, Sahara Occidental*
- Norteamerica (2): California (NUEVA), Kuskatan (NUEVA)
- Sudamerica (4): Comunidad Armenia Argentina*, Mapuche*, Rapa Nui*, Sao Paulo*
(* = dual CONIFA+WUFA, ya contado en las 36 de CONIFA: presentes o por crear alli.)

Exclusivas WUFA a crear (4): Surrey (Europa, N3), All Black FC Hong Kong (Asia, N3;
nombre tal cual en juego), California (Norteamerica, N3), Kuskatan (Norteamerica, N3;
diapsora salvadorena).

Total a crear tras el mundo completo: 37 CONIFA + 4 WUFA exclusivas = 41 selecciones.
Seccion WUFA final: 19 (15 duales + 4 nuevas).
