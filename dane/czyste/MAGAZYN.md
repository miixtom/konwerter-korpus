# Magazyn stron książek

**Zasada: raz pobrana strona zostaje na stałe, a raz odrzucony kandydat nie jest pytany drugi raz.** Powód (1.01.2027): dla 8 stron pobieraliśmy całe pliki książek, kasowaliśmy je, a przy następnym zbieraniu zaczynaliśmy od zera. Wikimedia ograniczyły pobieranie i pięć z dziesięciu zadań padło.

## Gdzie co jest
Wydanie „strony” w tym repo:
- `*.tar.enc`: strony albo gotowe dokumenty, zaszyfrowane (KLUCZ). `r2_…` to strony rundy 2, `rozstrz…` to próba rozstrzygająca, **treści nie oglądać**.
- `indeks_*.jsonl`: co jest w którym archiwum, z licencją i rolą (trening, dobor, test, rozstrz).
- `werdykty_*.jsonl`: odrzuceni kandydaci i powód. Ważne 180 dni, bo korekta w Wikiźródłach postępuje. Zbieżności z zestawem oceny nie zapisujemy, bo mogłaby zdradzić listę prywatną.

Nic nie jest nadpisywane ani usuwane. Całych plików książek nie trzymamy: są wielokrotnie większe, a potrzebujemy kilku stron.

## Jak używać
- **Zbieranie do próby rozstrzygającej:** zmień `zestaw_rozstrz.conf`. Następne uruchomienie idzie dalej od miejsca, w którym skończyło poprzednie, i samo zapisuje wynik w magazynie. `"i":"zapas"` bierze książki już pobrane zamiast z sieci.
- **Inny przebieg do magazynu:** dopisz go w `magazyn.conf`.
- **Stan:** ostatni przebieg „Magazyn stron”, wiersz „w magazynie”. Przebieg jest czerwony, gdy dzieło z treningu trafi do próby rozstrzygającej.

## Jak pobieramy (`skrypty/magazyn.py`)
- Tylko potrzebne strony pliku DjVu albo PDF (zakresy bajtów). Gdy się nie da, cały plik.
- Jedno żądanie naraz. Po odmowie czekamy tyle, ile każe serwer, i zwalniamy. Po 25 minutach samych odmów część kończy się, a kandydaci zostają na następny raz.
- Dowód zgodności: `proba_magazynu.py` porównuje sumę stron z rejestrem rundy 2, pobranym dawną metodą. Testy: `test_magazyn.py`.

## ⚠ Stan 1.01.2027, 20:30: pobieranie z Wikimediów wstrzymane
- **Próba na prawdziwych książkach nieudana:** 0 z 12 pobranych. Serwer odpowiada 429 już na pierwsze żądanie, w trzech przebiegach z rzędu, więc przyczyną nie jest ilość danych pobranych w danym zadaniu. Zgodność sum jest sprawdzona tylko na plikach testowych.
- **Najbardziej prawdopodobna przyczyna ❓:** program przedstawia się bez danych kontaktowych („open-access-corpus/1.0”), a [zasady Wikimediów](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits) ich wymagają; do tego maszyny GitHuba mają wspólne adresy. Treść odmowy nie podaje powodu.
- **Nie obchodzić:** żadnego podszywania się pod przeglądarkę ani zmieniania maszyn po to, żeby ominąć limit.
- **Zgoda właściciela 1.01, 21:34:** program podpisuje się w serwisach Wikimediów adresem tego repo (`pobierz_k4.UA`, `czyste_zrodla.PODPIS`). Nigdzie indziej.
- **Dalej:** najwyżej 2 zadania naraz, najpierw `proba_magazynu.py` na 1 książce, potem 6 i 6.

## Zanim ruszy trening po próbie
Zestaw rozstrzygający zapisać w `dane/czyste/rozstrz_stare.jsonl` (wiersze z indeksów z rolą „rozstrz”). Od tej chwili zbieranie linii pomija te dzieła.
