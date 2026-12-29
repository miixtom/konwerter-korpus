# Model eng na czystych danych: wynik (29.12.2026)

**Stan: warunkowy.** Progi na liniach spełnione, próg zgodności wyrazów w całej aplikacji też. Błędów w liczbach w całej aplikacji nie zmierzono (ocena8.yml ich nie liczy), a przy publikacjach współczesnych przedział niepewności wychodzi poza próg.

Model: wydanie „modele”, `model_eng_czyste1-duzy-0.0001.tar.enc` (zaszyfrowany, float i int8). Trening: przebieg 52554799386, start od oficjalnego `tessdata_best`, 61 462 linie, 240 minut, punkt 6 wybrany na części „dobor”.

## Linie testowe (int8, dokumenty spoza treningu, test użyty raz)

| Grupa | Oficjalny | Obecny | Nowy | Nowy − obecny (95%) |
|---|---:|---:|---:|---|
| angielskie współczesne, 2400 linii | 1,08% | 0,83% | **0,58%** | −0,26 (−0,33 do −0,20) |
| angielskie stare, 2376 linii | 1,34% | 1,04% | **0,98%** | −0,06 (−0,18 do +0,03), w szumie |
| polskie czytane modelem eng, współczesne | 5,58% | 1,84% | 0,68% | −1,16 |
| polskie czytane modelem eng, stare | 9,00% | 6,14% | 1,02% | −5,12 |

- Liczby zgubione lub zmienione (2017, angielskie razem): oficjalny 109, obecny 92, nowy 70. ⚠ Liczby dodane, których w tekście nie ma: 112 / 79 / 94; na starych drukach nowy ma 40, obecny 20.
- float wobec int8: 0,56 i 0,58% (współczesne), 0,89 i 0,98% (stare).
- Przy psuciu lekkim i pełnym nowy wygrywa podobnie: 0,60 wobec 0,86% i 0,54 wobec 0,78%.

**Gdzie nowy przegrywa z obecnym:** wielkie litery na współczesnych (34 → 42 błędy z 7089), małe litery na starych (397 → 486 z 92 193), znaki wstawione na starych (142 → 159).
**Gdzie jest nadal słaby, choć nie gorszy:** ’ (99 błędów z 143), “ ” na starych drukach (126 z 132), … (6 z 6), × (3 z 3), ± (1 z 1). Dla oficjalnego cudzysłowy na starych: 23 z 132. Najpewniej wzorce Wikiźródeł mają często proste cudzysłowy przy pochyłych w druku (❓ nie sprawdzono). Do poprawy przed modelem polskim.
**Gdzie wyraźnie lepszy:** półpauza (86 → 17 błędów z 151), polskie litery w tekście angielskim (60 → 12 z 361), symbole (77 → 27 z 213), dywiz na końcu linii (17 → 6 z 396).

## Cała aplikacja (ocena8.yml, `cz1duzy`, dokumenty rozłączne z danymi)

Zgodność wyrazów, w nawiasie różnica do obecnego i przedział 95%. Zmieniany jest tylko model eng.

| Grupa | Obecny | Oficjalny | Nowy |
|---|---:|---|---|
| angielskie współczesne, 53 dok. | 91,69% | 91,15% (−0,54; −1,00 do −0,16) | **91,50% (−0,20; −0,61 do +0,08)** |
| angielskie stare, 165 dok. | 95,68% | 94,98% (−0,70; −1,09 do −0,36) | **95,54% (−0,15; −0,29 do 0,00)** |
| polskie współczesne, 74 dok. | 94,88% | 94,42% | 94,64% (−0,24; −1,01 do +0,24) |
| polskie stare, 256 dok. | 96,94% | 96,68% | 96,96% (+0,01; −0,09 do +0,12) |

- Znów lepsze linie nie dały lepszej aplikacji (jak w 1.39), ale strata mieści się w progu 0,3 pkt.
- Ocenę tworzy 11 z 14 części: `metryki_k4.py` nie zapisuje czasem wyniku. Pięć brakujących części ponowiono raz po odczycie wyniku częściowego (−0,21 i −0,23); dwie się udały.
- Kod aplikacji w tym przepływie pochodzi z grudnia (gałąź `narzedzia`), nie z wersji 1.66.0.

## Ograniczenia

- **W5:** kontrolą jest lista dozwolona, a nie porównanie z listą prywatnych książek; właściciel niczego nie wysyła z telefonu. Sprawdzane są adres i suma każdego dokumentu zgodne z `dane/czyste`, każda linia ma źródło w rejestrze (test z obcym plikiem: `skrypty/test_kontrola_linii.py`).
- Współczesne linie są sztucznie pogorszone (65% lekko, 35% mocniej), a nie skanowane. Prawdziwe skany to tylko linie z Wikiźródeł.
- Linie są cięte z marginesem 0,08–0,12 wysokości w pionie i 0,3 w poziomie, a w aplikacji tnie je Tesseract ze strony. Różnicę obejmuje dopiero ocena całej aplikacji.
- Obecny model mógł widzieć część dokumentów testowych; linie dobrano z luźną kontrolą odczytem oficjalnego modelu.
- Słowniki (dawg) mają ten sam rozmiar w oficjalnym, obecnym i nowym starterze.

## Dane

1217 dokumentów, 123 807 linii w 32 archiwach `czyste_linie_*` wydania „dane” (sumy: `linie/archiwa.sha256`, rejestr: `linie/zrodla.jsonl`). Trening / dobór / test według dokumentów: angielskie 52 717 / 3926 / 6289, polskie 51 380 / 2559 / 6936. Obejrzano 50 losowych: treść zgodna w 50, w jednej wersaliki zapisane małymi literami; takie pary usuwa `kapitaliki.py` (234 linie). Strony sztuczne: 3444 linie, 14 czcionek OFL (`linie/czcionki.json`).

**Dalej:** model polski na tych samych danych (`JEZYK=pol` w `trening_czysty.conf`), najpierw poprawa cudzysłowów i pomiar liczb w całej aplikacji. Użyto 1 z 3 podejść dla eng.
