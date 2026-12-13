# Pilotaż wykrywania nagłówków, 13.12.2026

Pytanie badawcze brzmi, czy starsze cechy OCR książek lub podwojenie wagi książek poprawią wykrywanie nagłówków na innych książkach z pomiarem grubości pisma. Pilotaż używa 4 klas (pozostałe wiersze, nag1–3). Model aplikacji rozróżnia więcej ról, więc wyniki porównujemy wyłącznie w obrębie pilotażu.

## Dane i odtworzenie

- Publiczna Biblioteka Nauki, raporty i cechy B. Przygotować w jednym katalogu pliki b_r*_s*.raport.json, *.meta.jsonl oraz *.jsonl.gz z rund 25–30. Zachować także raporty i metadane rund 1–24, z korektami jak w treningu C. Wyłączyć zbiór oceny, DocLayNet i dokumenty do przeglądu.
- Ze starszych cech pozostawić w plikach *.jsonl.gz po jednej wersji książek z koszyka 25–49 (MD5 identyfikatora OAI modulo 100). To część treningowa wspólna dla wszystkich trzech podziałów. Wybór spośród kompletnych wersji z udziałem „brak” ≤ 15% według najniższego udziału „brak”, przy remisie pierwsze ID leksykograficznie. Zachować kolejność wierszy w dokumentach. Otrzymano 195 książek. Brakujące pomiary grubości pozostają NaN zgodnie z [obsługą braków w LightGBM](https://github.com/microsoft/LightGBM/blob/v4.6.0/docs/Advanced-Topics.rst).
- W każdej próbie te same grupy OAI. Przesunięcia koszyków o 0, 25 i 50 modulo 100, test 0–14, walidacja 15–24. Próg wybrany na walidacji. Testy obejmują odpowiednio 10, 12 i 14 książek. Pozostałe klasy połączono i w treningu pobrano losowo 12% ich wierszy z wagą odwrotną do udziału. Wariant „waga” podwaja wagę książek z zachowaniem sumy wag.

Polecenia z katalogu repozytorium dla danych przygotowanych w dane_pilotu (NumPy 2.3.5, LightGBM 4.6.0). Macierz zajmuje ok. 2,1 GB, pozostaje lokalna.

```bash
POMIN_ROLE=ilustracja KRESKA=1 POCHODNE=1 TEST_PROFIL=1 TEKST_PROBKA=1 AUG=0 ZRZUT=/tmp/pilot.npz ZRZUT_STOP=1 python3 skrypty/trenuj_c.py dane_pilotu dane/ocena_bn.txt /tmp/pilot-w
python3 skrypty/pilot_ksiazki.py /tmp/pilot.npz
```

## Wyniki

Średnie z trzech podziałów, po 50 iteracji. Czas obejmuje wybór wierszy, wagi i uczenie po przygotowaniu wspólnej macierzy. Kolejność wariantów rotowana.

| Wariant | F1 nagłówków | Średnia F1 po książkach | Trafny poziom wśród trafień | Czas treningu |
|---|---:|---:|---:|---:|
| Baza | 0,6078 | 0,6033 | 50,21% | 4,82 s |
| Waga ×2 | 0,5633 | 0,5684 | 53,48% | 4,82 s |
| Archiwum +195 | 0,6062 | 0,5860 | 52,13% | 9,11 s |

Waga ×2 obniżyła F1 we wszystkich trzech próbach. Archiwum poprawiło F1 w jednej z trzech. Wyższa trafność poziomu dotyczy innego zbioru wykrytych nagłówków w każdym wariancie. Brak podstaw do zmiany wag aplikacji. Warto osobno zbadać poziomy na stałej liście nagłówków wzorcowych.

## Szybkość standardowego treningu C

Wzorując się na [liczeniu statystyk klas w scikit-learn](https://github.com/scikit-learn/scikit-learn/blob/1.6.1/sklearn/metrics/_classification.py#L565), liczymy macierz pomyłek przez numpy.bincount. W kalibracji C9 przy zmianie jednej klasy wyliczamy najlepszego rywala raz dla całej siatki. Oceny C6 i C10 oraz próbka zgodności korzystają z wcześniejszych predykcji.

Porównanie z 16fda0c, na tym samym komputerze, cały proces od uruchomienia Pythona do zapisu wyników. Dane r25–26, 338 538 wierszy, 569 dokumentów treningowych, 74 walidacyjne, 109 testowych. Kolejność przed / po / po / przed. Czasy 25,489 / 21,842 / 23,440 / 27,210 s, średnio 26,35 → 22,64 s (−14,1%). Wszystkie siedem plików, w tym model, raport i próbka zgodności z Kotlinem, identyczne bajtowo we wszystkich czterech próbach. Strażnik C przeszedł. To lokalny pomiar dla 25 iteracji, bez czasu pobrania danych i OCR.

```bash
RUNDY=25-26 KRESKA=1 KRESKA_TYLKO=1 AUG=1 AUG_FRAC=0.5 POCHODNE=1 POMIN_ROLE=ilustracja SZYBKO=1 KRZYWA=0 ITER=25 python3 skrypty/trenuj_c.py dane_pilotu dane/ocena_bn.txt /tmp/wynik-c
```

## E5 — osobne ustalanie poziomu rozdziałów, 13.12

Hipoteza: starsze książki mogą pomóc w hierarchii rozdziałów, nawet gdy nie poprawiają wykrywania nagłówków. Porównujemy poziom na tych samych prawidłowo wykrytych wierszach w obrębie każdego detektora. Osobny klasyfikator poziomu uczy się wyłącznie na nagłówkach książek z części treningowej. Dostaje wszystkie wykrycia, dopiero pomiar wykorzystuje prawdę o trafieniu. Wariant stylu dodaje częstość stylu i rangę wielkości pisma w obrębie dokumentu wyznaczoną bez etykiet. Starsze książki dostarczają 26 907 oznaczonych wierszy nagłówków, bez nowego skanowania PDF. Korzystamy z zapisanych cech OCR.

| Model poziomu | 4 klasy, 1589 trafień | 9 ról, 1615 trafień |
|---|---:|---:|
| Bazowy wybór poziomu | 50,21% | 50,43% |
| Osobny model, tylko nowsze książki | 58,87% | 59,77% |
| Nowsze książki i styl | 58,41% | 59,13% |
| Nowsze i 195 starszych | 61,08% | 62,71% |
| Nowsze i 195 starszych, styl | 62,98% | 63,97% |

Średnie z trzech podziałów, te same 36 książek w obu eksperymentach. Wariant dziewięciu ról to krótki trening C (limit 25 iteracji), a nie pomiar zainstalowanej aplikacji. Łącznie 815 → 1018 poprawnych poziomów. Poprawa w 27 książkach, remis w 2, pogorszenie w 7. Średnie F1 detektora 0,5993 we wszystkich wariantach poziomu. W podziale 1 kontrola C4 zgłasza 176/200 wierszy spisu treści w teście. Ten przebieg służy wyłącznie analizie nagłówków. Podziały 0 i 2 przeszły kontrole C.

Przy włączonym stylu sam dodatek archiwum dał +4,84 pkt proc. (zakres bootstrap 1,80 do 8,23). Wkład stylu przy włączonym archiwum to +1,25 pkt proc. (−3,52 do +5,64), poprawa tylko w 8 książkach przy 15 pogorszeniach. Do kolejnej walidacji wybrać prostszy model z archiwum. Bootstrap losuje parami całe książki w każdym podziale, 10 000 powtórzeń. Zakresy 2,5–97,5% opisują zmienność zestawu testowego przy ustalonych modelach.

Koszt Actions 0 USD. W teście dziewięciu ról dodatkowe uczenie i predykcja modelu z archiwum zajęły średnio 1,65 s na podział (ze stylem 1,63 s plus jednorazowe obliczenie cech). Trzy przebiegi C trwały razem ok. 145 s lokalnie. Czasy zależą od obciążenia maszyny. Czas na Androidzie i wyniki po pełnym treningu pozostają do pomiaru.

### Powtórzenie na wspólnej macierzy

Użyć macierzy z poprzedniej sekcji. W trybie dziewięciu ról katalogi 0, 1, 2 muszą zawierać wyniki C z odpowiednich podziałów. Skrypt porównuje wynik na całym teście z C10 przed wybraniem książek. Nieprawidłowości C4 w rolach innych niż nagłówki są raportowane jako ograniczenie pomiaru. Kontrola treningu zachowuje kod błędu.

```bash
python3 skrypty/poziomy_ksiazek.py /tmp/pilot.npz > poziomy4.jsonl
for fold in 0 1 2; do
  FOLD=$fold RUNDY=25-30 KRESKA=1 KRESKA_TYLKO=1 AUG=1 AUG_FRAC=0.5 POCHODNE=1 POMIN_ROLE=ilustracja SZYBKO=1 KRZYWA=0 ITER=25 python3 skrypty/trenuj_c.py dane_pilotu dane/ocena_bn.txt "role9/$fold" || echo "Sprawdź raport C dla podziału $fold"
done
python3 skrypty/poziomy_ksiazek.py /tmp/pilot.npz role9 > poziomy9.jsonl
python3 skrypty/podsumuj_poziomy.py poziomy4.jsonl > poziomy4.csv
python3 skrypty/podsumuj_poziomy.py poziomy9.jsonl > poziomy9.csv
```
