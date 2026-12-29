# Trening eng na czystych danych: hipoteza i progi (zapisane 29.12.2026, przed treningiem)

**Hipoteza.** Oficjalny model douczony na ok. 25–30 tys. czystych linii (stare i współczesne po równo) dorówna obecnemu, mimo 8–10 razy mniejszych danych, bo obecny zyskał głównie na alfabecie (– ’ “ … ° ± ×, polskie litery), a nie na liczbie linii.

**Progi na liniach testowych** (int8, te same linie, obie grupy angielskie osobno):
1. Lepszy od oficjalnego: błąd znaków niższy w obu grupach.
2. Nie gorszy od obecnego o więcej niż 0,3 pkt błędu znaków w żadnej grupie.
3. Liczby: nie więcej zgubionych i zmienionych niż w obecnym, w sumie obu grup.

Spełnione 1–3: porównanie w całej aplikacji; tam próg z planu (najwyżej 0,3 pkt zgodności wyrazów gorzej, nie więcej błędów w liczbach). Niespełnione: wykaz rodzajów znaków, w których nowy przegrywa, i najwyżej jeden kolejny pełny trening w tym zadaniu.

**Krótka próba** (45 min, krok uczenia 0,001 i 0,0003) wybiera krok według części „dobor”, nie według testu.

**Zastrzeżenia.** Obecny model mógł widzieć część tych dokumentów w swoim treningu (te same serwisy), więc porównanie może go faworyzować, nie nowy. Linie testowe przeszły luźną kontrolę zgodności z odczytem oficjalnego modelu (0,6), a linie ze starych druków także dopasowanie tym modelem, co lekko faworyzuje oficjalny.

## Wynik krótkich prób i wybór (29.12.2026, przed pełnym treningiem)

Przebieg 52514019097, cztery warianty po 75 minut, część „dobor” (1200 linii, 39 dokumentów), błąd znaków int8 w procentach:

| Wariant | Średnia | Współczesne | Stare | Liczby złe z 514 |
|---|---:|---:|---:|---:|
| oficjalny | 1,26 | 1,08 | 1,43 | 30 |
| obecny | 0,92 | 0,81 | 1,03 | 31 |
| mały, krok 0,001 | 0,765 | 0,57 | 0,96 | 27 |
| mały, krok 0,0001 | 0,799 | 0,60 | 1,00 | 31 |
| duży, krok 0,001 | 0,766 | 0,56 | 0,98 | 28 |
| **duży, krok 0,0001** | **0,762** | 0,56 | 0,96 | 24 |

Wybór: duży zestaw, krok 0,0001. Różnice między wariantami (do 0,04 pkt) są mniejsze niż wahania między kolejnymi punktami jednego treningu (do 0,1 pkt), więc to wybór najniższego wyniku, a nie dowód przewagi.
Zmiany przed pełnym treningiem: część „dobor” do 1600 linii na grupę zamiast 600 i zatrzymanie po 4 punktach bez poprawy, bo pomiar był zbyt szumny. Czas do 240 minut. Część „test” nie była dotąd użyta.

## Pełny trening i zasada oceny w całej aplikacji (zapisane przed odczytem wyniku)

Progi 1–3 na części „test” spełnione (przebieg 52554799386). Porównanie w całej aplikacji: ocena8.yml. Mały przebieg `cz1now` ma te same dokumenty co punkt odniesienia `cz1odn`, ale tylko ok. 13 współczesnych angielskich, więc **rozstrzyga większy przebieg `cz1duzy`** (do 40 starych i 12 współczesnych dokumentów na część, trzy modele). Próg: nowy najwyżej 0,3 pkt zgodności wyrazów gorszy od obecnego na dokumentach angielskich, osobno stare i współczesne.
ocena8.yml nie mierzy liczb w całej aplikacji; ten warunek planu ma wynik tylko z linii.

## Liczby w całej aplikacji (zapisane 29.12.2026, przed odczytem wyniku)

Przebieg `cz2duzy` na kodzie `dev` 1035ee9: do 60 starych i 24 współczesnych dokumentów na część, 14 części, trzy modele. Miara: zgubione + zmienione + dodane liczby (`liczby_dok.py`, różnica wielozbiorów, więc kolejność akapitów się nie liczy).
Warunek: na dokumentach angielskich nowy ma nie więcej błędów w liczbach niż obecny, osobno współczesne i stare; próg zgodności wyrazów 0,3 pkt bez zmian. Oba spełnione: przyjęty. Warunek liczb niespełniony, a przedział różnicy cały powyżej zera: odrzucony. Niespełniony, ale przedział obejmuje zero: warunkowy. Większa próba niż w `cz1duzy`, bo błędów w liczbach jest mało; pierwsze 40 i 12 dokumentów każdej części to te same.
