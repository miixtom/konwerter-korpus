# Ocena całych książek BN — s1482-p2.tsv vs s143.tsv

Książek: stara ocena 125, nowa 160, wspólnych (ta sama liczba stron ±2%) 125.

## Cele ZALOZENIA (nowa wersja, wszystkie jej książki)

| cel | tor | średnia | książek ze spełnionym progiem |
|---|---|---|---|
| O2 nagłówki F1 (>= 0,90) | cyfrowy | 0,716 | 18/79 |
| O3 poziomy (>= 0,85) | cyfrowy | 0,456 | 12/79 |
| O4 linki spisu (>= 0,90) | cyfrowy | 0,946 | 66/79 |
| O5 paginy w wyniku (<= 0,01) | cyfrowy | 0,191 | 27/80 |
| O6 listy F1 (>= 0,90) | cyfrowy | 0,637 | 10/79 |
| O7 tekst BOW F1 (bez spadku wzgl. 1.43) | cyfrowy | 0,978 | 68/68 |
| O2 nagłówki F1 (>= 0,90) | skan | 0,720 | 23/79 |
| O3 poziomy (>= 0,85) | skan | 0,402 | 10/77 |
| O4 linki spisu (>= 0,90) | skan | 0,707 | 20/79 |
| O5 paginy w wyniku (<= 0,01) | skan | 0,192 | 10/80 |
| O6 listy F1 (>= 0,90) | skan | 0,328 | 0/74 |
| O7 tekst BOW F1 (bez spadku wzgl. 1.43) | skan | 0,965 | 56/56 |

**O1 cyfrowy: 43% spełnionych progów** (201/464; cel ≥ 95%)
**O1 skan: 27% spełnionych progów** (119/445; cel ≥ 95%)

## Zmiana na tych samych książkach (średnie)

| miara | tor | stara | nowa | zmiana |
|---|---|---|---|---|
| nag_F1 | cyfrowy (69) | 0,722 | 0,722 | −0,001 = |
| poziom | cyfrowy (69) | 0,443 | 0,443 | +0,000 = |
| nav_link | cyfrowy (69) | 0,955 | 0,955 | +0,000 = |
| PAG | cyfrowy (69) | 0,198 | 0,198 | +0,000 = |
| listy_F1 | cyfrowy (69) | 0,650 | 0,650 | +0,000 = |
| podpisy_F1 | cyfrowy (69) | 0,678 | 0,678 | +0,000 = |
| kolejnosc | cyfrowy (69) | 0,991 | 0,991 | +0,000 = |
| bow_F1 | cyfrowy (69) | 0,931 | 0,978 | +0,047 ✅ |
| nag_F1 | skan (56) | 0,743 | 0,748 | +0,005 = |
| poziom | skan (56) | 0,368 | 0,374 | +0,006 ✅ |
| nav_link | skan (56) | 0,743 | 0,746 | +0,002 = |
| PAG | skan (56) | 0,232 | 0,223 | +0,009 ✅ |
| listy_F1 | skan (56) | 0,319 | 0,323 | +0,004 = |
| podpisy_F1 | skan (56) | 0,623 | 0,623 | +0,000 = |
| kolejnosc | skan (56) | 0,982 | 0,983 | +0,002 = |
| bow_F1 | skan (56) | 0,921 | 0,969 | +0,048 ✅ |

## Strażnik
- W3 kompletność: ✅ wszystkie książki kompletne
- Regresja (−1 pkt średniej): ✅ brak
