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

---

# Drugie podejście: hipoteza i progi krótkiej próby (zapisane 30.12.2026, przed próbą)

**Co pokazała diagnoza** (część „dobor”, całe dokumenty w aplikacji, `WYNIK-ENG.md`): na starych drukach nadmiar dodanych liczb bierze się głównie z plam, przebitki, faktury papieru, brzegów skanu i przerw między wierszami. Nowy model czyta je jako cyfry, obecny częściej jako litery albo nic. Wycinanie wiersza, wersja int8 i zbyt duża pewność nie są przyczyną.

**Hipoteza.** Linie treningowe są czyste i do końca wypełnione tekstem, a cyfrę ma 38% linii współczesnych angielskich i 50% sztucznych. Model nie widział śmieci obok tekstu, więc zgaduje, a zgaduje cyfry. Pomogą: (S) kopie linii ze śmieciami przy tekście i niezmienionym wzorcem, (L) mniej linii z cyframi, (SL) oba.

**Czym S różni się od „sąsiedniego wiersza” z 02.12.** Tam doklejano nad i pod linię pas innego wiersza, 15–45% wysokości, żeby ratować dywiz. Tu śmieci (plamy, przebitka w lustrze, faktura papieru, czarny brzeg, połówki wierszy w pustym miejscu) stoją PRZED i ZA tekstem w tej samej linii. Uczą więc, że taki obraz nie daje żadnego znaku. Pustego wzorca użyć się nie da, bo Tesseract odrzuca linie bez tekstu.

**Próba.** Cztery warianty po 75 minut od oficjalnego `tessdata_best`: K (przepis pierwszego podejścia), S, L, SL. Każdy punkt jest zapisywany. Do oceny w aplikacji idą punkty 3, 6 i ostatni każdego wariantu. Wariant i punkt wybiera połowa „w” dokumentów „dobor”: najmniej błędów w liczbach razem (stare i współczesne angielskie samym `eng`, polskie stare `pol+eng`), każda grupa liczona jako stosunek do obecnego modelu. Połowa „s” tylko sprawdza wybór.

**Progi dla wybranego punktu** (int8, obie połowy razem, odniesienie: obecny):
1. Stare angielskie, sam `eng`: znika co najmniej połowa nadmiaru dodanych liczb. Obecny 57, pierwszy nowy 107, więc najwyżej 82.
2. Stare polskie, `pol+eng`: tak samo. Obecny 32, pierwszy nowy 65, więc najwyżej 48.
3. Współczesne angielskie, sam `eng`: błędów w liczbach razem nie więcej niż obecny (1105).
4. Zgodność wyrazów w żadnej z tych grup nie gorsza od obecnego o więcej niż 0,3 pkt.
5. Połowa „s” pokazuje ten sam kierunek w punktach 1 i 2 (mniej dodanych niż pierwszy nowy).

Wszystkie spełnione: pełny trening warto. Niespełniony 1 albo 2: nie warto na tym przepisie. Dokumentów oceny K8 próba nie używa.

**Zastrzeżenie.** Starych dokumentów jest mało (16 angielskich, 13 polskich), więc próba wykryje tylko dużą poprawę.

---

# Druga krótka próba: hipoteza, zasada wyboru i progi (zapisane 30.12.2026, przed startem treningu)

**Hipoteza** ❓. Śmieci skanu dodane tylko do starych linii, w małym udziale, oraz mniej cyfr w liniach sztucznych i na brzegach wiersza usuną dodawane liczby na starych drukach i nie pogorszą współczesnych. Poprzednie S i L zawiodły, bo zmieniały też współczesne linie: gubiły i zmieniały prawdziwe liczby.

**Warianty** (75 minut, krok 0,0001, od oficjalnego `tessdata_best`, te same linie co dotąd):

| Wariant | Śmieci | Cyfry w sztucznych | Liczba na brzegu wiersza |
|---|---|---|---|
| P | kopie 15% starych linii (13% starych po dodaniu) | bez zmian | bez zmian |
| PZ (zalecenie z `WYNIK-ENG.md`) | jak P | linie z cyfrą najwyżej 12% (było 50%) | bez zmian |
| PB (pełna hipoteza) | jak P | jak PZ | najwyżej 5% linii w każdej grupie |
| B (same cyfry) | brak | jak PZ | jak PB |

„Liczba na brzegu” to linia, której pierwszy albo ostatni wyraz jest samą liczbą. We współczesnych angielskich cyfrą zaczyna się 7,6%, a kończy 17,3% linii, w starych 1,6% i 1,9%. PB i B zmieniają więc głównie współczesne i sztuczne; to jest ryzyko dla progu 3. Linii sztucznych jest tylko 3444, więc P i PZ są prawie tym samym przepisem: różnica między nimi pokaże też, ile waży przypadek w jednym treningu.

**Pomiar.** Cztery grupy, tryb jak w aplikacji: stare angielskie (sam `eng`), stare polskie (`pol+eng`), współczesne angielskie z Biblioteki Nauki (te same 117 fragmentów co dotąd), współczesne angielskie spoza niej (`lista_dobor2.jsonl`: 57 pozycji od 23 wydawców, książki, artykuły i raporty, po najwyżej 2 pary stron; CC BY albo domena publiczna; Zenodo, PLOS, Crossref, arXiv, NASA). Stare: dotychczasowe 16 i 13 książek oraz nowe z listy dozwolonej, które nie dały żadnej linii do treningu ani testu, razem z innymi tomami tego samego dzieła. Nowe przechodzą tę samą kontrolę zgodności tekstu z obrazem co linie. Bramka: `kontrola_dok.py`. Te książki trzeba odtąd trzymać poza treningiem. Obecny, pierwszy nowy i K (dawny przepis po 75 minutach) mierzone są od nowa na wszystkich dokumentach.

**Wybór punktu.** Punkty 3, 6 i ostatni każdego wariantu, tylko połowa „w”. Najpierw zostają punkty, które na tej połowie spełniają progi 1–4; z nich najniższa średnia stosunków błędów w liczbach do obecnego, cztery grupy po równo. Gdy nie zostaje żaden, najniższa średnia ze wszystkich dwunastu. Punkt bez wyniku choćby jednego dokumentu przerywa ocenę.

**Progi dla wybranego punktu** (int8, obie połowy razem, odniesienie: obecny na tych samych dokumentach):
1. Stare angielskie: dodanych liczb najwyżej tyle, ile w połowie drogi między obecnym a pierwszym nowym, i najwyżej 82/57 = 1,44 razy tyle co w obecnym. Obowiązuje niższa granica.
2. Stare polskie: tak samo, z granicą 48/32 = 1,5 razy.
3. Współczesne angielskie: błędów w liczbach razem nie więcej niż obecny, **osobno** w Bibliotece Nauki i poza nią.
4. Zgodność wyrazów w żadnej z czterech grup nie gorsza o więcej niż 0,30 pkt.
5. Połowa „s”: mniej dodanych liczb niż pierwszy nowy, w obu starych grupach.

Jeżeli pierwszy nowy nie ma nadmiaru wobec obecnego, granicą w 1 i 2 jest wynik obecnego. Progi 1, 2, 4 i 5 są takie jak poprzednio, przeliczone na większą próbę; próg 3 jest ostrzejszy (dwie grupy zamiast jednej).

**Decyzja.**
- Wszystkie pięć: pełny trening wybranym przepisem (drugie z trzech podejść).
- Choć jeden niespełniony: pełnego treningu nie ma, niezależnie od tego, który i o ile. Zapisujemy, czego zabrakło, bez kolejnych wariantów.
- Inny punkt spełnia progi, a wybrany nie: tylko informacja. Nie zamieniamy wyboru po fakcie.

**Wynik w granicach szumu.** Rozstrzyga wartość zmierzona, w obie strony. Szum niczego nie ratuje: próg przekroczony o jeden błąd jest niespełniony, choćby przedział 95% (losowanie dzieł) obejmował granicę. Taki próg opisujemy jako „niespełniony, w granicach szumu”, a wniosek jako „nierozstrzygnięte”, nie „przepis zły”. Próg spełniony, którego przedział obejmuje granicę, liczy się jako spełniony, z dopiskiem „niepewny”; ostateczna jest i tak ocena K8 pełnego modelu.

**Miara.** Wszystkie modele, także obecny i pierwszy nowy, liczy jedna wersja `liczby_dok.py`, w tym samym przebiegu: poprawiona `ef974b9` (KonwerterPDF #380), która dobrze paruje powtórzone liczby i widzi zgubiony minus. Reszta oceny pochodzi z paczki `dev-1035ee9`. Granice wynikają z obecnego i pierwszego nowego z tego przebiegu, nie z dawnych 57, 32 i 1105; z poprzedniej próby zostają tylko krotności 1,44 i 1,5. ⚠ Nowych liczb nie wolno porównywać wprost z tabelami z `WYNIK-ENG.md` sprzed poprawki. Miary nie zmieniamy w trakcie próby.

Zasadę wykonuje `skrypty/progi_proba2.py` (test: `test_progi_proba2.py`).

---

# Trzecie doświadczenie: krok uczenia, śmieci i słaby tekst (zapisane 30.12.2026, przed startem)

**To nie jest próba progowa.** Nie zużywa podejścia i nie może uruchomić pełnego treningu. Ma rozdzielić przyczyny i wskazać przepis do następnej, rozstrzygającej próby, która dostanie własne progi i dokumenty nieoglądane wcześniej.

**Odkrycie (uwaga Codexa, sprawdzona).** We wszystkich dotychczasowych treningach brakowało `--reset_learning_rate`, więc krok podany w ustawieniach nie działał: został krok z oficjalnego modelu, 0,001 (część warstw 0,0005), około 10 razy większy niż opisany 0,0001. Próba: 60 przykładów z krokiem 0,0001 i 0,01 dało modele identyczne co do bajta. Opisy „krok 0,0001” w `WYNIK-ENG.md` oznaczają więc w rzeczywistości 0,001 / 0,0005. Drugi fakt: w 75 minut model widział ok. 21 tys. z 65 776 pozycji listy.

**Hipotezy** ❓. (1) Mniejszy krok zmniejszy wahania między punktami i zapominanie. (2) Kopie ze słabym tekstem i pełnym wzorcem usuną cenę śmieci: model przestanie gubić blade i drobne znaki. (3) Średnia wag czterech ostatnich punktów jest stabilniejsza niż pojedynczy punkt.

**Warianty**, 40 000 przykładów każdy, od oficjalnego `tessdata_best`. Bez ograniczania cyfr: wszystkie prawdziwe linie z liczbami zostają. „a” i „b” to dwa losowania składu i kolejności.

| Wariant | Śmieci obok (15% starych) | Słaby tekst (12%, linie z cyfrą 2 × częściej) | Krok |
|---|---|---|---|
| K1a, K1b | – | – | 0,0001 |
| S1a, S1b | tak | – | 0,0001 |
| F1a, F1b | – | tak | 0,0001 |
| SF1a, SF1b | tak | tak | 0,0001 |
| K3a | – | – | 0,00003 |
| SF3a | tak | tak | 0,00003 |
| K10a | – | – | 0,001 (jak dawniej, równy we wszystkich warstwach) |

W SF część linii ma jednocześnie słaby tekst i śmieci obok.

**Pomiar.** Dokumenty „dobor” z drugiej próby w całej aplikacji, cztery grupy, tryb aplikacji, nowa miara liczb (KonwerterPDF #390), wszystkie modele od nowa: obecny, pierwszy nowy i dawny PB jako odniesienie. Dodatkowo linie „dobor” zwykłe, osłabione i zaśmiecone (tylko diagnostyka: ten sam generator co w treningu).

**Jak czytamy wynik, ustalone teraz:**
- W każdym wariancie liczy się jeden, z góry wskazany punkt: średnia czterech ostatnich (`sr4`). Bez wybierania punktu po wyniku. Ostatni punkt mierzymy tylko w K1a i SF1a, żeby ocenić samą średnią.
- Wpływ śmieci i słabego tekstu: średnia z par wariantów (S1 i SF1 wobec K1 i F1; F1 i SF1 wobec K1 i S1). Różnica między „a” i „b” pokazuje szum; efekt mniejszy od niej nazywamy nierozstrzygniętym.
- Przepis do próby rozstrzygającej: najniższa średnia stosunków błędów w liczbach do obecnego (cztery grupy po równo) wśród wariantów, które w żadnej grupie nie tracą więcej niż 0,30 pkt wyrazów. Dla wariantów z dwoma losowaniami liczy się ich średnia. Gdy żaden nie spełnia warunku wyrazów, bierzemy najmniejszą stratę i nazywamy to brakiem dobrego przepisu.
- Jeżeli najlepszy wariant ma średnią stosunków powyżej 1,05, próby rozstrzygającej nie zaczynamy, tylko przedstawiamy właścicielowi wniosek.

**Ograniczenia.** Dokumenty „dobor” były już oglądane i służyły do wyboru, więc dobry wynik tutaj nie jest dowodem jakości. Dziesięć prawdziwych porównań naraz zwiększa szansę przypadkowego zwycięzcy; dlatego rozstrzyga dopiero osobny zestaw.

**Powtórka przebiegu (31.12.2026, przed oceną w dokumentach).** Pierwszy przebieg (52834281324) nie nadaje się do odczytu, bo zawiodło narzędzie, a nie przepisy:
- punkty wypadały nierówno (np. S1a: 35 400, 36 800, 39 700 i 40 000 zamiast 25, 30, 35 i 40 tys.), więc `sr4` nie znaczyło tego samego w każdym wariancie. Przyczyna: wiersz oceny trenera bez ukośników czytany jako postęp;
- F1b i K3a nie zapisały modelu: `lstmtraining` padł przy zamykaniu, już po 40 000 przykładów;
- dodatkowy pomiar linii ze śmieciami przerywała awaria czytnika. Teraz taka linia liczy się jako pusty odczyt, jest wypisana, a powyżej 0,5% pomiar jest nieważny.

Warianty, ziarna, liczba przykładów i zasady odczytu bez zmian. Trening jest powtarzalny (dwa przebiegi na małych danych: identyczne wyniki w każdym punkcie), więc powtórka odtwarza te same treningi z punktami co 5000, a nie losuje od nowa. Przed decyzją o powtórce widziano tylko wyniki na liniach „dobor”, nie w dokumentach.

---

# Czwarte doświadczenie: śmieci i słaby tekst przy kroku 0,001 (SF10; zapisane 31.12.2026, przed startem)

**To nie jest próba progowa.** Nie zużywa podejścia do pełnego treningu i nie może go uruchomić. Zakres według opinii Codexa z 31.12 (KonwerterPDF #387), zgoda właściciela 31.12.

**Pytanie.** Czy dodatki z SF1 przy kroku 0,001 nie szkodzą w żadnej grupie? Tej kombinacji brakowało: K10a (krok 0,001 bez dodatków) wypada na współczesnych blisko obecnego modelu, a śmieci pomagają głównie na starych.

**Warianty.** SF10a i SF10b: 40 000 przykładów od oficjalnego `tessdata_best`, ziarna 1 i 2, dodatki jak w SF1. Jedyna zmiana wobec SF1a i SF1b to krok 0,001 zamiast 0,0001. Listy linii mają być identyczne, pilnuje tego suma (`SUMA_LISTY`), inna suma przerywa trening. Liczy się tylko `sr4` (średnia punktów 25, 30, 35 i 40 tys.), bez wybierania punktu.

**Pomiar.** Ta sama paczka aplikacji (`dev-ef8a901`), dokumenty „dobor”, 16 części i miara co w trzecim doświadczeniu. Obecny model mierzony od nowa; jeśli choć jeden dokument da inny wynik niż dawniej, porównania nie ma. Odczyt: `podsumuj_sf10.py`.

**Progi** (odniesienie: obecny model):
1. Stosunek błędów w liczbach (średnia czterech grup) najwyżej 1,05, **w każdym** z dwóch losowań.
2. Wyrazy w najgorszej grupie co najmniej −0,30 pkt, **w każdym** losowaniu.
3. Średnia obu losowań: w każdej grupie najwyżej 5% więcej błędów w liczbach.
4. Średnia obu losowań: w każdej grupie najwyżej 5% więcej liczb zgubionych i zmienionych, a gdy 5% to mniej niż 10 błędów, najwyżej 10 więcej.

**Czym progi 3 i 4 różnią się od propozycji Codexa.** Codex chciał 5% w każdym losowaniu z osobna. W starych angielskich 5% z 62 zgubionych i zmienionych to 3 błędy, tyle co różnica między dwoma losowaniami tego samego przepisu. Symulacja (20 tys. prób, szum z par K1, S1, F1 i SF1, rozkład normalny, grupy niezależne; ≈) daje szansę zaliczenia:

| Model wobec obecnego | Propozycja Codexa | Progi zapisane tutaj |
|---|---|---|
| 5% mniej błędów | 73% | 97% |
| tak samo dobry | 18% | 69% |
| 3% więcej błędów | 1% | 20% |
| 5% więcej błędów | 0% | 2% |

Zapisane progi nadal odrzucają model wyraźnie gorszy, a rzadziej odrzucają równie dobry.

**Prognoza.** Porażka: jeśli efekty dodatków i kroku się sumują, stosunek wyniesie około 1,12–1,13, a stare angielskie około 1,31. Po co więc próba: zamyka pytanie o krok i mówi, od jakiego kroku zacząć przy nowych danych.

**Decyzja, ustalona teraz.**
- Wszystkie progi spełnione: osobna próba rozstrzygająca, z własnymi progami i na dokumentach, których nikt nie oglądał. Nie pełny trening.
- Choć jeden niespełniony: koniec strojenia kroku na tych danych. Następny krok to dane: linie odrzucone przez kontrolę zgodności, maszynopisy, drobna bibliografia i dawne cyfry z czystą licencją.

**Ograniczenia.** „Dobor” służył już do wielu wyborów, więc zaliczenie nie jest dowodem jakości. Zniekształcenia tych samych linii są w obu losowaniach jednakowe (generatory losują według nazwy pliku), więc „a” i „b” różnią się składem i kolejnością. Zostaje tak celowo, żeby porównanie z SF1 było parami. Pytanie, czy dłuższy trening przy kroku 0,0001 dałby więcej (H1), pozostaje otwarte.

---

# Piąte doświadczenie (D, J, T): dobór przepisu, 1.01.2027

Bez progów i bez zużycia podejścia, na danych z rundy 1. Każdy przepis: dwa losowania, 70 tys. przykładów, krok 0,001 → 0,0003 → 0,0001, średnia 4 ostatnich punktów. D: sam malejący krok. J: D i znak „¤” we wzorcu dla śmieci skanu oraz linie z samych śmieci. T: J i 8 tys. sztucznych linii trudnych. Wynik w `WYNIK-ENG.md`.

# Próba na danych z rundy 2 (zapisane 1.01.2027, przed startem)

**To próba przed pełnym treningiem, bez zużycia podejścia.** Opinia Codexa: KonwerterPDF #399.

**Pytanie.** Czy nowe stare druki (609 książek w treningu zamiast 189) i prawdziwe wiersze ze śmieciem na brzegu, dotąd odrzucane przy wycinaniu, zmniejszają liczbę błędów bez straty wyrazów?

**Przepisy**, po dwa losowania, 70 tys. przykładów, etapy jak w D, starych linii najwyżej 45 tys. oraz wszystkie odzyskane trudne:
- **M**: jak D, bez znaku. Sprawdza, czy same prawdziwe trudne wiersze wystarczą.
- **K**: jak J.
- **N**: jak J, ale linii z samych śmieci jest mniej (6% zamiast 15% starych) i nie ma wśród nich ściętych wierszy, bo to jednak tekst. Powód: J gubi wyrazy we współczesnych.

Przy prawdziwym śmieciu z brzegu K i N mają we wzorcu „¤”, M ma sam tekst. W ocenie znak znika, zanim odczyt zobaczy aplikacja, a między cyframi zostaje odstęp. Dokumenty „dobor”, paczka i miara jak w SF10.

**Progi: dokładnie cztery progi SF10** („Czwarte doświadczenie”), osobno dla każdego przepisu:
1. Stosunek błędów w liczbach najwyżej 1,05, w każdym losowaniu.
2. Wyrazy w najgorszej grupie co najmniej −0,30 pkt, w każdym losowaniu.
3. Średnia losowań: w każdej grupie najwyżej 5% więcej błędów w liczbach.
4. Średnia losowań: w każdej grupie najwyżej 5% więcej liczb zgubionych i zmienionych, a gdy 5% to mniej niż 10, najwyżej 10 więcej.

**Wybór i decyzja.**
- Przepisy, które spełnią wszystkie progi, idą do wyboru: najniższa średnia stosunku z dwóch losowań. Jego pełny trening zużywa drugie z trzech podejść.
- Nie spełni ich żaden: pełnego treningu nie ma. Dalej opis strat na dokumentach i kolejne konsylium.
- Średnie wag dwóch losowań (Kz, Nz, Mz) mierzymy dodatkowo. Nie ratują przepisu, który progów nie spełnił; mówią tylko, czy pełny trening ma kończyć się taką średnią.

**Powtórka przebiegu (1.01.2027, przed jakąkolwiek oceną).** Pierwszy przebieg (53122633312) zatrzymany w trakcie treningu. Podgląd 66 odzyskanych wierszy: same śmieci (22 z 22) i trudny tekst są dobre, ale „śmieć na brzegu” to w ok. 17 z 22 przypadków zwykłe przestankowanie z odstępem, jak w dawnym druku („severity ?”). K i N dostawały tam „¤” przy prawdziwym znaku. Teraz znak śmieci stoi tylko wtedy, gdy wzorzec kończy się z tej strony literą albo cyfrą. Przy okazji ze wzorców Wikiźródeł znika zbędny odstęp po kursywie („Rees .”). Przepisy, ziarna i progi bez zmian.

**Ograniczenia.** „Dobor” służył już do wielu wyborów, a trzy przepisy naraz zwiększają szansę przypadku. Zaliczenie nie jest dowodem jakości: po pełnym treningu rozstrzyga osobny zestaw nieoglądanych książek, z progami zapisanymi przed jego oceną.


# Ocena gotowych K i N po poprawce aplikacji (zapisane 1.01.2027, przed startem)

**To nowa próba, nie zaliczenie poprzedniej.** Poprzednia zostaje niespełniona. Bez treningu i bez zużycia podejścia: te same gotowe modele Ka, Kb, Kz, Na, Nb, Nz oraz obecny, wszystkie w nowej paczce aplikacji. Mz nie wchodzi, bo nie ma znaku.

**Co się zmienia.** Aplikacja sama usuwa „¤”, liczy go jako słowo o pewności 0 i nie obraca strony na podstawie mniej niż 10 słów (KonwerterPDF, `JunkMark`). Nakładka `tesseract_bez_znaku.sh` jest wyłączona (`ZNAK` pusty). Dokumenty „dobor”, 16 części i miara bez zmian. Obecny model też jest mierzony od nowa, bo paczka zawiera późniejsze poprawki z `dev`; wyników nie porównujemy z dawnymi tabelami.

**Progi: te same cztery progi SF10**, osobno dla K i N, liczone wobec obecnego z tego samego przebiegu.

**Decyzja.**
- Spełni choć jeden przepis: wybieramy ten z niższą średnią stosunku. Jest gotowy do pełnego treningu, który rusza dopiero po próbie sztucznych skanów (`PLAN-SKANY.md`).
- Nie spełni żaden: pełnego treningu na tych przepisach nie ma. Opis strat i powrót do przepisu albo danych, bez dalszego dopasowywania aplikacji do tych dokumentów.
- Kz i Nz mierzymy dodatkowo; nie ratują przepisu, który progów nie spełnił.

**Ograniczenie.** ⚠ Przyczynę znaleziono na trzech dokumentach z tego samego zestawu, więc zaliczenie jest słabszym dowodem niż w próbie na nowych książkach. Mówi tylko, czy warto trenować dalej. Jakość rozstrzyga zestaw nieoglądany.

---

# Sztuczne skany dopasowane do prawdziwych: bramki danych (zapisane 2.01.2027, przed pierwszym pomiarem)

Generator `skrypty/skan_dopasuj.py`, pomiar `pomiar_skanu.yml`. Wady pochodzą z innych książek niż te, z którymi porównujemy. Bramki z `PLAN-SKANY.md`, uściślone:

1. Rozróżnialność prawdziwe / dopasowane najwyżej 75% (dotychczasowe: 93%).
2. Żadna cecha prawdziwych skanów nie wychodzi z 95% zakresu sztucznych częściej niż w 10%, z każdej strony, w obu rundach starych angielskich.
3. Czytelnych (`czytelne_linie.py`) co najmniej 80% wierszy; nieczytelne i tak odpadają przed treningiem.
4. Obejrzane 60 wierszy: wzorzec zgodny z obrazem, żadnych zlanych albo zjedzonych cyfr w wierszach uznanych za czytelne.

Generator wolno poprawiać po pomiarze, bramek nie. Próba treningowa rusza dopiero po spełnieniu wszystkich czterech; jej progi zapiszę osobno, przed startem. Podobieństwo do skanów nie dowodzi, że trening coś da.

**Wynik (2.01.2027, przebieg 53226212388, generator z 1454ce3): wszystkie cztery spełnione, druga na styk.**
1. 62,6% (dwa zbiory prawdziwych skanów między sobą: 59,5%).
2. Najwyżej 9,9% (udział szarości, runda 1), następne 7,9% i 6,6%.
3. Czytelnych 97,3%.
4. Obejrzane 60 wierszy z 60: wzorzec zgodny poza 31 i 45 (druk wersalikami, wzorzec zwykły; takie wiersze odrzuca `kapitaliki.py` w danych do treningu). Cyfry całe. Kilka wierszy (13, 21, 58) ma mocno poprzerywane litery, ale czytelne.

Droga: 93% → 76% → 65% → 63% → 62,6%; po każdym pomiarze zmieniany był tylko generator. Wzorce wad i skany do porównania pochodzą z różnych książek, ale porównanie było używane pięć razy, więc te liczby są lekko zawyżone na korzyść generatora.

**Odstępstwo od planu:** poziomy „lekko, średnio, mocno” wynikają z losowania prawdziwych skanów, a nie ze stałych udziałów. Papier jest odtwarzany z pomiaru (jasność wzdłuż wiersza, szum), a nie wycinany z marginesów. Augraphy i wybór wierszy (punkt 1 planu) jeszcze nieużyte.


# Próba sztucznych skanów S i G (zapisane 2.01.2027, przed startem treningu; wersja 2)

**To próba przed pełnym treningiem, bez zużycia podejścia.** Rusza po spełnieniu czterech bramek danych z poprzedniej sekcji. Opinii Codexa (KonwerterPDF #402) jeszcze nie ma; uwagi zapiszę obok, progów po wyniku nie zmienię.

**Co zmienia wersja 2 i dlaczego.** Wersja 1 (commit db7e20a) miała złego sędziego. Dokumenty współczesne w „dobor” postarza ten sam dawny generator, na którym uczył się N (`dobor_dok.py` → `k5_pobierz.degrade`, `psuj_lekko`). Dwie z czterech grup i 30 z 76 „trudnych skanów” premiowałyby więc dawne pogarszanie, a zysku z realistycznych skanów nie byłoby widać. Zmiana zapisana, zanim powstał jakikolwiek model G lub S.

**Nowy sprawdzian: skany XX.** Prawdziwe skany angielskich druków z lat 1930–1995 z Wikiźródeł, z tekstem poprawionym przez ludzi (`skany_xx.kand.jsonl`), spoza dzieł użytych do treningu, najwyżej 4 z jednej serii. Ok. 45% serii do tej próby, reszta odłożona i nieoglądana do próby rozstrzygającej. Nie postarza ich żaden nasz generator.

**Przepisy**, po **cztery** losowania (ziarna 1–4), wszystko inne jak w N (70 tys. przykładów, te same linie):
- **G**: N bez wierszy ze wzorcem bez odstępów.
- **S**: G, a połowa współczesnych wierszy dostaje wady prawdziwych skanów z części treningowej zamiast dotychczasowego obrazu. Nieczytelne po zmianie zostają przy dawnym obrazie.

Cztery losowania, bo dwa losowania tego samego przepisu różnią się o 0,03–0,05, czyli tyle, ile wynosi spodziewany zysk.

**Progi dopuszczenia**, osobno dla G i S, wobec obecnego modelu z tego samego przebiegu:
1–4. Cztery progi SF10, czytane dla czterech losowań: 1 i 2 w każdym losowaniu, 3 i 4 dla średniej. Obejmują też współczesne z dawnego generatora, więc przepis nie może tam wyraźnie stracić.
5. Skany XX, średnia losowań: najwyżej 5% więcej błędów w liczbach i wyrazy co najmniej −0,30 pkt.

**Wybór przepisu do pełnego treningu:**
1. **S**, gdy jest dopuszczony, średnia stosunków błędów S do G w trzech grupach prawdziwych skanów (stare angielskie, stare polskie, XX) jest mniejsza niż 1, S wygrywa z G o tym samym ziarnie w co najmniej 3 z 4 par, a w żadnej z tych grup nie ma ponad 5% więcej błędów niż G.
2. W przeciwnym razie **G**, gdy jest dopuszczone.
3. W przeciwnym razie nie ma pełnego treningu na tych przepisach. N wraca tylko wtedy, gdy spełnia próg 5 (sprawdzany osobno, na gotowych modelach Na i Nb).

Grupy z dawnego generatora nie biorą udziału w porównaniu S z G. Gz, Sz (średnie wag) i trudne skany z samych starych druków podajemy dodatkowo, bez wpływu na wybór. Werdykt liczy `wybor_przepisu.py`.

**Przebieg treningu (53227529784, zapisane 2.01, 6:15, przed odczytem oceny).** Osiem z ośmiu treningów pełnych, po 14 kawałków. Pary o tym samym ziarnie mają identyczne listy wierszy, więc S i G różnią się tylko obrazem. Wzorców bez odstępów usunięto ok. 1% (368–389 z 38 814). ⚠ Odstępstwo: wady prawdziwych skanów dostało 41% współczesnych wierszy, nie połowa, bo ok. 7% jest za krótkich do pomiaru, a 1,7% po zmianie było nieczytelnych.

**Uwagi Codexa z przeglądu PR 30 (2.01, 10:50, przed werdyktem).**
- Filtr czytelności przepuszczał wiersz, w którym zniknęła mniej niż połowa liczb. Modele S w tej próbie uczyły się z tą luką. Od teraz (`ubylo_liczb`) skan odpada, gdy znika choć jedna liczba widoczna na poprzednim obrazie. Jeśli wygra S, pełny trening użyje ostrzejszego filtra; to jedyna zmiana wobec przepisu z próby, w stronę G.
- Dzieła odłożone do oceny (także inne tomy) blokuje teraz bramka danych: `rozstrz_stare.jsonl`, 417 dokumentów, 408 dzieł. W treningu S i G nie było żadnego z nich.
- Próba rozstrzygająca wymaga nowego składu grup, mocy i jasnej zasady dla wyniku niepewnego. Do poprawy po zebraniu liczb z oceny skanów XX, przed jej uruchomieniem.

**Ograniczenia.** Gdyby S i G były równe, warunek „3 z 4 par” przeszedłby przypadkiem w ok. 31% prób, więc wybór S nie jest dowodem jego przewagi; nic nie kosztuje, bo oba przepisy trenuje się tak samo długo. „Dobor” służył już do wielu wyborów, skany XX jeszcze do żadnego. Część skanów XX to maszynopisy. Jakość rozstrzygnie zestaw nieoglądany.


# Pełny trening przepisu S (zapisane 2.01.2027, 11:20, przed startem). Drugie z trzech podejść.

**Podstawa:** werdykt próby S i G (`WYNIK-ENG.md`): S dopuszczony i lepszy od G w 4 z 4 par. Zakres (200–250 tys. przykładów, zejście do 0,0001, dwa ziarna, średnia) uzgodniony z Codexem 1.01 (KonwerterPDF #399).

**Trening.** Pa i Pb: ziarna 1 i 2, 225 tys. przykładów (obecny model widział ok. 252 tys.), krok 0,001 / 0,0003 / 0,0001 w proporcji jak w próbie: 26, 10 i 9 kawałków po 5 tys., średnia czterech ostatnich punktów. Jedyna zmiana danych: ostrzejszy filtr liczb (`ubylo_liczb`, uwaga Codexa).

**Kandydaci:** **Pz** (średnia wag Pa i Pb) i **S4** (średnia wag czterech gotowych modeli z próby, 70 tys. przykładów każdy). S4 jest po to, żeby sprawdzić, czy dłuższy trening w ogóle pomaga; nic nie kosztuje.

**Wybór** (`wybor_modelu.py`): kandydat musi spełnić pięć progów próby S i G, liczonych dla jednego modelu. Wygrywa niższa średnia stosunków błędów w liczbach w trzech grupach prawdziwych skanów (stare angielskie, stare polskie, XX). Pa i Pb podajemy tylko dla porównania.

**Decyzja.** Zwycięzca, jeden model, idzie do próby rozstrzygającej na odłożonych dokumentach. Nie spełni progów żaden: próby rozstrzygającej nie ma, zostaje trzecie podejście.

**Ograniczenie.** Wybór z dwóch kandydatów na oglądanych dokumentach zawyża wynik zwycięzcy. To nie jest dowód jakości.


# Próba rozstrzygająca, wersja 2: ZAMROŻONA (2.01.2027)

**Kontrola przed zamrożeniem (2.01, 13:11 czasu warszawskiego).** K z 30.12 (`czyste1-duzy`) został odrzucony na znanych skanach. Próbę sprawdzono na 44 + 44 + 70 dokumentach, po połączeniu części na 44 + 44 + 67 dziełach. Osiem warunków dało ✗, w tym warunek 4 (10 dużych strat na 155 dzieł). Szczegóły w `WYNIK-ENG.md`. Zasady wraz z 5c zamrożono przed wyborem kandydata i przed pierwszym odczytem odłożonego zestawu.

Zastępuje propozycję z 1.01 (commit 79edafb). Powstała przed wyborem modelu i przed jakimkolwiek odczytem na odłożonych dokumentach. `rozstrzygniecie.yml` nie ruszy bez słowa „ZAMROŻONA” w tym nagłówku.

**Pytanie.** Czy nowy model, uczony tylko na danych z czystą licencją, można wstawić do aplikacji zamiast obecnego bez straty dla użytkownika? Szukamy więc dowodu, że nie jest gorszy. Lepszy być nie musi, bo zysk licencyjny mamy w obu przypadkach.

**Co było nie tak w wersji 1**
1. Dwie z czterech grup to dokumenty postarzane naszym generatorem (uwaga Codexa, PR 30).
2. Wynik niepewny w jednej grupie mógł zostać zaliczony (uwaga Codexa, PR 30).
3. Suma błędów zależy od kilku dokumentów. Na skanach XX trzy z 70 dają 62% błędów, jeden katalog 31%. Dwa treningi tego samego przepisu dają na nim 801 i 1308 błędów.
4. Dwadzieścia z 417 odłożonych dokumentów nie było czystych. Cztery oceniano już w „dobor”. Pozostałe to inne tomy, numery albo wydania tego, co było w treningu lub ocenie. Dwa z nich wskazał Codex (Southern Historical Society Papers, Rambler), resztę znalazło porównanie wszystkich tytułów odporne na „The”, numery i kolejność wyrazów, przejrzane ręcznie. Wyłączone są tylko po tytule, bez znajomości wyników.

**Zestaw.** Same prawdziwe skany, spoza treningu i spoza wszystkich wcześniejszych ocen, także testu pierwszej rundy: 397 dokumentów, czyli 390 dzieł (203 stare angielskie, 103 stare polskie, 84 angielskie z lat 1930–1995; `rozstrz_stare.jsonl` bez `rozstrz_wylaczone.txt`). Jednostką jest dzieło: części o wspólnym kluczu są łączone przed liczeniem. Jeden model, jeden odczyt.

**Warunki** (`rozstrzygnij.py`). Każdy ma trzy stany: ✓ cały przedział po dobrej stronie granicy, ✗ cały po złej, ? przedział przecina granicę. Granice jednostronne 95%.
1. **Typowe dzieło, w każdej z trzech grup osobno:** średnia geometryczna stosunku (błędy nowego + 2) / (błędy obecnego + 2), granica 1,05. Każde dzieło waży tyle samo.
2. **Dzieła ważone błędami:** ta sama średnia ważona liczbą błędów, ale najwyżej 20, więc liczą się dzieła z wieloma błędami, a żadne nie decyduje samo.
   - 2a: średnia trzech grup, granica 1,05.
   - 2b: każda grupa osobno, granica 1,10. Zysk w jednej grupie nie zasłoni straty w drugiej. Gdy w grupie jest mniej niż 5 trudnych dzieł (średnio co najmniej 10 błędów), ✓ nie jest możliwe, bo wąski przedział wynikałby z braku danych.
3. **Wyrazy, w każdej grupie osobno:** średnia różnica zgodności, granica −0,30 pkt.
4. **Duże straty:** udział dzieł z co najmniej 20 błędami więcej albo 5 pkt wyrazów mniej, granica 3%, przedział dokładny (dwumianowy). Zysków nie odejmujemy.
5. **Trzy strażniki bez przedziału, w każdej grupie.** Nie są dowodem, więc przekroczenie tylko wstrzymuje przyjęcie (stan ?).
   - 5a: stosunek zwykłych sum błędów najwyżej 1,15. Jeden katalog potrafi go zmienić o 10%.
   - 5b: średnia geometryczna w samych trudnych dziełach najwyżej 1,20. Zyski w łatwych dziełach jej nie poprawią.
   - 5c: suma liczb zgubionych i zmienionych może wzrosnąć najwyżej o 10% lub o 10 błędów, zależnie od tego, co większe. Sprawdzamy każdą grupę oddzielnie. Przykład z 2.01 przed zamrożeniem reguł – gdy dopisane liczby spadną z 80 do 10, a zgubione i zmienione wzrosną z 20 do 80, łączny wynik poprawi się ze 100 do 90. Warunek 5c wstrzyma przyjęcie, bo limit wynosi 30.

**Werdykt**
- **Przyjęty:** same ✓. Model idzie do aplikacji po sprawdzeniu na 75 prywatnych skanach i na telefonie.
- **Odrzucony:** choć jeden ✗. Zostaje obecny model i trzecie podejście.
- **Nierozstrzygnięty:** cała reszta. To nie zaliczenie. Zestawu nie wolno użyć drugi raz, progów nie zmieniamy. Właściciel dostaje liczby i sam waży niepewność wobec czystej licencji.
- **Nieważny:** gdy kontrola czułości przejdzie. Wyniku kandydata wtedy nie pokazujemy. Kontrolą jest model odrzucony 30.12 (`czyste1-duzy`), oceniany w tym samym przebiegu. Najpierw sprawdzamy na „dobor”, że ta zasada go nie przyjmuje.
- Brak wyniku ponad 5% dzieł w grupie albo wyniki identyczne z innym modelem: przebieg do naprawy. Skrypt sprawdza to dla obu modeli, zanim wypisze jakąkolwiek liczbę, a wyniki cząstkowe są zaszyfrowane (`TAJNE=1`).

**Jak często zasada się myli** (`moc_rozstrz2.py`, 1500 losowań, wyniki ośmiu modeli S i G na 158 prawdziwych skanach):

| Prawdziwy model | przyjęty | odrzucony | nierozstrzygnięty |
|---|---:|---:|---:|
| jak pojedyncze modele z próby S i G | 30% | 0% | 70% |
| równy obecnemu | 4% | 0% | 96% |
| gorszy o 5% wszędzie | 0% | 6% | 94% |
| gorszy o 10% wszędzie | 0% | 51% | 49% |
| lepszy, ale jedna grupa gorsza o 10% | 1% | 6–10% | 89–93% |
| lepszy, ale trudne dzieła jednej grupy gorsze o 20%, łatwe równe | 0–1% | 3–29% | 71–96% |
| lepszy, także w łatwych, a wszystkie trudne jednej grupy gorsze o 30% | 0% | 0–77% | 23–100% |
| to samo, trudne gorsze o 20% | 0–2% | 0–24% | 76–100% |
| błędy równe, wyrazy −0,3 pkt | 0% | 15% | 85% |

**Pomiar z 5c, 2.01.** Polecenie `python3 skrypty/moc_rozstrz2.py 1500`. Wyniki zaokrąglone do pełnych procentów, zakresy obejmują trzy warianty wyboru słabszej grupy. Przy zamianie modeli przenosimy wszystkie rodzaje błędów. W symulacjach szkody dodatkowe błędy losujemy w proporcjach dopisanych, zgubionych i zmienionych u obecnego modelu w danej grupie (osobne ziarno 12). Gdy wymuszamy pogorszenie wszystkich trudnych dzieł, zaczynamy od błędów obecnego modelu. Rzeczywisty rozkład szkody może być inny.

**Świadoma tolerancja.** Strata do 20% na samych trudnych dziełach jednej grupy może przejść, gdy typowe dzieło jest lepsze, a średnia ważona mieści się w 1,10. Tak samo strata dotycząca mniej niż ok. 3% dzieł: przy 84 dziełach w grupie może się po prostu nie trafić. Dalszych warunków nie dokładamy, bo każdy odbiera szansę dobremu modelowi, a całej listy możliwych strat nie da się zamknąć. Resztę sprawdza 75 prywatnych skanów i telefon.

**Co pokazał strażnik 5b.** Pojedyncze modele z próby są na trudnych starych angielskich gorsze od obecnego o 10–23% (6–8 dzieł), choć w pozostałych grupach lepsze o 4–23%. Prawie cała strata to liczby dopisane w trzech książkach. Sprawdzone na obrazach stron (przebieg 53287133586, obecny i Sd):
- „Awful phenomena of nature”: **prawdziwy błąd modelu**, „I” czytane jako „1” 12 razy na 82 (obecny 3 razy). Druk z XVIII w., mocno zatarty.
- „Eclogues and Georgics”: numery stron i wierszy z nagłówków stron, które są w druku, a wzorzec je pomija. Szkoda jest jednak prawdziwa: model czyta „III” jako „111”, aplikacja nie poznaje nagłówka i zostawia go w tekście.
- „Sacred Books of the East”: głównie przypisy, które są w druku, a wzorzec ich nie ma. Dotyczy obu modeli.

**Miary nie zmieniamy.** W dwóch z trzech książek czytelnik naprawdę dostaje gorszy tekst. Poprawka należy do aplikacji i pomoże obu modelom (KonwerterPDF #405).

**Same przedziały sprawdzone osobno.** Gdy prawdziwa wartość leży dokładnie na granicy, warunki 1, 2b i 3 mylą się w 3,2–5,9% prób przy oczekiwanych 5%. Zwykła suma błędów z przedziałem myliła się na skanach XX w 23%, dlatego w warunku 2 jej nie ma, a w warunku 5 nie udaje dowodu.

**Dlaczego 2b ma granicę 1,10.** Przed dodaniem warunków 5b i „najmniej 5 trudnych” dobry model przechodził w 57% prób, a przy 1,15 przechodziłby w 79%, ale model gorszy o 20% na trudnych dziełach jednej grupy w 9–10%. Przyjęliśmy najwyżej 5% dla każdej sprawdzonej szkody.

**Cena tej zasady:** model tak samo dobry prawie zawsze, a model podobny do S i G w 70% prób (przed 5c w 57%) wyjdzie „nierozstrzygnięty”. Średnie wag bywały lepsze od pojedynczych modeli (N: 0,865 wobec 0,903), więc szansa kandydata może być większa; tego nie policzono.

**Ograniczenia**
- Miarę z warunku 1 wybrano po obejrzeniu wyników „dobor”, z trzech porównanych, ze względu na mniejszą niepewność (0,016 wobec 0,028). Odłożonych dokumentów nikt nie widział.
- Warunek 1 tłumi zmianę: 10% błędów więcej w każdym dokumencie przesuwa go o ok. 5,5%. Granica 1,05 dopuszcza więc do ok. 9% więcej; w dziełach z wieloma błędami węziej pilnuje tego warunek 2.
- Symulacja losuje z 44, 44 i 70 dokumentów, więc nie pokaże rodzajów strat, których tam nie było.
- Współczesnych polskich i angielskich druków po 1995 r. w zestawie nie ma. Dla nich są progi z „dobor” (dokumenty postarzane generatorem) i 75 prywatnych skanów przed wydaniem.
- Wzorce z Wikiźródeł bywają niepełne (reklamy, tabele). Takie błędy są wspólne dla obu modeli i zbliżają każdy stosunek do 1, więc trochę ukrywają różnice, także szkodę.
- Klucz dzieła nie łączy różnych utworów z jednej serii (czasopisma, raporty JPRS): w XX jest ich najwyżej 4 z serii.
