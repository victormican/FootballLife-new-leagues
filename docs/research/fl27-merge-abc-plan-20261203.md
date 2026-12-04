# Plan A/B/C — qué se fusionaría (2026-12-03)

## A. Competiciones nativas ocultas duplicadas (mismo conjunto de equipos)

- Fuente actual del mundo `_FL26SouthAmerica`.
- **H oculta** = cid < 256, sin línea `league`. **V visible** = con línea `league`.
- Condición verificada: `set(equipos H) == set(equipos V)`.
- **88 ocultas; 1328 entradas ocultas.**
- **73 ocultas tienen referencias adicionales** en otras líneas (a revisar).

| nombre | H oculta | clubes H | V visible | clubes V | refs extra H |
|---|---|---|---|---|---|
| AFA Senior Male League | 202 | 10 | 822 | 10 | ccup,lpre |
| Azadegan League | 145 | 16 | 532 | 16 | ccup |
| Bahraini Premier League | 131 | 12 | 523 | 12 | — |
| Bangladesh Premier League | 132 | 13 | 524 | 13 | — |
| Botola Pro | 187 | 16 | 807 | 16 | ccup,uefa |
| Botola Pro 2 | 188 | 16 | 808 | 16 | — |
| Botswana Premier League | 175 | 16 | 796 | 16 | — |
| Brasileirão Série C | 222 | 20 | 841 | 20 | ccup,lpre |
| Burkina Faso Premier League | 176 | 16 | 797 | 16 | ccup |
| Canadian Premier League | 203 | 8 | 823 | 8 | lpre |
| Championship Indonesia Group 1 | 143 | 10 | 530 | 10 | ccup |
| China League One | 134 | 16 | 526 | 16 | ccup,poff,uefa |
| DPR Korea Premier Football League | 149 | 11 | 773 | 11 | ccup |
| División Intermedia | 230 | 16 | 848 | 16 | confsub |
| División Profesional | 221 | 16 | 840 | 16 | ccup |
| Egyptian Second Division A | 181 | 20 | 802 | 20 | ccup |
| Elite One | 177 | 14 | 798 | 14 | ccup |
| Ethiopian Premier League | 183 | 18 | 803 | 18 | ccup |
| Ghana Premier League | 184 | 18 | 804 | 18 | — |
| Girabola | 173 | 16 | 795 | 16 | ccup,uefa |
| Hong Kong Premier League | 135 | 11 | 527 | 11 | — |
| Indian Super League | 136 | 14 | 528 | 14 | — |
| Iraq Stars League | 146 | 20 | 770 | 20 | ccup,lpre,poff,uefa |
| J2 League | 147 | 20 | 771 | 20 | ccup,uefa |
| JFF Championship | 211 | 18 | 830 | 18 | ccup,lpre |
| Jamaica Premier League | 210 | 14 | 829 | 14 | ccup,poff |
| Jordanian Pro League | 148 | 10 | 772 | 10 | ccup |
| K League 1 | 159 | 12 | 782 | 12 | ccup |
| K League 2 | 160 | 17 | 783 | 17 | ccup |
| Kenyan Premier League | 185 | 18 | 805 | 18 | — |
| Kyrgyz Premier League | 151 | 16 | 775 | 16 | ccup |
| Libyan Premier League | 186 | 18 | 806 | 18 | — |
| Liga 1 Perú | 232 | 18 | 850 | 18 | lpre,uefa |
| Liga 2 Perú | 233 | 15 | 851 | 15 | uefa |
| Liga AUF Uruguaya | 234 | 16 | 852 | 16 | ccup,uefa |
| Liga Dominicana de Fútbol | 206 | 11 | 825 | 11 | ccup,lpre |
| Liga FUTVE | 236 | 14 | 854 | 14 | uefa |
| Liga Panameña de Fútbol | 215 | 12 | 834 | 12 | ccup,lpre |
| Liga de Elite | 153 | 10 | 777 | 10 | ccup,lpre |
| LigaPro Serie A | 227 | 16 | 845 | 16 | ccup,lpre,uefa |
| LigaPro Serie B | 228 | 12 | 846 | 12 | lpre,uefa |
| Ligue 1 Côte d'Ivoire | 178 | 16 | 799 | 16 | ccup,uefa |
| Ligue 1 Sénégal | 193 | 16 | 813 | 16 | ccup |
| Ligue Professionnelle 1 Algérie | 172 | 16 | 794 | 16 | — |
| Ligue Professionnelle 1 Tunisie | 197 | 16 | 817 | 16 | ccup,lpre |
| Ligue Professionnelle 2 Tunisie | 198 | 16 | 818 | 16 | ccup,lpre |
| Linafoot | 179 | 14 | 800 | 14 | — |
| Malaysia Super League | 154 | 12 | 778 | 12 | ccup |
| Motsepe Foundation Championship | 195 | 16 | 815 | 16 | — |
| Moçambola | 189 | 14 | 809 | 14 | — |
| Myanmar National League | 155 | 12 | 779 | 12 | ccup,poff,uefa |
| Nigeria National League | 191 | 16 | 811 | 16 | — |
| Nigeria Premier Football League | 190 | 20 | 810 | 20 | ccup,uefa |
| Oman Professional League | 156 | 14 | 780 | 14 | ccup |
| Persian Gulf Pro League | 144 | 18 | 531 | 18 | ccup |
| Premier League of Eswatini | 182 | 15 | 874 | 15 | ccup,lpre |
| Primera B Metropolitana | 220 | 22 | 839 | 22 | ccup,kcup,lpre |
| Primera B de Chile | 224 | 16 | 842 | 16 | lpre,uefa |
| Primera B de Colombia | 226 | 16 | 844 | 16 | ccup,lpre,uefa |
| Primera División B de Paraguay | 231 | 17 | 849 | 17 | kcup |
| Primera División de Paraguay | 229 | 12 | 847 | 12 | ccup |
| Primera Nacional Zona A | 218 | 18 | 837 | 18 | ccup,lpre |
| Primera Nacional Zona B | 219 | 18 | 838 | 18 | ccup,lpre |
| Qatar Stars League | 157 | 12 | 781 | 12 | ccup |
| Qatari Second Division | 158 | 11 | 875 | 11 | ccup |
| Rwanda Premier League | 192 | 16 | 812 | 16 | — |
| Saudi First Division League | 161 | 18 | 784 | 18 | ccup |
| Segunda División Profesional | 225 | 14 | 843 | 14 | lpre,uefa |
| Segunda División Uruguay | 235 | 14 | 853 | 14 | uefa |
| Singapore Premier League | 162 | 8 | 785 | 8 | ccup,serveslot |
| South African Premiership | 194 | 16 | 814 | 16 | ccup |
| Super League Indonesia | 142 | 18 | 529 | 18 | uefa |
| Syrian Premier League | 163 | 14 | 786 | 14 | ccup |
| TT Premier League | 216 | 11 | 835 | 11 | ccup,kcup |
| Tajikistan Higher League | 164 | 12 | 787 | 12 | ccup |
| Tanzanian Premier League | 196 | 16 | 816 | 16 | ccup |
| Tercera División A | 205 | 14 | 872 | 14 | ccup,poff |
| Thai League 1 | 165 | 16 | 788 | 16 | ccup |
| UAE First Division League | 168 | 15 | 876 | 15 | ccup |
| UAE Pro League | 167 | 14 | 790 | 14 | ccup |
| USL Championship | 217 | 25 | 836 | 25 | ccup,lpre |
| Uganda Premier League | 199 | 16 | 819 | 16 | ccup |
| Uzbekistan Pro League | 170 | 14 | 792 | 14 | ccup,lpre |
| Uzbekistan Super League | 169 | 16 | 791 | 16 | ccup |
| V.League 1 | 171 | 14 | 793 | 14 | ccup |
| Zambia Super League | 200 | 18 | 820 | 18 | lpre |
| Zimbabwe Premier Soccer League | 201 | 18 | 821 | 18 | ccup,lpre |
| Ýokary Liga | 166 | 8 | 789 | 8 | ccup |
