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

## Zanim ruszy trening po próbie
Zestaw rozstrzygający zapisać w `dane/czyste/rozstrz_stare.jsonl` (wiersze z indeksów z rolą „rozstrz”). Od tej chwili zbieranie linii pomija te dzieła.
