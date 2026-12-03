# FL27 - clubes duplicados ocultos (2026-12-03)

Los 25 pares de competiciones que dejó la revisión del 2026-12-02: los dos lados
tienen los mismos nombres de club y los dos cids están por debajo de 256. Un lado
tiene línea `league` en el mundo (el que ven los menús) y el otro no tiene ninguna,
así que sus clubes existen en las tablas pero ninguna liga los muestra.

- Pares: 25. Clubes por lado: 344. **Clubes ocultos: 313** (los otros 31 comparten id con el lado visible: el mismo equipo en las dos competiciones).
- Los clubes del lado oculto aparecen además en **65 filas de 29 competiciones** de fuera del par (copas, continentales): la liga y la copa usan copias distintas del mismo club.
- Por qué están ocultos: la competición oculta no tiene línea `league` en el mundo, así que no tiene slot ni fila en Select Team; sus clubes siguen en `Team.bin`, con sus plantillas y sus tácticas, y otras competiciones los apuntan, pero ninguna liga los enseña.

## 1. division — cid 93 (visible, 12 clubes) / cid 251 (oculta, 12 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| AB | 73946 | 78226 |
| Aalborg Boldspilklub | 73947 | 78227 |
| Aarhus Fremad | 73948 | 78228 |
| Esbjerg fB | 73949 | 78229 |
| Fodbold Club Fredericia | 71689 | 71689 |
| Herfølge Boldklub Køge | 73950 | 78230 |
| Hillerød Fodbold | 73951 | 78231 |
| Hobro Idræts Klub | 73952 | 78232 |
| Hvidovre Idrætsforening | 73953 | 78233 |
| Kolding Idrætsforening | 73954 | 78234 |
| Vejle Boldklub | 71690 | 71690 |
| Vendsyssel FF | 73955 | 78235 |

## 2. division — cid 94 (visible, 12 clubes) / cid 250 (oculta, 12 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Boldklubben af 1893 | 73956 | 78236 |
| Brabrand Idrætsforening | 73957 | 78237 |
| FA 2000 | 73958 | 78238 |
| Football Club Roskilde | 73959 | 78239 |
| Fremad Amager | 73960 | 78240 |
| Hellerup Idræts Klub | 73961 | 78241 |
| Middelfart Boldklub | 73962 | 78242 |
| Nykøbing Football Club | 73963 | 78243 |
| Næstved Boldklub | 73964 | 78244 |
| Skive Idræts Klub | 73965 | 78245 |
| Thisted Fodbold Club | 73966 | 78246 |
| Vejlby Skovbakken Aarhus | 73967 | 78247 |

## Cymru Premier — cid 110 (visible, 16 clubes) / cid 237 (oculta, 16 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Airbus UK Broughton | 75040 | 79299 |
| Ammanford | 75038 | 79297 |
| Barry Town United | 75026 | 79285 |
| Briton Ferry Llansawel | 75027 | 79286 |
| Caernarfon Town | 75028 | 79287 |
| Cambrian United | 75039 | 79298 |
| Cardiff Met University | 75029 | 79288 |
| Colwyn Bay | 75030 | 79289 |
| Connah's Quay Nomads | 75031 | 79290 |
| Flint Town United | 75032 | 79291 |
| Haverfordwest County | 75033 | 79292 |
| Holywell Town | 75034 | 79293 |
| Llandudno | 75035 | 79294 |
| Penybont | 75036 | 79295 |
| The New Saints | 75037 | 79296 |
| Trefelin Boys and Girls Club | 75041 | 79300 |

## Cypriot First Division — cid 88 (visible, 14 clubes) / cid 253 (oculta, 14 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| AE Kition Larnakas | 73905 | 78185 |
| AE Limassol | 73906 | 78186 |
| ALS Omonoia 29 M | 73907 | 78187 |
| APOEL Nicosia | 71688 | 71688 |
| Anorthosis Famagusta | 73908 | 78188 |
| Apollon Limassol | 73909 | 78189 |
| Aris Limassol | 73910 | 78190 |
| EN Ypsona | 73911 | 78191 |
| Karmiotissa | 73912 | 78192 |
| Nea Salamis Famagusta | 73913 | 78193 |
| Olympiakos Nicosia | 73914 | 78194 |
| Omonia Nicosia | 2185 | 2185 |
| Omonoia Aradippou | 73915 | 78195 |
| Pafos FC | 9001 | 9001 |

## Czech First League — cid 89 (visible, 16 clubes) / cid 252 (oculta, 16 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| AC Sparta Prague | 175 | 175 |
| Artis Brno | 73916 | 78196 |
| Baník Ostrava | 73917 | 78197 |
| Bohemians 1905 | 73918 | 78198 |
| Hradec Kralové | 73919 | 78199 |
| Jablonec | 73920 | 78200 |
| Mladá Boleslav | 73921 | 78201 |
| Pardubice | 73922 | 78202 |
| Sigma Olomouc | 73923 | 78203 |
| Slavia Prague | 5189 | 5189 |
| Slovan Liberec | 73924 | 78204 |
| Slovácko | 73925 | 78205 |
| Teplice | 73926 | 78206 |
| Viktoria Plzeň | 73927 | 78207 |
| Zbrojovka Brno | 73928 | 78208 |
| Zlín | 73929 | 78209 |

## Egyptian Premier League — cid 59 (visible, 20 clubes) / cid 180 (oculta, 20 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Abu Qir Fertilizers Club | 72792 | 77098 |
| Al-Ittihad Alexandria | 72793 | 77099 |
| Al-Masry Sporting Club | 72794 | 77100 |
| Arab Contractors | 72795 | 77101 |
| Assiut Petroleum | 72809 | 77115 |
| Ceramica Cleopatra | 72796 | 77102 |
| ENPPI Club | 72797 | 77103 |
| El Ahly Cairo | 9029 | 9029 |
| El Gouna Football Club | 72798 | 77104 |
| El Qanah | 72799 | 77105 |
| Ghazl El-Mahalla | 72800 | 77106 |
| Modern Sport | 72801 | 77107 |
| National Bank of Egypt | 72810 | 77116 |
| Petrojet Football Club | 72802 | 77108 |
| Pyramids Football Club | 72803 | 77109 |
| Smouha Sporting Club | 72804 | 77110 |
| Tala'ea Al-Gaish | 72805 | 77111 |
| Wadi Degla Football Club | 72806 | 77112 |
| ZED Football Club | 72807 | 77113 |
| Zamalek Sporting Club | 72808 | 77114 |

## Kuwaiti Premier League — cid 26 (visible, 12 clubes) / cid 150 (oculta, 12 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Al Kuwait SC | 69707 | 69707 |
| Al-Arabi Sporting Club | 72472 | 76778 |
| Al-Jahra Sporting Club | 72473 | 76779 |
| Al-Naser Sporting Club | 72474 | 76780 |
| Al-Qadsia Sporting Club | 72475 | 76781 |
| Al-Sahel Sporting Club | 72476 | 76782 |
| Al-Salmiya Sporting Club | 72477 | 76783 |
| Al-Shabab Sporting Club | 72478 | 76784 |
| Al-Tadamun Sporting Club | 72481 | 76787 |
| Fahaheel | 72479 | 76785 |
| Kazma Sporting Club | 72480 | 76786 |
| Sulaibikhat | 72482 | 76788 |

## Lebanese Premier League — cid 38 (visible, 12 clubes) / cid 152 (oculta, 12 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Al-Ahed Football Club | 72499 | 76805 |
| Al-Ansar Football Club | 72500 | 76806 |
| Al-Riyadi Al-Aabbasiah | 72501 | 76807 |
| Chabab Ghazieh | 72502 | 76808 |
| Club Sportif La Sagesse | 72503 | 76809 |
| Ikhaa Ahli | 72504 | 76810 |
| Jwaya Club | 72505 | 76811 |
| Nejmeh Sporting Club | 72506 | 76812 |
| Safa Sporting Club | 72507 | 76813 |
| Shabab Sahel | 72508 | 76814 |
| Tadamoun | 72509 | 76815 |
| Tripoli Sporting Club | 72510 | 76816 |

## Liga 2 România — cid 105 (visible, 22 clubes) / cid 243 (oculta, 22 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| ACS FC Bacău | 74720 | 78979 |
| ACSF Oradea | 74721 | 78980 |
| ACSM Reşiţa | 74722 | 78981 |
| AFC ASA Tg-Mureş | 74723 | 78982 |
| AFC Chindia Târgovişte | 74724 | 78983 |
| AFC Metalul Buzău | 74725 | 78984 |
| AFC Unirea 04 Slobozia | 74726 | 78985 |
| CS Afumaţi | 74727 | 78986 |
| CS Concordia Chiajna | 74728 | 78987 |
| CS Dinamo Bucureşti | 74729 | 78988 |
| CS Gloria Bistriţa | 74730 | 78989 |
| CSC 1599 Şelimbăr | 74731 | 78990 |
| CSC Dumbrăviţa | 74732 | 78991 |
| CSL Ştefăneştii de Jos | 74733 | 78992 |
| CSM Olimpia Satu Mare | 74734 | 78993 |
| CSM Slatina | 74735 | 78994 |
| Cetatea Suceava | 74736 | 78995 |
| FC Metaloglobus | 74737 | 78996 |
| Politehnica Timişoara | 74738 | 78997 |
| SC Popeşti-Leordeni | 74739 | 78998 |
| SCM Râmnicu Vâlcea | 74740 | 78999 |
| Steaua Bucureşti | 74741 | 79000 |

## Liga de Expansión MX — cid 81 (visible, 16 clubes) / cid 213 (oculta, 16 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Alacranes de Durango | 73255 | 77561 |
| Alebrijes de Oaxaca | 73256 | 77562 |
| CD Cruz Azul Hidalgo | 73257 | 77563 |
| CD Tapatío | 73258 | 77564 |
| CDS Tampico Madero | 73259 | 77565 |
| Cancún Fútbol Club | 73260 | 77566 |
| Club Atlético La Paz | 73261 | 77567 |
| Club Atlético Morelia | 73262 | 77568 |
| Correcaminos de la UAT | 73263 | 77569 |
| Coyotes de Tlaxcala FC | 73264 | 77570 |
| Dorados de Sinaloa | 73265 | 77571 |
| Mineros de Zacatecas | 73266 | 77572 |
| Piratas FC | 73267 | 77573 |
| Tepatitlán Fútbol Club | 73268 | 77574 |
| UdeG | 73269 | 77575 |
| Venados Fútbol Club | 73270 | 77576 |

## Liga FPD — cid 60 (visible, 10 clubes) / cid 204 (oculta, 10 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| AD San Carlos | 73154 | 77460 |
| ADM Pérez Zeledón | 73155 | 77461 |
| Alajuelense | 73156 | 77462 |
| CS Cartaginés | 73157 | 77463 |
| CS Herediano | 73158 | 77464 |
| Club Deportivo Saprissa | 73159 | 77465 |
| Escorpiones de Belén FC | 73160 | 77466 |
| Inter de San Carlos | 73161 | 77467 |
| Puntarenas FC | 73162 | 77468 |
| Sporting FC (CRC) | 73163 | 77469 |

## Liga MX — cid 80 (visible, 18 clubes) / cid 212 (oculta, 18 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| CD Atlas | 73241 | 77547 |
| CD Guadalajara | 73242 | 77548 |
| CD Necaxa | 73243 | 77549 |
| CD Santos Laguna | 73244 | 77550 |
| CF Atlante | 73245 | 77551 |
| CF Monterrey | 1778 | 1778 |
| CF Puebla de la Franja | 73246 | 77552 |
| Club América | 1264 | 1264 |
| Club Atlético San Luis | 73247 | 77553 |
| Club León | 73248 | 77554 |
| Cruz Azul | 1265 | 1265 |
| Deportivo Toluca | 73249 | 77555 |
| Fútbol Club Juárez | 73250 | 77556 |
| Pachuca CF | 73251 | 77557 |
| Pumas de la UNAM | 73252 | 77558 |
| Querétaro FC | 73253 | 77559 |
| Tigres UANL | 1782 | 1782 |
| Tijuana | 73254 | 77560 |

## Liga Nacional de Guatemala — cid 62 (visible, 12 clubes) / cid 208 (oculta, 12 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Antigua GFC | 73187 | 77493 |
| Aurora FC | 73188 | 77494 |
| CD Guastatoya | 73189 | 77495 |
| CD Malacateco | 73190 | 77496 |
| CD Marquense | 73191 | 77497 |
| CSD Cobán Imperial | 73192 | 77498 |
| CSD Comunicaciones | 73193 | 77499 |
| CSD Municipal Guatemala | 73194 | 77500 |
| CSD Suchitepéquez | 73195 | 77501 |
| CSD Xelajú MC | 73196 | 77502 |
| Deportivo Mixco | 73197 | 77503 |
| Deportivo San Pedro | 73198 | 77504 |

## Liga Nacional de Honduras — cid 63 (visible, 10 clubes) / cid 209 (oculta, 10 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Atlético Independiente | 73199 | 77505 |
| CD Choloma | 73200 | 77506 |
| CD Marathón | 73201 | 77507 |
| CD Real España | 73202 | 77508 |
| FC Motagua | 73203 | 77509 |
| Genesis Policía Nacional | 73204 | 77510 |
| Juticalpa FC | 73205 | 77511 |
| Lobos UPNFM FC | 73206 | 77512 |
| Olancho FC | 73207 | 77513 |
| Platense FC | 73208 | 77514 |

## Liga Primera de Nicaragua — cid 83 (visible, 10 clubes) / cid 214 (oculta, 10 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| ART Municipal Jalapa | 73271 | 77577 |
| CD Walter Ferretti | 73272 | 77578 |
| Club Sport Sébaco | 73273 | 77579 |
| Diriangén FC | 73274 | 77580 |
| Managua FC | 73275 | 77581 |
| Matagalpa FC | 73276 | 77582 |
| Rancho Santana FC | 73277 | 77583 |
| Real Estelí FC | 73278 | 77584 |
| San Marcos FC | 73279 | 77585 |
| UNAN Managua FC | 73280 | 77586 |

## Liga Puerto Rico — cid 50 (visible, 10 clubes) / cid 238 (oculta, 10 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Academia Quintana FC | 76101 | 76101 |
| Caguas Sporting FC | 76102 | 76102 |
| DS Edusoccer | 76103 | 76103 |
| EF Taurinos de Cayey | 76104 | 76104 |
| FC Mayagüez | 76105 | 76105 |
| Guayama FC | 76106 | 76106 |
| Guaynabo Gol Soccer Club | 75365 | 79608 |
| Ponce FC | 76107 | 76107 |
| Puerto Rico Surf Soccer Club | 76108 | 76108 |
| San Juan Fútbol Club | 76109 | 76109 |

## Ligat ha'Al — cid 96 (visible, 14 clubes) / cid 248 (oculta, 14 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Beitar Jerusalem | 74347 | 78627 |
| Bnei Sakhnin | 74348 | 78628 |
| Hapoel Be'er-Sheva | 74349 | 78629 |
| Hapoel Haifa | 74350 | 78630 |
| Hapoel Jerusalem | 74351 | 78631 |
| Hapoel Petach-Tikva | 74352 | 78632 |
| Hapoel Ramat-Gan | 74353 | 78633 |
| Hapoel Tel-Aviv | 74354 | 78634 |
| Ironi Tiberias | 74355 | 78635 |
| Kiryat-Shmona | 74356 | 78636 |
| Maccabi Haifa | 74357 | 78637 |
| Maccabi Netanya | 74358 | 78638 |
| Maccabi Petach-Tikva | 74359 | 78639 |
| Maccabi Tel-Aviv | 74360 | 78640 |

## Maltese Premier League — cid 98 (visible, 12 clubes) / cid 247 (oculta, 12 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Balzan FC | 74493 | 78773 |
| Birkirkara FC | 74494 | 78774 |
| Birżebbuġa | 74495 | 78775 |
| Floriana FC | 74496 | 78776 |
| Gżira United FC | 74497 | 78777 |
| Hibernians FC | 74498 | 78778 |
| Marsaxlokk FC | 74499 | 78779 |
| Mosta FC | 74500 | 78780 |
| Sliema Wanderers FC | 74501 | 78781 |
| Valletta FC | 74502 | 78782 |
| Ħamrun Spartans FC | 74503 | 78783 |
| Żabbar St. Patrick FC | 74504 | 78784 |

## NIFL Premiership — cid 99 (visible, 12 clubes) / cid 246 (oculta, 12 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Ballymena United | 74582 | 78841 |
| Bangor | 74583 | 78842 |
| Carrick Rangers | 74584 | 78843 |
| Cliftonville | 74585 | 78844 |
| Coleraine | 74586 | 78845 |
| Crusaders | 74587 | 78846 |
| Dungannon Swifts | 74588 | 78847 |
| Glentoran | 74589 | 78848 |
| Larne | 74590 | 78849 |
| Limavady United | 74591 | 78850 |
| Linfield | 74592 | 78851 |
| Portadown | 74593 | 78852 |

## Niké liga — cid 108 (visible, 12 clubes) / cid 240 (oculta, 12 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| AS Trenčín | 74821 | 79080 |
| Banská Bystrica | 74822 | 79081 |
| DAC Dunajská Streda | 74823 | 79082 |
| FC Košice | 74824 | 79083 |
| FC Spartak Trnava | 74825 | 79084 |
| FK Železiarne Podbrezová | 74826 | 79085 |
| KFC Komárno | 74827 | 79086 |
| MFK Ružomberok | 74828 | 79087 |
| MFK Skalica | 74829 | 79088 |
| MFK Zemplín Michalovce | 74830 | 79089 |
| MŠK Žilina | 74831 | 79090 |
| Slovan Bratislava | 4344 | 4344 |

## Parva Liga — cid 87 (visible, 14 clubes) / cid 254 (oculta, 14 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| Arda 1924 Kardzhali | 73835 | 78115 |
| Botev Plovdiv | 73836 | 78116 |
| Botev Vratsa | 73837 | 78117 |
| CSKA 1948 Sofia | 73838 | 78118 |
| CSKA Sofia | 73839 | 78119 |
| Cherno More Varna | 73840 | 78120 |
| Dunav Ruse | 73841 | 78121 |
| Levski Sofia | 73842 | 78122 |
| Lokomotiv 1929 Sofia | 73843 | 78123 |
| Lokomotiv Plovdiv | 73844 | 78124 |
| Ludogorets Razgrad | 4355 | 4355 |
| Septemvri Sofia | 73845 | 78125 |
| Slavia Sofia | 73846 | 78126 |
| Spartak 1918 Varna | 73847 | 78127 |

## Prva liga Srbije — cid 107 (visible, 16 clubes) / cid 241 (oculta, 16 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| FK Bor 1919 | 74805 | 79064 |
| FK Borac 1926 Čačak | 74806 | 79065 |
| FK Javor Matis Ivanjica | 74807 | 79066 |
| FK Jedinstvo Ub | 74808 | 79067 |
| FK Loznica | 74809 | 79068 |
| FK Napredak Kruševac | 74810 | 79069 |
| FK Proleter 023 Zrenjanin | 74811 | 79070 |
| FK Smederevo 1924 | 74812 | 79071 |
| FK TSC Bačka Topola | 74813 | 79072 |
| FK Teleoptik Zemun | 74814 | 79073 |
| FK Voždovac Beograd | 74815 | 79074 |
| GFK Dubočica Leskovac | 74816 | 79075 |
| Metalac | 74817 | 79076 |
| OFK Vršac | 74818 | 79077 |
| RFK Grafičar Beograd | 74819 | 79078 |
| Spartak | 74820 | 79079 |

## SuperLiga României — cid 104 (visible, 16 clubes) / cid 244 (oculta, 16 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| ACS Petrolul 52 | 74706 | 78965 |
| AFC Botoşani | 74707 | 78966 |
| AFC UTA Arad | 74708 | 78967 |
| AS FC Universitatea Cluj | 74709 | 78968 |
| Campionii FC Argeş | 74710 | 78969 |
| Corvinul Hunedoara | 74711 | 78970 |
| Dinamo 1948 SA | 74712 | 78971 |
| FC CFR 1907 Cluj | 71721 | 71721 |
| FC Voluntari | 74713 | 78972 |
| FCSB | 1216 | 1216 |
| FCV Farul Constanţa | 74714 | 78973 |
| FK Csikszereda | 74715 | 78974 |
| Fotbal Club Rapid | 74716 | 78975 |
| Oţelul Galaţi | 74717 | 78976 |
| Sepsi OSK | 74718 | 78977 |
| U Craiova 1948 CS | 74719 | 78978 |

## SuperLiga Srbije — cid 106 (visible, 14 clubes) / cid 242 (oculta, 14 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| FK Crvena Zvezda | 1223 | 1223 |
| FK IMT Novi Beograd | 74793 | 79052 |
| FK Mačva Šabac | 74794 | 79053 |
| FK Mladost Lučani | 74795 | 79054 |
| FK Novi Pazar | 74796 | 79055 |
| FK Partizan | 272 | 272 |
| FK Radnik Surdulica | 74797 | 79056 |
| FK Radnički Niš | 74798 | 79057 |
| FK Vojvodina Novi Sad | 74799 | 79058 |
| FK Zemun | 74800 | 79059 |
| FK Čukarički Beograd | 74801 | 79060 |
| FK Železničar Pančevo | 74802 | 79061 |
| OFK Beograd | 74803 | 79062 |
| Radnički 1923 | 74804 | 79063 |

## Swiss Super League — cid 109 (visible, 12 clubes) / cid 239 (oculta, 12 clubes)

| Club oculto | id oculto | id visible |
|---|---|---|
| BSC Young Boys | 1950 | 1950 |
| FC Basel 1893 | 1706 | 1706 |
| FC Lausanne-Sport | 74924 | 79183 |
| FC Lugano | 4965 | 4965 |
| FC Luzern | 74925 | 79184 |
| FC Sion | 74926 | 79185 |
| FC St. Gallen 1879 | 74927 | 79186 |
| FC Thun Berner Oberland | 74928 | 79187 |
| FC Vaduz | 74929 | 79188 |
| FC Zürich | 74930 | 79189 |
| Grasshopper Club Zürich | 74931 | 79190 |
| Servette FC | 74932 | 79191 |

