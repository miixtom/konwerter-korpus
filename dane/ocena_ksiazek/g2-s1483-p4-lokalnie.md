<!-- G2 krok 3 (16.12): przebieg lokalny sesji Claude na tych samych 80 książkach i tej samej wersji 1483 co s1483-p4; miary identyczne z CI (nag_F1 0,821, poziom 0,453). Skrypt: skrypty/ocena_ksiazek/g2.py -->
# G2 — grupy stylów nagłówków i symulacja reguł poziomów (80 książek cyfrowych; błędy diagnostyki: 0)

Książki z zakładkami: 62/80; profil poziomu 1 zakładek: poziom 1 ≥ 2 pozycje: 58, korzeń = 1 pozycja (tytuł książki?): 3, brak poziomu 1: 1

## Symulacja reguł poziomu (dopasowane nagłówki; średnia książek / łącznie)

| reguła | v1 śr. książek | v1 łącznie | v2 śr. książek | v2 łącznie |
|---|---|---|---|---|
| R0 obecna aplikacja | 0.453 | 0.387 | 0.449 | 0.382 |
| R1 zakładki: głębokość od najwyższego poziomu z ≥ 2 pozycjami | 0.879 | 0.842 | 0.918 | 0.908 |
| R2 zakładki: głębokość wprost | 0.909 | 0.892 | 0.888 | 0.858 |
| R3 ranga stylu | 0.703 | 0.670 | 0.677 | 0.653 |
| R4 ranga stylu + numeracja 1./1.1/1.1.1 | 0.604 | 0.531 | 0.605 | 0.553 |
| R5 zakładki (R1), reszta R4 | 0.894 | 0.847 | 0.899 | 0.877 |
| R6 zakładki (R1), reszta obecna | 0.879 | 0.842 | 0.918 | 0.908 |
| R7 zakładki (R1), reszta: poziom zakładek tej grupy stylu, inaczej R3 | 0.893 | 0.858 | 0.902 | 0.888 |

v1 śr. książek wg źródła wzorca:

| reguła | spis drukowany (11 ks.) | typografia (6 ks.) | zakładki (62 ks.) |
|---|---|---|---|
| R0 | 0.527 | 0.695 | 0.417 |
| R1 | 0.527 | 0.695 | 0.959 |
| R2 | 0.527 | 0.695 | 0.998 |
| R3 | 0.600 | 0.753 | 0.717 |
| R4 | 0.580 | 0.804 | 0.589 |
| R5 | 0.580 | 0.804 | 0.959 |
| R6 | 0.527 | 0.695 | 0.959 |
| R7 | 0.600 | 0.753 | 0.959 |

## Stopień nagłówka / stopień tekstu wg poziomu wzorca (v2) — progi z danych

| poziom | n | p10 | p25 | mediana | p75 | p90 | pogrubione |
|---|---|---|---|---|---|---|---|
| 1 | 811 | 1.09 | 1.71 | 2.07 | 2.07 | 2.07 | 84% |
| 2 | 1586 | 1.10 | 1.27 | 1.72 | 1.72 | 1.72 | 95% |
| 3 | 317 | 1.00 | 1.00 | 1.00 | 1.00 | 1.18 | 89% |

## G2a-1b: nagłówki stylem tekstu książki (bez pogrubienia, wersalików, numeracji)

| styl | dobry (zgodny z wzorcem) | nadmiarowy |
|---|---|---|
| styl tekstu | 31 | 326 |
| mniejszy niż tekst, bez wyróżnienia | 27 | 47 |
| wyróżniony | 3848 | 961 |
| bez stylu (brak wiersza wzorca) | 642 | |

Dobre nagłówki, które reguła „styl tekstu → akapit” by zgubiła (do 25):

| książka | str. | h | wzorzec | stopień/tekst | zakładka | tekst |
|---|---|---|---|---|---|---|
| B003_pl | 83 | 2 | — | 8.5/8.5 | — | Jak nabywamy kompetencji językowych? |
| B007_pl | 18 | 2 | 3 | 11.0/11.0 | 3 | Efektywność radzenia sobie w sytuacjach społecznych jako wsk |
| B007_pl | 19 | 2 | 3 | 11.0/11.0 | 3 | Natura kompetencji społecznych |
| B007_pl | 21 | 2 | 3 | 11.0/11.0 | 3 | Jedna czy wiele kompetencji |
| B007_pl | 25 | 2 | 3 | 11.0/11.0 | 3 | Złożony charakter kompetencji społecznych |
| B007_pl | 27 | 2 | 3 | 11.0/11.0 | 3 | Naturalny trening społeczny |
| B007_pl | 28 | 2 | 3 | 11.0/11.0 | 3 | Laboratoryjny trening społeczny |
| B007_pl | 30 | 2 | 3 | 11.0/11.0 | 3 | Źródła deficytów społecznych a modele treningowe |
| B007_pl | 37 | 2 | 3 | 11.0/11.0 | 3 | Koncepcja Stephena Greenspana |
| B007_pl | 38 | 2 | 3 | 11.0/11.0 | 3 | Inteligencja społeczna a kompetencje społeczne |
| B007_pl | 40 | 2 | 3 | 11.0/11.0 | 3 | Inteligencja emocjonalna jako zdolność (zbiór zdolności) |
| B007_pl | 44 | 2 | 3 | 11.0/11.0 | 3 | Inteligencja emocjonalna jako wiedza |
| B007_pl | 47 | 2 | 3 | 11.0/11.0 | 3 | Inteligencja emocjonalna jako cecha (zbiór cech) |
| B007_pl | 61 | 2 | 3 | 11.0/11.0 | 3 | Lęk społeczny |
| B007_pl | 68 | 1 | 2 | 11.0/11.0 | 2 | Poczucie własnej skuteczności |
| B007_pl | 69 | 1 | 2 | 11.0/11.0 | 2 | Poczucie umiejscowienia kontroli |
| B007_pl | 77 | 2 | 3 | 11.0/11.0 | 2 | Typologie postaw rodzicielskich |
| B007_pl | 78 | 2 | 3 | 11.0/11.0 | 3 | Typologie stylów wychowania |
| B007_pl | 97 | 2 | 3 | 10.0/11.0 | 3 | Wyniki pomiaru kompetencji społecznych |
| B007_pl | 101 | 2 | 3 | 11.0/11.0 | 3 | Wyniki pomiaru stylów wychowania |
| B007_pl | 103 | 2 | 3 | 11.0/11.0 | 3 | Wyniki pomiaru inteligencji emocjonalnej |
| B007_pl | 105 | 2 | 3 | 11.0/11.0 | 3 | Kompetencje społeczne a style wychowania |
| B010_pl | 110 | 2 | 3 | 12.0/12.0 | 3 | Bibliografia |
| B107_pl | 130 | 1 | — | 11.0/11.0 | — | „Regiony Nadmorskie” / ”Coastal Regions” |
| B110_pl | 75 | 1 | 2 | 11.0/11.0 | — | System zarządzania środowiskowego |

## Książki (dopasowane nagłówki; zgodność v1/v2 dla R0, R5, R7)

| książka | wzorzec | nagł. | dop. | tekst pt | zakładki: głębokość→liczba | R0 | R5 | R7 |
|---|---|---|---|---|---|---|---|---|
| B001_pl | spis drukowany | 160 | 94 | 10.0 | — | 0.07/0.07 | 0.07/0.07 | 0.07/0.07 |
| B002_pl | zakładki | 70 | 12 | 8.5 | 1→3 2→9 | 0.25/0.25 | 1.00/1.00 | 1.00/1.00 |
| B003_pl | zakładki | 291 | 43 | 8.5 | 1→16 2→27 | 0.37/0.37 | 1.00/1.00 | 1.00/1.00 |
| B004_pl | zakładki | 54 | 47 | 8.5 | 1→8 2→39 | 0.17/0.17 | 1.00/1.00 | 1.00/1.00 |
| B005_pl | typografia | 14 | 4 | 11.0 | — | 0.00/0.00 | 1.00/1.00 | 1.00/1.00 |
| B006_pl | zakładki | 42 | 13 | 8.5 | 1→4 2→9 | 0.31/0.31 | 1.00/1.00 | 1.00/1.00 |
| B007_pl | zakładki | 82 | 71 | 11.0 | 1→13 2→22 3→46 4→3 | 0.23/0.23 | 0.99/0.99 | 0.99/0.99 |
| B008_pl | zakładki | 93 | 46 | 8.5 | 1→7 2→39 | 0.15/0.15 | 1.00/1.00 | 1.00/1.00 |
| B009_pl | zakładki | 62 | 38 | 8.5 | 1→9 2→29 | 0.24/0.24 | 1.00/1.00 | 1.00/1.00 |
| B010_pl | zakładki | 117 | 106 | 12.0 | 1→1 2→1 3→16 4→32 5→60 | 0.86/0.57 | 0.56/1.00 | 0.56/1.00 |
| B101_pl | typografia | 72 | 47 | 9.5 | — | 0.81/0.81 | 0.94/0.94 | 0.94/0.94 |
| B102_en | zakładki | 43 | 20 | 8.5 | 1→8 2→12 | 0.40/0.40 | 1.00/1.00 | 1.00/1.00 |
| B103_pl | typografia | 14 | 11 | 10.5 | — | 1.00/1.00 | 0.91/0.91 | 0.91/0.91 |
| B104_pl | zakładki | 15 | 9 | 8.5 | 1→9 | 1.00/1.00 | 1.00/1.00 | 1.00/1.00 |
| B105_pl | spis drukowany | 10 | 4 | 11.0 | — | 1.00/1.00 | 1.00/1.00 | 1.00/1.00 |
| B106_pl | zakładki | 87 | 46 | 8.5 | 1→13 2→33 | 0.28/0.28 | 1.00/1.00 | 1.00/1.00 |
| B107_pl | spis drukowany | 52 | 28 | 11.0 | — | 0.11/0.11 | 0.36/0.36 | 0.29/0.29 |
| B108_pl | zakładki | 53 | 12 | 8.5 | 1→4 2→8 | 0.33/0.33 | 1.00/1.00 | 1.00/1.00 |
| B109_en | typografia | 71 | 0 | 10.0 | — | — | — | — |
| B110_pl | spis drukowany | 106 | 27 | 11.0 | — | 0.26/0.67 | 0.78/0.11 | 0.78/0.11 |
| B201_pl | zakładki | 116 | 74 | 8.5 | 1→14 2→60 | 0.19/0.19 | 0.96/0.96 | 0.96/0.96 |
| B202_en | zakładki | 58 | 28 | 10.9 | 2→1 3→9 4→16 5→2 | 0.64/0.11 | 0.07/1.00 | 0.07/1.00 |
| B203_pl | zakładki | 47 | 28 | 8.5 | 1→8 2→20 | 0.29/0.29 | 1.00/1.00 | 1.00/1.00 |
| B204_pl | zakładki | 55 | 12 | 8.5 | 1→10 2→3 | 0.75/0.75 | 1.00/1.00 | 1.00/1.00 |
| B205_pl | zakładki | 140 | 27 | 8.5 | 1→9 2→18 | 0.33/0.33 | 1.00/1.00 | 1.00/1.00 |
| B206_pl | zakładki | 55 | 19 | 8.5 | 1→12 2→7 | 0.63/0.63 | 1.00/1.00 | 1.00/1.00 |
| B207_pl | zakładki | 52 | 17 | 8.5 | 1→5 2→12 | 0.29/0.29 | 1.00/1.00 | 1.00/1.00 |
| B208_pl | spis drukowany | 41 | 16 | 11.0 | — | 0.94/0.94 | 0.69/0.69 | 0.69/0.69 |
| B209_pl | zakładki | 88 | 25 | 8.5 | 1→7 2→18 | 0.32/0.32 | 1.00/1.00 | 1.00/1.00 |
| B210_en | zakładki | 153 | 27 | 8.5 | 1→4 2→23 | 0.15/0.15 | 1.00/1.00 | 1.00/1.00 |
| B301_pl | zakładki | 77 | 41 | 8.5 | 1→10 2→31 | 0.24/0.24 | 1.00/1.00 | 1.00/1.00 |
| B302_pl | zakładki | 19 | 11 | 8.5 | 1→11 | 1.00/1.00 | 1.00/1.00 | 1.00/1.00 |
| B303_pl | zakładki | 131 | 63 | 11.0 | 1→1 2→10 3→8 4→44 | 0.71/1.00 | 0.71/1.00 | 0.71/1.00 |
| B304_pl | spis drukowany | 88 | 30 | 11.0 | — | 0.23/0.23 | 0.90/0.90 | 0.40/0.40 |
| B305_pl | zakładki | 45 | 14 | 8.5 | 1→7 2→8 | 0.50/0.50 | 1.00/1.00 | 1.00/1.00 |
| B306_pl | zakładki | 41 | 22 | 8.5 | 1→8 2→14 | 0.36/0.36 | 1.00/1.00 | 1.00/1.00 |
| B307_pl | spis drukowany | 61 | 30 | 12.0 | — | 0.70/0.70 | 0.27/0.27 | 0.27/0.27 |
| B308_pl | zakładki | 103 | 64 | 8.5 | 1→16 2→48 | 0.25/0.25 | 1.00/1.00 | 1.00/1.00 |
| B309_pl | zakładki | 121 | 61 | 11.0 | 1→1 2→1 3→13 4→32 5→14 | 0.77/0.26 | 0.25/1.00 | 0.25/1.00 |
| B310_pl | zakładki | 59 | 31 | 8.5 | 1→4 2→28 | 0.13/0.13 | 0.97/0.97 | 0.97/0.97 |
| B401_pl | zakładki | 41 | 37 | 8.5 | 1→21 2→16 | 0.57/0.57 | 1.00/1.00 | 1.00/1.00 |
| B402_pl | zakładki | 56 | 41 | 8.5 | 1→9 2→32 | 0.22/0.22 | 1.00/1.00 | 1.00/1.00 |
| B403_pl | typografia | 77 | 11 | 10.3 | — | 0.73/0.36 | 1.00/0.09 | 0.64/0.09 |
| B404_pl | zakładki | 34 | 11 | 8.5 | 1→9 2→2 | 0.82/0.82 | 1.00/1.00 | 1.00/1.00 |
| B405_pl | zakładki | 19 | 5 | 8.5 | 1→5 | 1.00/1.00 | 1.00/1.00 | 1.00/1.00 |
| B406_pl | zakładki | 37 | 7 | 8.5 | 1→7 | 1.00/1.00 | 1.00/1.00 | 1.00/1.00 |
| B407_pl | zakładki | 21 | 18 | 8.5 | 1→13 2→5 | 0.72/0.72 | 1.00/1.00 | 1.00/1.00 |
| B408_pl | zakładki | 57 | 38 | 8.5 | 1→7 2→31 | 0.18/0.18 | 1.00/1.00 | 1.00/1.00 |
| B409_pl | zakładki | 82 | 38 | 8.5 | 1→12 2→26 | 0.32/0.32 | 1.00/1.00 | 1.00/1.00 |
| B410_pl | zakładki | 53 | 45 | 12.0 | 1→8 2→21 3→14 4→2 | 0.22/0.22 | 1.00/1.00 | 1.00/1.00 |
| B501_pl | zakładki | 138 | 18 | 8.5 | 1→5 2→13 | 0.44/0.44 | 1.00/1.00 | 1.00/1.00 |
| B502_pl | zakładki | 49 | 36 | 8.5 | 1→13 2→23 | 0.36/0.36 | 1.00/1.00 | 1.00/1.00 |
| B503_pl | zakładki | 105 | 74 | 8.5 | 1→13 2→61 | 0.18/0.18 | 1.00/1.00 | 1.00/1.00 |
| B504_pl | zakładki | 81 | 39 | 8.5 | 1→12 2→27 | 0.31/0.31 | 1.00/1.00 | 1.00/1.00 |
| B505_pl | spis drukowany | 104 | 58 | 10.5 | — | 0.17/0.83 | 0.72/0.28 | 0.69/0.19 |
| B506_pl | zakładki | 106 | 21 | 8.5 | 1→8 2→13 | 0.38/0.38 | 1.00/1.00 | 1.00/1.00 |
| B507_en | zakładki | 60 | 30 | 8.5 | 1→28 2→2 | 0.93/0.93 | 1.00/1.00 | 1.00/1.00 |
| B508_pl | zakładki | 322 | 122 | 8.5 | 1→27 2→95 | 0.23/0.23 | 0.95/0.95 | 0.95/0.95 |
| B509_pl | typografia | 102 | 38 | 9.0 | — | 0.63/0.63 | 0.61/0.61 | 0.32/0.32 |
| B510_pl | zakładki | 96 | 70 | 11.0 | 1→22 2→48 | 0.31/0.31 | 1.00/1.00 | 1.00/1.00 |
| B601_pl | zakładki | 64 | 58 | 8.5 | 1→10 2→48 | 0.17/0.17 | 1.00/1.00 | 1.00/1.00 |
| B602_pl | zakładki | 29 | 19 | 8.5 | 1→7 2→12 | 0.37/0.37 | 1.00/1.00 | 1.00/1.00 |
| B603_pl | zakładki | 50 | 46 | 8.5 | 1→14 2→32 | 0.30/0.30 | 1.00/1.00 | 1.00/1.00 |
| B604_pl | zakładki | 26 | 16 | 8.5 | 1→9 2→7 | 0.56/0.56 | 1.00/1.00 | 1.00/1.00 |
| B605_pl | zakładki | 31 | 26 | 8.5 | 1→5 2→21 | 0.19/0.19 | 1.00/1.00 | 1.00/1.00 |
| B606_pl | zakładki | 85 | 31 | 8.5 | 1→9 2→24 | 0.26/0.26 | 1.00/1.00 | 1.00/1.00 |
| B607_pl | zakładki | 21 | 11 | 8.5 | 1→8 2→3 | 0.73/0.73 | 1.00/1.00 | 1.00/1.00 |
| B608_pl | spis drukowany | 95 | 63 | 12.0 | — | 0.32/0.32 | 0.17/0.17 | 1.00/1.00 |
| B609_pl | zakładki | 67 | 20 | 8.5 | 1→6 2→14 | 0.30/0.30 | 1.00/1.00 | 1.00/1.00 |
| B610_en | typografia | 73 | 32 | 10.0 | — | 1.00/1.00 | 0.38/0.38 | 0.72/0.72 |
| B701_pl | zakładki | 123 | 77 | 8.5 | 1→11 2→66 | 0.14/0.14 | 1.00/1.00 | 1.00/1.00 |
| B702_pl | spis drukowany | 22 | 12 | 11.0 | — | 1.00/1.00 | 1.00/1.00 | 1.00/1.00 |
| B703_pl | zakładki | 53 | 19 | 8.5 | 1→15 2→4 | 0.79/0.79 | 1.00/1.00 | 1.00/1.00 |
| B704_pl | zakładki | 52 | 17 | 8.5 | 1→5 2→12 | 0.29/0.29 | 1.00/1.00 | 1.00/1.00 |
| B705_pl | zakładki | 107 | 59 | 11.0 | 1→14 2→45 | 0.24/0.24 | 1.00/1.00 | 1.00/1.00 |
| B706_pl | zakładki | 18 | 16 | 8.5 | 1→3 2→13 | 0.19/0.19 | 1.00/1.00 | 1.00/1.00 |
| B707_pl | spis drukowany | 42 | 41 | 11.0 | — | 1.00/1.00 | 0.41/0.41 | 0.41/0.41 |
| B708_pl | zakładki | 63 | 28 | 8.5 | 1→7 2→21 | 0.25/0.25 | 1.00/1.00 | 1.00/1.00 |
| B709_pl | zakładki | 77 | 27 | 8.5 | 1→6 2→21 | 0.22/0.22 | 1.00/1.00 | 1.00/1.00 |
| B710_pl | zakładki | 86 | 55 | 8.5 | 1→27 2→28 | 0.49/0.49 | 1.00/1.00 | 1.00/1.00 |
