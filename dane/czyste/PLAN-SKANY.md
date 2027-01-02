# Lepsze sztuczne skany i dobór wierszy: analiza i plan (1.01.2027)

Prośba właściciela z 1.01: system wyboru obszarów z PDF i pogarszania jakości, który naśladuje prawdziwe skanowanie i błędy ludzi.

## Wniosek z pomiaru
**Dzisiejsze sztuczne skany są za czyste i za proste.** Przebieg 53186513666, ok. 4,3–4,9 tys. wierszy na zbiór, `skrypty/pomiar_skanu.py`. Prosta reguła odróżnia je od prawdziwych w **93%** przypadków (50% = nie do odróżnienia).

Ile prawdziwych wierszy wychodzi poza 95% sztucznych (w tę jedną stronę powinno być ok. 2,5%):

| Cecha | stare pol. | stare ang. (2 rundy) |
|---|---:|---:|
| ciemniejszy papier | 86% | 33%, 47% |
| słabszy kontrast | 83% | 10%, 19% |
| bardziej rozmyte krawędzie | 47% | 9%, 10% |
| większe pochylenie po wyprostowaniu | 44% | 20%, 21% |
| nierówne światło wzdłuż wiersza | 27% | 27%, 29% |
| grubsza kreska | 15% | 27%, 28% |
| resztki sąsiedniego wiersza | 15% | 14%, 14% |
| obraz czarno-biały (mało szarości) | 3% | 30%, 29% |
| **mniej** szumu niż w sztucznych | 26% | 21%, 18% |

⚠ Część różnicy to inne czcionki i epoka (grubość kreski, 93%), a nie sam skan. Prawdziwe skany pochodzą z bibliotek, nie z domowych skanerów ani telefonów. Pomiar mówi, czego brakuje, nie mówi, ile da trening.

## Skąd biorą się złe strony i co z tego mamy
Kolejność jak w rzeczywistości. Nakładać w tej samej kolejności, bo np. rozmycie przed zamianą na czarno-biały daje sklejone litery, a po niej nie.

| Etap | Co się dzieje | Mamy? |
|---|---|---|
| Druk | tusz rozlany albo niedobity, zużyta czcionka, maszynopis, raster zdjęć | częściowo (słaby tekst) |
| Starzenie | żółty papier, plamy, przebitka z drugiej strony, zagięcia | przebitka tak, papier nie |
| Człowiek przed skanem | książka niedociśnięta: cień i wygięcie przy grzbiecie, strona krzywo, palec, podkreślenia, notatki, pieczątki | tylko cień |
| Skanowanie | ruch kartki, nieostry brzeg, brudna szyba (smugi), za jasno albo za ciemno, za mała rozdzielczość | rozmycie równe na całej stronie |
| Telefon zamiast skanera | perspektywa, cień ręki, odblask, nierówne światło | nie |
| Ksero i faks | kolejna kopia: kropki, czarne brzegi, pogrubienie | nie |
| Program skanera | zamiana na czarno-biały (litery sklejone albo przerwane), wyostrzanie, złe przycięcie, prostowanie z błędem | nie |
| Zapis | mocny JPEG, podwójna kompresja, osobne warstwy tekstu i tła | pojedynczy JPEG |

Badanie skanów Google Books z biblioteki HathiTrust wymienia jako najczęstsze: tekst pogrubiony, przerwany, wygiętą stronę, ucięcie i zasłonięcie. ❓ Znane tylko ze streszczenia, samych liczb nie odczytano. Czterech pierwszych nie mamy wcale.

## Plan
**1. Wybór wierszy.** Dziś bierzemy losowe wiersze. Zamiast tego stałe udziały: tekst główny, przypisy i bibliografia, wiersze tabel z liczbami, nagłówki, podpisy, wiersze przy grzbiecie i na brzegu. Limit na książkę i czcionkę. Odpadają: wzory, tekst obrócony, warstwa tekstu niezgodna z obrazem. Liczby bez nadwagi na brzegach, bo tam model je dopisuje.

**2. Prawdziwy papier zamiast rysowanego.** Z pustych marginesów stron w magazynie (r2, tylko „trening”) wycinamy papier, plamy, cienie i smugi i kładziemy na nie czysty tekst. Własność wolna, bez nowej zależności.

**3. Pogarszanie dopasowane do prawdziwego wiersza.** Dla każdego czystego wiersza losujemy prawdziwy skan i dociągamy do jego cech: papier, kontrast, ostrość, pochylenie, czarno-biały. Wady idą w kolejności z tabeli i razem dla całej strony. Gotowe efekty (ksero, smugi, zagięcia) z Augraphy, licencja MIT, zamiast pisać własne.

**4. Trzy poziomy i granica czytelności.** Mniej więcej połowa lekko, jedna trzecia średnio, reszta mocno. Wiersz, którego nie czyta ani obecny model, ani drugi czytnik, odpada; inaczej model uczy się zgadywać liczby.

**5. Bramki przed treningiem.** Rozróżnialność najwyżej 75% na tych samych cechach, żadna cecha nie wychodzi poza zakres częściej niż 10%, oglądana próbka 60 wierszy, test, że wzorzec się nie zmienia.

**6. Krótka próba, progi przed startem.** Najlepszy dotychczasowy przepis z nowym pogarszaniem i bez, po dwa losowania. Oprócz czterech grup osobna grupa „trudne skany”: jedna czwarta dokumentów z najsłabszym kontrastem i ostrością, wybrana przed oceną z samego obrazu.

## Czego się spodziewać
- ❓ Największy zysk na starych i słabych skanach, głównie polskich. Na czystych PDF mały albo żaden.
- Przeciw oczekiwaniu skoku: 8 tys. sztucznych trudnych linii (T) nie pomogło, a „słaby tekst” pomógł częściowo. Lepszy wynik na wierszach nie zawsze daje lepsze dokumenty.
- Za: dotychczasowe dodatki nie były dopasowane do prawdziwych skanów, a największy dotąd zysk (znak „¤”) też wziął się z lepszego pokazania prawdziwych wad.
- Ryzyko: mocne pogarszanie uczy zgadywania albo gubienia. Stąd granica czytelności i osobny próg na liczby zgubione.

## Kolejność
Najpierw poprawka aplikacji i ponowna ocena gotowych modeli K i N (WYNIK-ENG.md), potem ta próba, dopiero potem pełny trening. Zostały dwa podejścia, więc żadnego nie zużywać przed sprawdzeniem nowych danych.
