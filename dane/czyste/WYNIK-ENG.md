# Model eng na czystych danych: wynik (29.12.2026)

**Stan: odrzucony (30.12.2026).** Na liniach nowy model wygrywa, ale w całej aplikacji robi istotnie więcej błędów w liczbach niż obecny: współczesne angielskie 2886 wobec 2613, stare 1442 wobec 1231, oba przedziały w całości powyżej zera. Zgodność wyrazów współczesnych spada o 0,32 pkt przy progu 0,3. W aplikacji zostaje obecny model. Użyto 1 z 3 podejść.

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
**Gdzie jest nadal słaby, choć nie gorszy:** ’ (99 błędów z 143), “ ” na starych drukach (126 z 132), … (6 z 6), × (3 z 3), ± (1 z 1). Dla oficjalnego cudzysłowy na starych: 23 z 132. Przyczyna: proste znaki we wzorcach angielskich Wikiźródeł (część „Cudzysłowy”).
**Gdzie wyraźnie lepszy:** półpauza (86 → 17 błędów z 151), polskie litery w tekście angielskim (60 → 12 z 361), symbole (77 → 27 z 213), dywiz na końcu linii (17 → 6 z 396).

## Cała aplikacja: przebieg rozstrzygający `cz2duzy`

Kod `dev` 1035ee9 (po 1.66.0), 14 z 14 części, 1126 dokumentów, żaden bez wyniku; przebieg 52630125987, liczby w `ocena/k8_cz2duzy.txt`. Zmieniany jest tylko model eng. Zasada przyjęcia zapisana przed wynikiem (`HIPOTEZA-ENG.md`). Różnice do obecnego, w nawiasie przedział 95%.

**Porównanie obejmuje 1113 z 1126 dokumentów:** 13 brakujących to druki współczesne (oceniono 336, porównano 323; stare w komplecie, 790 z 790), a jedyną przyczyną, przy której kod oceny nie zapisuje miar i nie zgłasza braku, jest rozbity wzorzec: co najmniej 35% wierszy ma do 3 znaków, np. wykres albo strona wzorów. ≈ Wniosek z dzienników przebiegu i kodu; zaszyfrowanych wierszy nie odczytano, więc powtórzenia identyfikatora nie wykluczono wprost ❓. Od 30.12 podsumowanie wypisuje takie dokumenty z liczbą i przyczyną.

| Zgodność wyrazów | Obecny | Oficjalny | Nowy |
|---|---:|---|---|
| angielskie współczesne, 150 dok. | 91,37% | −0,36 (−0,77 do +0,23) | **−0,32 (−0,49 do −0,19)** |
| angielskie stare, 348 dok. | 95,67% | −0,91 (−1,26 do −0,62) | **−0,20 (−0,33 do −0,09)** |
| polskie współczesne, 173 dok. | 95,88% | −0,17 (−0,36 do −0,01) | +0,07 (−0,01 do +0,15) |
| polskie stare, 442 dok. | 96,88% | −0,32 (−0,41 do −0,24) | −0,17 (−0,47 do +0,05) |

| Błędy w liczbach | Obecny | Oficjalny | Nowy | Nowy − obecny |
|---|---:|---:|---:|---|
| angielskie współczesne (10 936 liczb) | 2613 | 3013 | **2886** | **+273 (+169 do +391)** |
| angielskie stare (4171) | 1231 | 1444 | **1442** | **+211 (+139 do +288)** |
| polskie współczesne (6050) | 1170 | 1208 | 1188 | +18 (−66 do +78) |
| polskie stare (903) | 842 | 888 | 1415 | +573 (+467 do +685) |

Zgubione / zmienione / dodane, obecny → nowy: angielskie współczesne 719 / 127 / 1767 → 784 / 187 / 1915; stare 230 / 120 / 881 → 200 / 113 / 1129; polskie stare 63 / 36 / 743 → 50 / 35 / 1330.

- Główny problem to liczby **dodane**. Na polskich starych drukach nowy eng dodaje ich więcej niż oficjalny (1330 wobec 805), więc wadę wniósł trening, a nie punkt startu.
- Poziom bezwzględny jest zawyżony dla wszystkich modeli tak samo: numerów stron i części przypisów nie ma we wzorcu, a rozsypane tabele i wykresy dają liczby spoza niego. Rozstrzyga różnica na tych samych dokumentach.
- Wcześniejszy przebieg `cz1duzy` (kod z grudnia, 11 z 14 części, bez liczb, bez pewności, że działał model tabel) dał −0,20 i −0,15 pkt. Zastępuje go ten przebieg.
- Drugi odczyt liczb z telefonu (`liczby.onnx`) nie działa w ocenie na serwerze. ❓ Mógłby część błędów poprawić, w obu modelach.

### Liczby dodane na starych liniach: błąd czy wzorzec

Obejrzano wszystkie 45 linii testowych, w których nowy albo obecny dodał liczbę (nowy 41 liczb, obecny 20). **Prawdziwe błędy: nowy 38 z 41, obecny 16 z 20.** Reszta to wady wzorca: „1 16” zamiast 116, 1863 przy druku 1865, „i” zamiast 1.
Wzory błędów nowego: rozmazany początek linii czytany jako „1” (6 linii), „&” jako „8” (3), dawne cyfry „27” jako „a7”, drobny druk i resztki sąsiedniego wiersza jako cyfry.

### Dlaczego brakowało części oceny

`liblev.so` z grudniowej paczki miała rozkazy AVX-512. Na maszynach GitHuba z procesorem AMD EPYC 7763 proces miar padał (kod 132): 4 z 4 prób, na innych 0 z 6. `ocena8.py` ukrywał błąd. Teraz biblioteka powstaje na miejscu (10 z 10), a awaria miar, brak części albo dokumentu daje czerwony wynik.

## Cudzysłowy i apostrofy

- Angielskie Wikiźródła: 2059 z 22 112 linii ma proste znaki, choć druk zwykle ma pochyłe. Polskie Wikiźródła: 2 linie z 21 832. We współczesnych PDF proste znaki są naprawdę proste (47 z 47 obejrzanych).
- Sam odczyt linii oficjalnym modelem nie jest dowodem: myli się w obie strony (27 z 27 prostych „residents'” widzi jako pochyłe; 11 z 20 pochyłych jako proste).
- Reguła `skrypty/cudzyslowy.py` (11 testów, włączona w bramkę treningu dla obu języków): znak zmienia odczyt obrazu **i** pochyły druk całego dokumentu, inaczej linia odpada. Angielskie: poprawione 1178, odrzucone 762 (3,4%), zostawione 119. Nowa próbka: 80 z 80 poprawionych i 40 z 40 zostawionych zgodnych z drukiem.
- Linie testowe po regule będą inne, więc przy następnym treningu wszystkie modele trzeba zmierzyć na nich od nowa.

## Co zmienić w drugim podejściu

Przyczyny dodawania liczb nie ustalono do końca; punkty 1–3 to hipotezy ❓ do sprawdzenia tanio, przed treningiem.
1. Najpierw wypisać, jakie liczby nowy model dodaje w aplikacji i gdzie (margines, rycina, tabela, brzeg wiersza), na części „dobor”, nie na dokumentach oceny.
2. Dodać trudne wycinki: rozmazane brzegi, resztki sąsiedniego wiersza, „&”, dawne cyfry, drobny druk. Ciąć linie tak, jak robi to aplikacja (Tesseract ze strony), a nie z równym marginesem.
3. Punkt modelu wybierać także według liczb dodanych i w trybie `pol+eng`, a nie tylko według błędu znaków na liniach.
4. Krótka próba w całej aplikacji (liczby) po pierwszym punkcie treningu; pełny trening tylko wtedy, gdy nie jest gorzej niż obecny.
5. Cudzysłowy: reguła już gotowa.

## Ograniczenia

- **W5:** kontrolą jest lista dozwolona, a nie porównanie z listą prywatnych książek; właściciel niczego nie wysyła z telefonu. Sprawdzane są adres i suma każdego dokumentu zgodne z `dane/czyste`, każda linia ma źródło w rejestrze (test z obcym plikiem: `skrypty/test_kontrola_linii.py`).
- Współczesne linie są sztucznie pogorszone (65% lekko, 35% mocniej), a nie skanowane. Prawdziwe skany to tylko linie z Wikiźródeł.
- Linie są cięte z marginesem 0,08–0,12 wysokości w pionie i 0,3 w poziomie, a w aplikacji tnie je Tesseract ze strony. Różnicę obejmuje dopiero ocena całej aplikacji.
- Obecny model mógł widzieć część dokumentów testowych; linie dobrano z luźną kontrolą odczytem oficjalnego modelu.
- Słowniki (dawg) mają ten sam rozmiar w oficjalnym, obecnym i nowym starterze.

## Dane

1217 dokumentów, 123 807 linii w 32 archiwach `czyste_linie_*` wydania „dane” (sumy: `linie/archiwa.sha256`, rejestr: `linie/zrodla.jsonl`). Trening / dobór / test według dokumentów: angielskie 52 717 / 3926 / 6289, polskie 51 380 / 2559 / 6936. Obejrzano 50 losowych: treść zgodna w 50, w jednej wersaliki zapisane małymi literami; takie pary usuwa `kapitaliki.py` (234 linie). Strony sztuczne: 3444 linie, 14 czcionek OFL (`linie/czcionki.json`).

**Dalej:** modelu polskiego nie zaczynać na tym samym przepisie, dopóki punkty 1–4 nie są sprawdzone; ta sama wada mogłaby przejść na drugi język.
