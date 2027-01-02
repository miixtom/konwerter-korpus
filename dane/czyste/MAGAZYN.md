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

## Stan 2.01.2027, 1:25: pobieranie z Wikimediów działa, stare druki w komplecie
- **Podpis rozwiązał odmowy.** Program podpisuje się w serwisach Wikimediów adresem tego repo (`pobierz_k4.UA`, `czyste_zrodla.PODPIS`), nigdzie indziej. Zgoda właściciela: 1.01, 21:34. Wcześniej serwer odpowiadał 429 już na pierwsze żądanie; [zasady Wikimediów](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits) wymagają kontaktu.
- **Próba na 12 prawdziwych książkach** (przebieg 53207956677): 12 z 12 zgodnych z rejestrem, 48 żądań, 20 MB, bez odmów.
- **Próba rozstrzygająca, stare druki:** 210 angielskich (cel 200) i 109 polskich (cel 100), komplet. Ostatnie 44 polskie: przebieg 53209961102, 269 żądań. Współczesne: zamiast dokumentów postarzanych generatorem są skany XX, niżej.
- **Zasady zostają:** najwyżej 2 zadania naraz, żadnego podszywania się pod przeglądarkę ani zmieniania maszyn po to, żeby ominąć limit. Gdy odmowy wrócą, przerwać.

## Skany XX: prawdziwe skany druków 1930–1995 (2.01.2027, przebieg 53225809586)
- **Po co:** współczesne dokumenty w „dobor” postarza nasz dawny generator, więc nie nadają się do porównania generatorów. Skanów XX nie postarza żaden.
- **Lista:** 594 indeksy z 43 678 angielskich (`skany_xx.kand.jsonl`), domena publiczna, rok 1930–1995 w nazwie, najwyżej 4 z serii, bez dzieł użytych przy liniach. Te dzieła nigdy nie trafią do treningu (`czyste_linie.xx`).
- **Zebrane:** „dobor” 70 dokumentów, „rozstrz” 98 (archiwum `rozstrzxx_…`, **nie oglądać**). Niesprawdzonych kandydatów prawie nie zostało (ok. 12 w „dobor”).
- **Podgląd części „dobor”:** 70 z 70 to prawdziwe skany (książki, czasopisma, raporty, ok. 1/5 maszynopisów), bez cyfrowych przedruków. Jeden (af059c9b70) to słowniczek japońsko-angielski; zostaje, bo jest taki sam dla każdego modelu.

## Zanim ruszy trening po próbie
Zestaw rozstrzygający zapisać w `dane/czyste/rozstrz_stare.jsonl` (wiersze z indeksów z rolą „rozstrz”). Od tej chwili zbieranie linii pomija te dzieła.
