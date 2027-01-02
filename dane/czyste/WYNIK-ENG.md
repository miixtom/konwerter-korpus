# Model eng na czystych danych: wynik

## Pełny trening S, drugie podejście (2.01.2027)

Trening Pa i Pb trwa ([przebieg 53283476120](https://github.com/miixtom/konwerter-korpus/actions/runs/53283476120)). O wyborze między Pz i S4 decyduje pięć progów z `wybor_modelu.py`. Warunek 5c dotyczy dopiero próby rozstrzygającej.

**Ograniczenie danych.** Filtr `ubylo_liczb` sprawdza ciągi cyfr. Może przepuścić utratę minusa (`−12 → 12`) i rozbicie ułamka (`12,34 → 12 34`). Nie zmieniamy filtra w tym treningu. Przed ewentualnym trzecim podejściem trzeba uwzględnić znak i separator. Liczbę powrotów do poprzedniego obrazu z powodu utraty liczby podadzą logi pierwszego etapu Pa i Pb. Te same obrazy mogą wystąpić w obu zadaniach.

### Kontrola czułości przed zamrożeniem zasad (2.01.2027)

**K z 30.12 odrzucony.** Model kontrolny to `model_eng_czyste1-duzy-0.0001.tar.enc`. Na znanym zbiorze ma o 1216 błędów w liczbach więcej (4913 wobec 3697). Dopisuje o 1325 liczb więcej, choć gubi lub zmienia o 109 mniej. Sam warunek 5c przechodzi we wszystkich trzech grupach. Test wykrywa stratę w warunkach 1, 2 i 4. To sprawdzian czułości przed wyborem kandydata. Końcowej kontroli na odłożonym zestawie nie zastępuje.

- [Stare druki](https://github.com/miixtom/konwerter-korpus/actions/runs/53285728498) – komplet 16 części, do porównania tylko 44 angielskie i 44 polskie dokumenty.
- [XX](https://github.com/miixtom/konwerter-korpus/actions/runs/53288894044) – komplet 18 części, 70 dokumentów, 67 dzieł.
- Osobne katalogi z artefaktami `liczby-*`. Polecenie `python3 skrypty/kontrola_czulosci.py katalog_stare katalog_xx` wywołuje `tablice()` i `werdykt()` z wersji 7b716b8. We wszystkich 158 dokumentach identyfikatory i cztery liczniki błędów modelu obecnego są zgodne z `ocena/dobor_SG_dok.tsv`.

| Warunek | Stan | Wynik K |
|---|:---:|---|
| 1. typowe dzieło, XX | ✗ | 1.474 (1.322 do 1.643) |
| 1. typowe dzieło, stare ang. | ✗ | 1.395 (1.247 do 1.561) |
| 1. typowe dzieło, stare pol. | ✗ | 1.491 (1.299 do 1.711) |
| 2a. dzieła ważone błędami, średnia grup | ✗ | 1.661 (1.465 do 1.884) |
| 2b. dzieła ważone błędami, XX | ✗ | 1.450 (1.250 do 1.683), trudnych 21 |
| 2b. dzieła ważone błędami, stare ang. | ✗ | 1.692 (1.392 do 2.056), trudnych 11 |
| 2b. dzieła ważone błędami, stare pol. | ✗ | 1.869 (1.402 do 2.491), trudnych 7 |
| 3. wyrazy, XX | ✓ | +0.06 (-0.05 do +0.18) |
| 3. wyrazy, stare ang. | ? | -0.29 (-0.51 do -0.06) |
| 3. wyrazy, stare pol. | ✓ | +0.03 (-0.06 do +0.13) |
| 4. dzieła z dużą stratą | ✗ | 10 z 155, czyli 3.5% do 10.7%; dla porównania dużo lepszych 2 |
| 5a. zwykła suma błędów, XX | ? | 1.261 (3953 przy 3135); sama liczba, bez przedziału |
| 5a. zwykła suma błędów, stare ang. | ? | 1.742 (432 przy 248); sama liczba, bez przedziału |
| 5a. zwykła suma błędów, stare pol. | ? | 1.682 (528 przy 314); sama liczba, bez przedziału |
| 5b. same trudne dzieła, XX | ? | 1.441 na 21 dziełach z co najmniej 10 błędami; sama liczba, bez przedziału |
| 5b. same trudne dzieła, stare ang. | ? | 1.864 na 11 dziełach z co najmniej 10 błędami; sama liczba, bez przedziału |
| 5b. same trudne dzieła, stare pol. | ? | 2.348 na 7 dziełach z co najmniej 10 błędami; sama liczba, bez przedziału |
| 5c. zgubione i zmienione liczby, XX | ✓ | 1930 (775 + 1155) przy 2017 (995 + 1022), limit 2218, bez przedziału |
| 5c. zgubione i zmienione liczby, stare ang. | ✓ | 61 (33 + 28) przy 62 (31 + 31), limit 72, bez przedziału |
| 5c. zgubione i zmienione liczby, stare pol. | ✓ | 139 (59 + 80) przy 160 (77 + 83), limit 176, bez przedziału |

## Próba sztucznych skanów S i G (2.01.2027, przebieg 53227529784)

**Werdykt: S (wady prawdziwych skanów w treningu). Rusza pełny trening tego przepisu.** Progi i zasada zapisane przed startem (`HIPOTEZA-ENG.md`, wersja 2), 16 z 16 części na „dobor” i 6 z 6 na skanach XX, werdykt liczony skryptem.

| Średnia czterech losowań, błędy w liczbach | obecny | G | S |
|---|---:|---:|---:|
| stare angielskie | 248 | 244 | 238 |
| stare polskie | 314 | 267 | 253 |
| współczesne BN | 1096 | 981 | 971 |
| współczesne spoza BN | 2197 | 2202 | 2147 |
| skany XX (1930–1995) | 3135 | 2969 | 2936 |

- **Progi:** G i S spełniają wszystkie pięć. Wyrazy na XX: G +0,28, S +0,37 pkt.
- **S wobec G na prawdziwych skanach:** średnia 0,970 (stare ang. 0,973, stare pol. 0,947, XX 0,989), pary 0,975, 0,967, 0,980, 0,956, czyli 4 z 4.
- **Przewaga S jest mała (ok. 3%), a na skanach XX tylko 1%.** Losowania na XX różnią się od 2690 do 3216, więc na tej grupie S od G odróżnić nie można.
- **Wobec obecnego modelu na XX** tylko jedno z ośmiu losowań (Sd) ma przedział w całości poniżej zera. Spadek o 5–6% jest wiarygodny jako kierunek, nie jako liczba.
- **Trudne stare skany (46):** G 210, S 215, obecny 268. Sztuczne skany nie pomogły tam, gdzie miały pomóc najbardziej.
- ⚠ Na skanach XX błędów jest 45 na dokument, kilka razy więcej niż w starych drukach. Przyczyny nie sprawdzono; możliwe są gęste strony gazet i tabel.

## Ocena gotowych K i N po poprawce aplikacji (2.01.2027, przebieg 53202754283)

**Wniosek: oba przepisy spełniają wszystkie cztery progi. Wybrany N, bo ma niższy średni stosunek.** Progi zapisane przed startem (`HIPOTEZA-ENG.md`), 16 z 16 części, paczka `znak-2c1b875`, obecny model mierzony w tym samym przebiegu.

| Próg | K | N |
|---|---|---|
| 1. stosunek błędów w liczbach ≤ 1,05 w każdym losowaniu | ✓ 0,952 i 0,920 | ✓ 0,927 i 0,878 |
| 2. wyrazy, najgorsza grupa ≥ −0,30 w każdym | ✓ +0,14 i −0,10 | ✓ +0,22 i +0,19 |
| 3. średnia: błędy w grupie ≤ +5% | ✓ najgorzej stare ang. 260 przy 248 (+4,6%) | ✓ żadna grupa nie jest gorsza |
| 4. średnia: zgubione i zmienione ≤ +5% | ✓ wsp. spoza BN 1224 przy 1215 | ✓ wsp. spoza BN 1260 przy 1215 (+3,7%) |

Średnia stosunku: N 0,903, K 0,936. Średnia wag dwóch losowań Nz (dodatkowo, bez wpływu na decyzję): 0,865, wyrazy od +0,39 do +0,62 pkt w każdej grupie, więc pełny trening ma kończyć się taką średnią.

| Nz wobec obecnego | Błędy w liczbach | 95% różnicy | Wyrazy |
|---|---:|---:|---:|
| stare angielskie | 225 przy 248 | −67 do +21 | +0,39 |
| stare polskie | 248 przy 314 | −102 do −34 | +0,62 |
| współczesne BN | 942 przy 1096 | −284 do −55 | +0,51 |
| współczesne spoza BN | 1987 przy 2197 | −549 do +10 | +0,50 |

**Czego to nie dowodzi.** ⚠ „Dobor” służył do wielu wyborów, a przyczynę poprawki znaleziono na trzech jego dokumentach. W starych angielskich i we współczesnych spoza BN przedział obejmuje zero. Każdy model ma te same 12 dokumentów bez wyniku. Jakość rozstrzygnie zestaw nieoglądany.

**Dalej:** próba sztucznych skanów (`PLAN-SKANY.md`), potem pełny trening przepisu N, który zużywa drugie z trzech podejść.

## Sprawdzian poprawki aplikacji (1.01.2027, przebieg 53197960133)

**Zgubione fragmenty w większości wróciły.** Dziewięć dokumentów z największą stratą, 24 części, paczka `znak-2c1b875` (KonwerterPDF #403). To sprawdzian poprawki, nie ocena modelu.

| Część | Nz przed | Nz po | Kz przed | Kz po |
|---|---:|---:|---:|---:|
| `PLOS-journal.pcbi.1011753_enp1` | −95,4 | +0,5 | | +0,5 |
| `DOI-10-58830-ozgur-pub709_enp1` | −15,3 | +0,7 | −15,3 | **−15,3** |
| `NASA-20110008429_enp1` | −9,4 | +0,5 | −10,3 | −0,2 |
| `NASA-20080018466_enp0` | −9,5 | −0,2 | −9,3 | −0,2 |
| `BN-35125599_enp1` | −5,9 | +2,4 | −6,2 | +1,5 |
| `BN-184505_enp3` | | +0,9 | −27,7 | +0,7 |
| `NASA-20040010797_enp0` | −3,4 | −3,4 | −4,6 | −4,6 |

Liczby: różnica zgodności wyrazów wobec obecnego, pkt; puste = nie było wśród najgorszych. Zostaje strata Kz w `ozgur`: gdy z tabeli w ramce nie wyjdzie siatka, ramka trafia do ilustracji, a 44 dobrze odczytane wiersze z jej obszaru znikają. To ogólny błąd aplikacji, nie znaku.

## Próba K, N, M na danych z rundy 2 (1.01.2027)

**Wniosek: żaden przepis nie spełnia wszystkich progów, więc pełnego treningu nie ma.** Przebieg 53129906913, 16 z 16 części, progi z `HIPOTEZA-ENG.md` bez zmian.

| Próg | K | N | M (bez znaku) |
|---|---|---|---|
| 1. stosunek ≤ 1,05 w każdym losowaniu | ✓ 0,979 i 0,942 | ✓ 0,967 i 0,916 | ✓ 1,018 i 1,014 |
| 2. wyrazy, najgorsza grupa ≥ −0,30 w każdym | ✗ −0,09 i **−1,55** | ✗ −0,08 i **−0,86** | ✓ +0,06 i +0,10 |
| 3. średnia: błędy w grupie ≤ +5% | ✓ | ✓ | ✗ stare ang. **296** przy granicy 261 |
| 4. średnia: zgubione i zmienione ≤ +5% | ✗ wsp. spoza BN **1384** przy 1276 | ✗ wsp. spoza BN **1325** przy 1276 | ✓ |

Średnie wag (Kz 0,943, Nz 0,923, Mz 1,025) zgodnie z zapisem nie ratują przepisu.

**K i N przegrywają przez kilka stron, na których znika cały fragment.** `PLOS-journal.pcbi.1011753_enp1`: −95 pkt wyrazów i +126 zgubionych liczb w Kb, Nb i Nz, a w Ka i Na nic. `DOI-10-58830-ozgur-pub709_enp1`: dokładnie −15 pkt i +60 w ośmiu różnych modelach. Skok „wszystko albo nic” wygląda na decyzję o całym fragmencie strony, a nie na gorsze czytanie liter ❓. M, bez znaku, nie ma ani jednej takiej strony.
Po fakcie, bez 16 dokumentów ze skokiem wyrazów ponad 6 pkt w którymkolwiek modelu (policzone tylko do diagnozy, nie zmienia wyniku): Nz ma stosunki 0,94, 0,83, 0,87 i 0,97, wyrazy w każdej grupie od +0,21 pkt.
**Przyczyna znaleziona (podgląd 53183879716, modele obecny, Mz, Nz, tryb `eng`): fragment ginie w decyzji aplikacji, nie w czytaniu liter.** Nz na wycinku czytanym bokiem albo na grafice daje same „¤”. Po usunięciu znaku zostaje kilka pewnych słów i średnia pewność rośnie, więc aplikacja uznaje odczyt za dobry:
- `PLOS-journal.pcbi.1011753_enp1`: „obrót 90° (pewność 69 → 86)”, wyrazy 95,4 → 0. Obecny i Mz obrót odrzuciły.
- `NASA-20110008429_enp1`, strona 2: „obrót 90° (pewność 0 → 60)”.
- `DOI-10-58830-ozgur-pub709_enp1`: obszar uznany za ilustrację („pewność 91”), usunięte 45 wierszy; u obecnego w tym miejscu jest odrzucona tabela i tekst zostaje.

Poprawka ogólna: usunięty znak liczyć jako słowo o pewności 0 w średniej (`OcrRes.conf`), a obrót i ilustrację przyjmować tylko, gdy po znaku zostaje dość słów. ❓ Pozostałych 13 stron nie sprawdzono. Po poprawce nowa ocena gotowych modeli K i N z progami zapisanymi przed startem; to nowa próba, nie zaliczenie tej.

**Więcej starych książek bez znaku „¤” nie usuwa dopisanych liczb:** M ma ich na starych angielskich 234 przy 187 obecnego.

## Piąte doświadczenie: malejący krok, znak śmieci, linie sztuczne (1.01.2027)

**Wniosek: znak na śmieci skanu to pierwszy przepis z mniejszą liczbą błędów w liczbach niż obecny model (stosunek 0,957), ale gubi wyrazy we współczesnych publikacjach.** To dobór przepisu bez progów, na oglądanych dokumentach. Trening i ocena: przebieg 53083086901.

| Przepis (średnia dwóch losowań) | Stosunek błędów | Błędów razem | Najgorsza grupa, wyrazy |
|---|---:|---:|---:|
| **J** malejący krok + znak „¤” | **0,957** | 3718 | **−0,67** (wsp. BN) |
| T = J + 8 tys. sztucznych linii trudnych | 0,967 | 3808 | −0,48 (wsp. BN) |
| obecny | 1,000 | 3904 | 0 |
| D malejący krok | 1,046 | 3900 | −0,05 |
| SF10 stały krok | 1,084 | 3980 | −0,12 |

- **Malejący krok pomaga:** 1,084 → 1,046 przy tym samym składzie danych. ⚠ D widział też więcej przykładów (70 zamiast 40 tys.), więc to łączny efekt obu zmian.
- **Znak śmieci usuwa dopisane liczby:** na starych angielskich 196 zamiast 252 w D, na polskich 131 zamiast 183, obecny model ma 187 i 156.
- **Koszt:** we współczesnych z BN zgubionych i zmienionych liczb jest 614 przy 560, wyrazów −0,45 i −0,89 pkt. ⚠ W tej ocenie aplikacja dostawała odczyt razem ze znakiem „¤”. Ile straty zostaje po jego usunięciu, mierzy osobny przebieg.
- **Sztuczne linie trudne nie pomagają** wobec J, rezygnujemy z nich.

### Po usunięciu znaku śmieci i średnia dwóch losowań

Przebieg 53122633265, te same modele. Znak „¤” znika, zanim odczyt zobaczy aplikacja; w środku słowa zostaje odstęp. „z” to średnia wag obu losowań (`zupa.sh`), nie średnia wyników.

| Model | Stosunek błędów | Błędów razem | Najgorsza grupa, wyrazy |
|---|---:|---:|---:|
| **Jcz** średnia wag Ja i Jb, znak usunięty | **0,934** | **3694** | −0,16 |
| Jc, znak usunięty (średnia wyników a, b) | 0,953 | 3784 | −0,11 |
| J, znak zostaje | 0,957 | 3718 | −0,67 |
| obecny | 1,000 | 3904 | 0 |
| Dz średnia wag Da i Db | 1,022 | 3804 | +0,19 |

- **Strata wyrazów brała się z samego pomiaru:** we współczesnych z BN −0,67 → +0,09 pkt. Aplikacja musi usuwać znak przed układaniem strony.
- **Średnia wag pomaga w obu przepisach** (J 0,953 → 0,934, D 1,046 → 1,022), więc pełny trening powinien się nią kończyć.
- **Jcz w żadnej grupie nie ma więcej błędów w liczbach niż obecny:** 248, 313, 940 i 2193 wobec 249, 351, 1106 i 2198.
- Po fakcie policzone: Jc spełniłby wszystkie cztery progi SF10. ⚠ Progów dla J nie zapisano przed startem, a dokumenty były oglądane, więc to nie jest zaliczenie.
- **Zostaje strata na pojedynczych stronach współczesnych**, mediana jest dodatnia: `DOI-10-58830-ozgur-pub709_enp1` (−15 pkt, +58 błędów), `BN-31232978_enp2`, `NASA-20110008429_enp1`, `NASA-20080018466_enp0`. To wygląda na zgubiony fragment strony ❓, do obejrzenia.

## Czwarte doświadczenie: SF10, dodatki z SF1 przy kroku 0,001 (31.12.2026)

**Wniosek: progi niespełnione, kończymy strojenie kroku na tych danych.** W aplikacji zostaje obecny model. Próba nie zużyła podejścia do pełnego treningu, zostają 2 z 3.

Zasady i progi: `HIPOTEZA-ENG.md`. Trening: przebieg 52986794687. Ocena w całej aplikacji i odczyt `podsumuj_sf10.py`: 53022364373. Obecny model powtórzył dawny wynik w każdym dokumencie.

| Próg | Granica | Wynik | |
|---|---:|---:|---|
| stosunek błędów w liczbach, SF10a | ≤ 1,05 | 1,060 | ✗ |
| stosunek błędów w liczbach, SF10b | ≤ 1,05 | 1,108 | ✗ |
| wyrazy w najgorszej grupie, SF10a | ≥ −0,30 | −0,11 | ✓ |
| wyrazy w najgorszej grupie, SF10b | ≥ −0,30 | −0,13 | ✓ |
| stare ang.: błędy w liczbach | ≤ 261,4 | 302,5 | ✗ |
| stare ang.: zgubione i zmienione | ≤ 72 | 51,5 | ✓ |
| stare pol.: błędy w liczbach | ≤ 368,6 | 402 | ✗ |
| stare pol.: zgubione i zmienione | ≤ 205 | 205,5 | ✗ |
| wsp. ang. BN: błędy w liczbach | ≤ 1161,3 | 1081 | ✓ |
| wsp. ang. BN: zgubione i zmienione | ≤ 588 | 541 | ✓ |
| wsp. ang. spoza BN: błędy w liczbach | ≤ 2307,9 | 2194 | ✓ |
| wsp. ang. spoza BN: zgubione i zmienione | ≤ 1275,8 | 1211,5 | ✓ |

Progi grupowe dotyczą średniej obu losowań.

- **Prognoza była zbyt ostrożna.** Średni stosunek to 1,084 zamiast 1,12–1,13, a SF1 miał 1,121. Efekty kroku i dodatków nie sumują się więc po prostu.
- **Na współczesnych drukach strata zniknęła:** średnio 1081 błędów przy 1106 obecnego (BN) i 2194 przy 2198 (spoza BN). Wobec SF1 jest ich mniej w obu losowaniach. Różnica wobec obecnego modelu mieści się w szumie.
- **Zostaje strata na starych drukach, głównie liczby dopisane:** angielskie 302,5 przy 249, polskie 402 przy 351. W SF10b przedział 95% leży powyżej zera w obu grupach, w SF10a obejmuje zero.
- **Losowania różnią się o 0,048**, prawie tyle, ile wynosi cały dozwolony margines. Jedno losowanie nie wystarcza do oceny przepisu.

⚠ To najlepszy dotąd przepis na tych dokumentach, ale te same dokumenty służyły do wielu wyborów, więc nie jest to dowód jakości.

**Dalej, zgodnie z decyzją zapisaną przed startem:** nowe dane z czystą licencją, czyli linie odrzucone przez kontrolę zgodności, maszynopisy, drobna bibliografia i dawne cyfry. Punkt wyjścia: dodatki z SF1 i krok 0,001.

## Trzecie doświadczenie: krok uczenia, śmieci, słaby tekst (31.12.2026)

**Wniosek: próby rozstrzygającej nie zaczynamy.** Najlepszy przepis (SF1: śmieci obok tekstu i słaby tekst, krok 0,0001) ma średnią stosunków błędów w liczbach **1,121**, granica zapisana przed startem to 1,05. Żadne podejście do pełnego treningu nie zostało zużyte, zostają 2 z 3.

Zasady: `HIPOTEZA-ENG.md`. Trening: przebieg 52867396282. Ocena w całej aplikacji: 52896476568 (10 wariantów) i 52926315634 (S1b i wspólny odczyt `podsumuj_krok.py`).

| Przepis | Stosunek błędów w liczbach | Najgorsza grupa, wyrazy |
|---|---|---|
| obecny | 1,000 | 0 |
| **SF1** śmieci + słaby tekst | **1,121** | −0,26 |
| S1 śmieci | 1,149 | −0,57 |
| K1 bez dodatków | 1,179 | −0,39 |
| K10a dawny krok 0,001 (jedno losowanie) | 1,181 | −0,01 |
| F1 słaby tekst | 1,199 | −0,45 |
| SF3a, K3a mniejszy krok 0,00003 (jedno losowanie) | 1,239, 1,288 | −1,30, −1,26 |
| pierwszy nowy (pełny trening) | 1,356 | −0,29 |

### Co wiadomo

- **Śmieci obok tekstu działają, ale kosztem gubienia.** Na starych drukach model dopisuje mniej liczb (angielskie −81, polskie −34; oba losowania zgodne, więcej niż szum). Na współczesnych gubi albo myli ich więcej (+80 i +158).
- **Słaby tekst oddaje tylko część tej straty** (−28 i −49 na współczesnych). Na starych drukach wpływ na liczby nierozstrzygnięty.
- **Hipoteza 1 nierozstrzygnięta** (poprawione 31.12, uwaga Codexa): po 40 tys. przykładów mniejszy krok nie dał lepszego modelu, 0,00003 jest wyraźnie najgorszy, a 0,0001 i 0,001 są blisko siebie. Przy 0,0001 błąd na liniach wciąż jednak malał w ostatnim punkcie, po ok. połowie listy, więc nie wiadomo, co dałby dłuższy trening.
- **Hipoteza 3 bez potwierdzenia:** średnia czterech punktów nie jest lepsza od ostatniego (K1a 1,171 i 1,158, SF1a 1,117 i 1,106).
- **Lepsze wyniki na liniach nie przekładają się na dokumenty.** Na zwykłych liniach „dobor” K1a ma błąd 0,62% wobec 0,82% obecnego, w całej aplikacji jest gorszy.
- **Postęp wobec pierwszego nowego modelu:** 1,356 → 1,121 po 40 tys. przykładów. To głównie przeniesienie błędów ze starych druków na współczesne: łącznie jest ich 4281 i średnio 4275,5 (poprawione 31.12, uwaga Codexa). ⚠ To te same dokumenty, na których wybierano przepis, więc nie jest to dowód jakości.

### Ograniczenia

- Pomocniczy pomiar zaśmieconych linii (`linie_diag.sh`) w przebiegu 52867396282 objął tylko stare druki, bo skrypt dostał ustawienie treningu. Poprawione po fakcie, bez powtarzania. Wniosku to nie zmienia: rozstrzygały dokumenty w całej aplikacji.
- Dawny PB ma tu 1,047, ale traci 1,14 pkt wyrazów na starych angielskich, więc warunku wyrazów nie spełnia.
- ❓ Nie porównano osobno, czy „obecny” dał w obu przebiegach identyczne liczby (pliki wyników są niedostępne z tej sesji). Dotyczy to tylko S1b, a SF1 i S1a pochodzą z jednego przebiegu, więc wniosku to nie zmienia.
- Obecny model mógł widzieć część tych dokumentów w treningu, co daje mu przewagę w tym porównaniu.
- ❓ Rzadka awaria czytnika (kod −8) na liniach ze sztucznymi śmieciami: do sprawdzenia na arm64, zanim nowy model trafi do aplikacji.

### Co dalej

Trening eng wstrzymany, w aplikacji zostaje obecny model. Najpierw drogi bez treningu, zapisane w KonwerterPDF #387: wyrównanie tła i kontrastu, liczby z wierszy bez żadnego wyrazu, #385. SF1 zostaje jako przepis na model do sklepu, gdyby trzeba było przyjąć małą stratę w zamian za czyste dane.

## Trzy dokumenty z największą stratą (30.12.2026)

**Wniosek: (c) tej drogi treningu nie warto kontynuować.** Hipoteza „znikają całe obszary albo tabele” się nie potwierdziła: podział strony jest prawie ten sam, wiersze są znalezione, a gubi albo myli znaki sam model przy odczycie wiersza. Nawet po usunięciu wszystkich trzech strat progi 3b i 4 byłyby nadal niespełnione (≈). Z tej pracy zostaje jedna tania poprawka aplikacji, dobra także dla obecnego modelu.

Opis po ocenie. Progów, wyboru punktu i aplikacji nie zmieniono, treningu nie było. Podgląd: przebieg 52774001896 (4 modele; błędy w liczbach w pobranych dokumentach identyczne z oceną 52707256244), warianty i obraz: 52781591229.

| Dokument | Obecny → PB | Co się stało |
|---|---|---|
| 1. `WS-en-4195bb8ba0`, **maszynopis** sztuki, 4 strony | wyrazy 67,2 → 31,7% | wyrazy znikają wewnątrz znalezionych wierszy |
| 2. `PLOS-journal.pgen.1000919`, część p1: bibliografia, drobny rozmyty druk, 2 strony | błędy w liczbach 53 → 147 | to samo, głównie liczby i krótkie znaki |
| 3. `WS-pl-ecb16de2d0`, katalog dzieł z wymiarami, dawne cyfry, 8 stron | błędy w liczbach 132 → 173 | „0” czytane jako litera „o” |

### Gdzie ginie tekst

- **1. Maszynopis: odczyt wiersza ✅.** Ten sam wycinek strony daje w obecnym 417 wyrazów, w PB 231, i to już w surowym wyniku Tesseracta, przed filtrami aplikacji. Ze 157 wierszy obecnego 144 ma odpowiednik w PB, ale znaków jest w nich o 45% mniej; 50 dłuższych wierszy straciło ponad 40% znaków. Filtr nieczytelnej strony nie zadziałał: wszystkie 4 strony są w wyniku jako tekst.
- **2. Bibliografia: odczyt wiersza ✅.** Ten sam wycinek: 201 i 144 cyfry. Obecny trafia, a PB nie, 112 liczb: 97 na rozmytej pierwszej stronie, 15 na drugiej. 80 z nich jest w wierszach, które zachowały co najmniej 85% znaków. Znikają też nawiasy, kreski i numery pozycji. To nie jest tabela.
- **3. Katalog: pomylone znaki ✅.** Wierszy i znaków jest tyle samo. Zapisów typu `o,630` zamiast `0,630` albo z literą zamiast jedynki jest wśród dopasowanych wyrazów 64 zamiast 44. Zamiana samotnego „o” przed przecinkiem i 2–3 cyframi na „0” zmniejsza błędy PB ze 173 do 115, a obecnego ze 132 do 95; strata spada z +41 do +20. Reszta to pojedyncze cyfry.
- Błędu wzorca ani miary jako przyczyny nie znaleziono. Zła kolejność też nią nie jest, bo miara liczb jej nie liczy.

### Czy to się powtarza

Porównano 47 dokumentów z 23 dzieł: najgorsze w każdej grupie, więc to nie jest próba losowa.

- **Urwane wiersze** (dłuższe, zostało poniżej 60% znaków) ma PB w 8 z 47 dokumentów, dawny przepis K w żadnym. Poza maszynopisem to 1–4 wiersze na dokument.
- Słabiej to samo widać w `ARXIV-1304.4073` (−5,9% znaków, cyfr 107 zamiast 159), `WS-en-66c751aa7c` (−2,7%), części `BN-27323743` (−2,6%) i `WS-en-db086e1723` (−1,7%). W czystych współczesnych drukach strata znaków jest bliska zera.
- „0” jako „o” w tej postaci wystąpiło tylko w katalogu.

### Skąd się to bierze

≈ Najbardziej prawdopodobna przyczyna to śmieci dodawane do linii treningowych: uczą, że blady albo brudny obraz nie daje znaku.

| Punkty próby | Maszynopis: wyrazy | Bibliografia: błędy |
|---|---:|---:|
| obecny | 67,2 | 53 |
| bez śmieci: K, B (3 punkty) | 63,5–68,6 | 70–78 |
| ze śmieciami: P, PZ, PB (9 punktów) | 31,7–65,1 | 74–147 |

⚠ To dwa dokumenty i pojedyncze treningi, więc wskazówka, nie dowód. Zapaść w maszynopisie dotyczy ostatniego punktu PB: punkt wcześniejszy (PB6) ma jeszcze 63,6%. Mniej cyfr i liczb na brzegach w PB może dokładać się do strat w bibliografii ❓.

### Co zmieniłoby usunięcie przyczyn (szacunek ≈)

| Próg | Granica | Teraz | Po usunięciu |
|---|---:|---:|---:|
| 4. wyrazy, stare ang. | ≥ −0,30 | −1,14 | od −0,42 (jak K) do −0,33 (jak obecny): **✗** |
| 3b. wsp. spoza BN: błędy | ≤ 2197 | 2348 | od 2272 (jak K) do 2253 (jak obecny): **✗** |
| stare pol.: błędy w liczbach (bez progu) | – | +39 | ≈ +18 po regule „o,” → „0,” |

Progi 1, 2, 3a i 5 są spełnione i tak. Punkty bez śmieci (K, B) nie mają tej zapaści, ale też nie spełniają progu 4 (od −0,32 do −0,43), a ostatnie z nich dodają na starych drukach 325 i 330 liczb przy granicy 269.

### Co z tym zrobić

1. **Nie zaczynać trzeciej próby ani pełnego treningu.** Śmieci usuwają dodawane liczby i zarazem gaszą słabo widoczny tekst; to dwie strony tego samego.
2. **Osobno, w aplikacji:** reguła „o,630” → „0,630”. W obejrzanych dokumentach zmieniła tylko katalog. ⚠ Przed wdrożeniem sprawdzić na całym korpusie.
3. **Trop ❓, nie zalecenie:** wyrównanie tła i kontrastu przed odczytem dało obecnemu modelowi na maszynopisie 72,1 zamiast 66,4% (sam Tesseract, bez aplikacji), a w czterech innych starych dokumentach od −1,0 do +0,8 pkt. Obraz czarno-biały podnosi PB z 35,3 do 60,7%, ale obecny obniża do 52,6%, więc nie nadaje się na stałe.
4. Gdyby jednak kiedyś wracać do treningu: śmieci tylko poza tekstem i bez osłabiania samego tekstu, dodać blade i rozmyte linie z pełnym wzorcem (maszynopis, drobna bibliografia, dawne cyfry) i nie ograniczać w nich cyfr.

### Ograniczenia

- Maszynopis jest w tej próbie jeden, więc o maszynopisach w ogóle nie da się wnioskować.
- Nie sprawdzono, czy w liniach treningowych są maszynopisy ❓ ani czy przyczyną jest osłabianie obrazu, czy same śmieci ❓. To wymagałoby treningu.
- W próbie przygotowania obrazu jeden z czterech dodatkowych dokumentów (`WS-en-1eeea7f0ab`) miał inną wersję pliku i wzorca niż w ocenie; porównanie modeli między sobą to nie zmienia.
- Szacunki progów podmieniają wynik jednego dokumentu; nowy trening zmieniłby też pozostałe.

## Druga krótka próba (30.12.2026)

**Wniosek: pełnego treningu nie uruchamiać. Hipoteza potwierdziła się w połowie.** Śmieci przy starych liniach razem z ograniczeniem cyfr usuwają prawie cały nadmiar dodanych liczb, ale model gubi więcej prawdziwych liczb we współczesnych drukach i część tekstu w starych angielskich. Wybrany punkt spełnia 3 z 5 progów, a żaden z 12 punktów nie spełnia progów 1–4. Oba niespełnione progi mieszczą się w granicach szumu, więc według zapisanej zasady wynik jest **nierozstrzygnięty**, a nie „przepis zły”. Zostają 2 z 3 podejść.

Zasady zapisane przed startem: `HIPOTEZA-ENG.md`. Trening i ocena w całej aplikacji: przebieg 52707256244. Wszystkie liczby: `ocena/proba2.txt`.

Wybrany: **PB, ostatni punkt** (śmieci 15% starych linii, cyfry w sztucznych ≤ 12%, liczba na brzegu ≤ 5%).

| Próg | Granica | Wynik | Ocena |
|---|---:|---:|---|
| 1. stare ang.: dodane | ≤ 269 | 195 | ✓ |
| 2. stare pol.: dodane | ≤ 234 | 159 | ✓ |
| 3a. wsp. ang. BN: błędy w liczbach | ≤ 1105 | 1069 | ✓ niepewny |
| 3b. wsp. ang. spoza BN: błędy | ≤ 2197 | 2348 | **✗ w granicach szumu** (−23 do +406) |
| 4. wyrazy, najgorsza grupa (stare ang.) | ≥ −0,30 | −1,14 | **✗ w granicach szumu** (−2,96 do −0,08) |
| 5. połowa „s”: dodane, stare ang. / pol. | < 238 / < 117 | 133 / 66 | ✓ |

Obecny model dodaje na starych 187 i 156 liczb, pierwszy nowy 372 i 391. Pozostałe grupy w progu 4: stare pol. +0,20, BN +0,12, spoza BN −0,21.

### Co mówią warianty

| Ostatni punkt | Stare ang.: dodane | Stare pol.: dodane | Wsp. spoza BN: błędy |
|---|---:|---:|---:|
| obecny | 187 | 156 | 2197 |
| K (dawny przepis, 75 min) | 325 | 199 | 2184 |
| P (same śmieci) | 337 | 195 | 2189 |
| B (same cyfry) | 330 | 200 | 2242 |
| PZ (śmieci + sztuczne) | 287 | 190 | 2305 |
| **PB (śmieci + sztuczne + brzegi)** | **195** | **159** | **2348** |

- Osobno śmieci i cyfry na końcu treningu nie dają nic, razem działają. ⚠ To pojedyncze treningi. Punkty tego samego wariantu różnią się nawet o 89 dodanych liczb (P: 297, 248, 337), a P i PZ, prawie ten sam przepis, o 50. Kolejność wariantów jest więc wskazówką.
- Koszt jest w liczbach zgubionych i zmienionych, nie dodanych: PB we współczesnych spoza BN dodaje mniej (951 wobec 983), a gubi i zmienia więcej (1397 wobec 1214).
- Pierwszy nowy przegrywa średnią błędów w liczbach z każdym punktem próby, w obu połowach. Żaden punkt nie jest w tej średniej lepszy od obecnego modelu.

### Kilka dokumentów decyduje o wyniku

Rozkład różnic (`skrypty/rozklad_proba2.py`, przebieg 52768261712), policzony po ocenie, więc tylko opis:

- Stare angielskie: jedna książka traci 35,5 pkt wyrazów. Bez niej średnia to −0,33 zamiast −1,14, nadal poniżej progu.
- Współczesne spoza BN: jeden dokument daje 95 ze 151 dodatkowych błędów. Bez niego zostaje +56, nadal ponad progiem.
- Stare polskie: jedna książka daje 41 dodatkowych błędów, reszta razem −2.
- Tak duża strata w jednym dokumencie wygląda na zgubiony obszar strony albo tabelę, a nie na mylone litery ❓. Obejrzano później: hipoteza się nie potwierdziła, patrz „Trzy dokumenty z największą stratą”.

### Co dalej

1. **Trzeciej krótkiej próby na tej drodze nie zalecam.** Dwie próby i 8 przepisów dały ten sam kompromis: mniej dodanych liczb za więcej zgubionych.
2. Najpierw tanio, bez treningu: obejrzeć te trzy dokumenty (obraz, odczyt obecnego i PB). Jeżeli model gubi całe wiersze, szukać poprawki w aplikacji, na przykład w progu pewności albo podziale na wiersze ❓.
3. Drugi pomysł bez treningu: odrzucać w aplikacji liczby z wierszy bez żadnego wyrazu na starych skanach. W diagnozie leżało tam 26 z 41 liczb dodanych w polskich starych drukach. ⚠ Trzeba chronić numery stron, tabele i daty.
4. Pełny trening PB rozważyć dopiero, gdy przyczyna z punktu 2 okaże się usuwalna, z nowymi progami zapisanymi przed startem.
5. Modelu polskiego nadal nie zaczynać.

### Ograniczenia

- Dokumenty z wynikiem: 44 stare angielskie (783 liczby), 44 stare polskie (1132), 101 fragmentów z BN i 106 spoza niej. 12 współczesnych fragmentów (4 i 8) nie ma wyniku tak samo u wszystkich modeli; przyczyny dla ośmiu nowych nie sprawdzono.
- W `HIPOTEZA-ENG.md` jest nieścisłość: „117 fragmentów z BN” to 101 współczesnych i 16 starych książek z poprzedniej próby. Wyniku to nie zmienia.
- W wariancie B szósty punkt był ostatni, więc różnych punktów jest 11, nie 12.
- Połowa „w” starych ma 17 i 20 książek.
- Liczb nie porównywać z tabelami niżej: miara jest nowsza (`ef974b9`).
- Obecny model mógł widzieć część starszych dokumentów „dobor” w swoim treningu.
- Część nowych plików współczesnych nie ma licencji w samym tekście; podstawą są metadane wydawcy albo serwisu.
- Nowe stare książki (56) są zapisane w `dobor_stare2.jsonl` i zablokowane dla treningu.

## Diagnoza i krótka próba (30.12.2026)

**Wniosek: pełnego treningu na żadnym z czterech sprawdzonych przepisów nie warto uruchamiać.** Przyczyna dodawanych liczb jest znana i da się ją usunąć, ale oba sposoby psują liczby we współczesnych książkach. Punkt wskazany zapisaną zasadą spełnia 3 z 5 progów. Drugie podejście nie zostało zużyte (próba to 75 minut na wariant): zostają 2 z 3.

### Skąd biorą się dodane liczby

Diagnoza na całych dokumentach „dobor” (117 angielskich i 87 polskich, źródła z rejestru czystych), nie na dokumentach oceny. Obejrzane na obrazach: liczby, które dodał nowy, a nie obecny.

| Miejsce | Wsp. ang. (44) | Stare ang. (43) | Stare pol. (29) |
|---|---:|---:|---:|
| śmieci skanu: plamy, przebitka, papier, brzeg, przerwa między wierszami; ryciny i wzory | 11 | 17 | 23 |
| litera wzięta za cyfrę (I → 1, T → 7) | 8 | 7 | 2 |
| liczba z druku źle odczytana (też dawne cyfry, indeks górny) | 4 | 7 | 4 |
| liczba rozcięta spacją („201 5”) | 5 | 0 | 0 |
| jest w druku, a we wzorcu brak jej albo ma inny zapis | 13 | 12 | 0 |
| ten sam błąd w obecnym | 3 | 0 | 0 |

- **Stare druki:** największa grupa to śmieci. Nowy model pisze na nich cyfry, obecny częściej litery („a”, „o”) albo nic. Polskie stare: 26 z 41 dodanych liczb leży w wierszach bez żadnego wyrazu.
- **Współczesne polskie:** 63 ze 123 liczb jest w tabelach, a 66 ze 123 w dwóch dokumentach. „&” w obejrzanych próbkach nie wystąpiło.
- Podział przypadków jest oceną jednej osoby z obrazu 150 dpi, więc ≈.

### Sprawdzone hipotezy

| Hipoteza | Wynik | Liczby |
|---|---|---|
| inne wycinanie wiersza | odrzucona | te same 170 miejsc: margines 0 daje 61 dodanych, 0,12 (jak w treningu) 82 |
| zmniejszenie do int8 | odrzucona | float 81, int8 82 |
| zbyt duża pewność śmieci | odrzucona | mediana pewności liczb spoza wzorca 92 w obu modelach |
| lata rozcięte w danych | odrzucona | najwyżej 0,06% linii w grupie |
| brak śmieci obok tekstu w treningu | **potwierdzona** | wariant S: dodane na starych ang. 57–77 wobec 95–105 w K |
| za dużo linii z cyframi (38% wsp. ang., 50% sztucznych, 8% starych) | **potwierdzona** | wariant L: 69–79 wobec 95–105 w K |
| wcześniejszy punkt jest lepszy | częściowo | patrz niżej |

Migawek pierwszego treningu nie było (zapisany był tylko wybrany punkt). Ten sam przepis po 75 minutach dodaje na starych polskich 39 liczb, po 240 minutach 65; na starych angielskich 95 i 107. ⚠ To dwa pojedyncze treningi, więc wskazówka, nie dowód. W obrębie 75 minut liczba dodanych cyfr na liniach waha się bez kierunku (25–45).

### Tryb oceny był inny niż w aplikacji

Ocena K8 czyta wszystko `pol+eng`. Aplikacja (`LangPick`) po pierwszych stronach czyta polską książkę samym `pol`, angielską samym `eng`; `pol+eng` zostaje w książkach mieszanych i przy opcji „Mieszany”. Skok 743 → 1330 na polskich starych drukach dotyczy więc głównie pierwszych stron i książek mieszanych.
Angielskie dokumenty oceny zmierzono jeszcze raz samym `eng` (przebieg 52666785640, `ocena/k8_cz2eng.txt`; tylko gotowy model z pierwszego podejścia, wynik nie służył do wyboru). **Odrzucenie się utrzymuje:**

| Sam `eng` | Obecny | Oficjalny | Pierwszy nowy |
|---|---:|---:|---:|
| współczesne, 150 dok.: błędy w liczbach | 2636 | 3177 (+21%) | 2921 (+11%) |
| stare, 348 dok.: błędy w liczbach | 1232 | 1820 (+48%) | 1555 (+26%) |
| współczesne: zgodność wyrazów | 91,19% | −1,21 pkt | −0,24 pkt |
| stare: zgodność wyrazów | 95,57% | −1,29 pkt | −0,20 pkt |

**Czy przebiegi się nie zmieszały: nie.** `ocena_eng.yml` zapisywał wyniki pod stałą nazwą, bez numeru przebiegu, więc kolejny przebieg mógłby domieszać stare części. Tu do tego nie doszło: 52666785640 jest jedynym przebiegiem tego przepływu, ma jedno podejście, a wszystkie 14 plików `wynik_cz2eng_*` powstało w jego trakcie (30.12, 4:01–4:24), przed startem podsumowania. Żaden przebieg `ocena8.yml` nie zaczął się w tym czasie ani później. Liczby zostają bez zmian. Numer przebiegu jest już w nazwie, tak jak w `ocena8.yml`.

### Krótka próba

Hipoteza, warianty i progi zapisane przed startem (`HIPOTEZA-ENG.md`). Trening: przebieg 52664099941, od oficjalnego `tessdata_best`, 75 minut, krok 0,0001. Ocena w całej aplikacji: 52679130771 i 52683067064, wszystkie liczby w `ocena/dobor_proba.txt`. K = dawny przepis, S = kopie 35% linii ze śmieciami przed i za tekstem, L = linie z cyframi najwyżej 12% w grupach współczesnych i sztucznych, SL = oba.

| Model, punkt | Wynik wyboru (w) | Stare ang.: dodane | Stare pol.: dodane | Wsp. ang.: błędy w liczbach | Stare ang.: wyrazy |
|---|---:|---:|---:|---:|---:|
| **próg** | najniższy | ≤ 82 | ≤ 48 | ≤ 1105 | ≥ −0,30 |
| obecny | 1,000 | 57 | 32 | 1105 | 0 |
| **L, ostatni (wybrany)** | **0,959** | **69 ✓** | **37 ✓** | **1211 ✗** | **−0,45 ✗** |
| L, 3 | 0,997 | 71 | 37 | 1275 | −0,60 |
| S, 3 | 1,005 | 57 | 36 | 1418 | −0,33 |
| L, 6 | 1,055 | 79 | 34 | 1130 | −0,23 |
| K, 6 (ostatni) | 1,069 | 95 | 39 | 1020 | −0,33 |
| SL, 6 (ostatni) | 1,095 | 47 | 33 | 1595 | −0,22 |
| S, 6 | 1,105 | 71 | 32 | 1223 | −0,65 |
| SL, 3 | 1,152 | 66 | 35 | 1438 | −0,40 |
| S, ostatni | 1,192 | 77 | 36 | 1228 | −0,76 |
| K, 3 | 1,254 | 105 | 39 | 1220 | −0,71 |
| oficjalny | 1,508 | 125 | 34 | 1308 | −1,18 |
| pierwszy nowy | 1,933 | 107 | 65 | 1097 | −0,40 |

- Próg 5 (połowa „s”) spełniony: L ostatni 54 i 29 dodanych, pierwszy nowy 82 i 34.
- Żaden z dziesięciu punktów próby nie spełnia progów 1–4 naraz. Najbliżej jest L, 6: przekracza tylko próg współczesnych, o 25 błędów (przedział −30 do +80). Nie wskazała go jednak zasada, więc nie jest wybrany po fakcie.
- Koszt S i L to liczby **zgubione i zmienione** na współczesnych: L ostatni 670, SL 1083, obecny 558. Dodanych jest tam tyle samo albo mniej.
- Zapisana zasada nie mówiła, co robić przy spełnionych progach 1 i 2, a niespełnionych 3 i 4. „Nie warto” wynika z warunku „wszystkie spełnione”.

**Różnica wobec „sąsiedniego wiersza” z 02.12:** tam doklejano pas nad i pod linię, żeby ratować dywiz. Tu śmieci stoją przed i za tekstem i uczą, że taki obraz nie daje znaku.

### Co dalej

1. **Bez drugiego podejścia:** z dwóch czystych modeli do sklepu lepszy jest pierwszy nowy, nie oficjalny. Strata wobec obecnego: 0,20–0,24 pkt wyrazów oraz 11% (współczesne) i 26% (stare) więcej błędów w liczbach. Oficjalny traci 1,2–1,3 pkt oraz 21% i 48%.
2. **Jeśli drugie podejście, to najpierw jeszcze jedna krótka próba** ❓: śmieci tylko przy starych liniach i w mniejszym udziale (10–15%), cyfry ograniczone tylko w liniach sztucznych i na brzegach wiersza, współczesne linie bez zmian. Wybór punktu w całej aplikacji. Ta sama próba progów, dopiero potem pełny trening.
3. Współczesna część „dobor” pochodzi z jednego serwisu, tego samego co trening. Tam pierwszy nowy remisuje w liczbach (1097 wobec 1105), a na dokumentach oceny z innych serwisów przegrywa o 11%. Do następnej próby potrzebne są czyste współczesne źródła spoza Biblioteki Nauki.
4. Modelu polskiego nadal nie zaczynać.

### Ograniczenia

- Starych dokumentów „dobor” jest mało: 16 angielskich (397 liczb) i 13 polskich (90 liczb). Na połowie „w” to 6 i 5 dokumentów z 15 i 10 dodanymi liczbami w obecnym modelu, więc kolejność punktów na czele tabeli jest niepewna.
- 4 fragmenty współczesne angielskie mają rozbity wzorzec i są pominięte tak samo u wszystkich modeli.
- Obecny model mógł widzieć część dokumentów „dobor” w swoim treningu, a punkt pierwszego nowego wybrano na liniach z tych samych dzieł.
- Dane próby to artefakt „razem” z przebiegu 52554799386, po zielonej bramce W5, W6 i licencji. Śmieci powstają wyłącznie z tych samych linii.

### Powtórzenie

`diag.conf` → `diag_liczby.yml` (ocena w aplikacji), `proba.conf` → `proba_eng.yml` (próba z migawkami), `ocena_eng.conf` → `ocena_eng.yml` (dokumenty oceny samym `eng`), `skrypty/wybor_punktu.py` (zasada wyboru). Migawki: wydanie „modele”, `model_eng_diag1-{K,S,L,SL}.tar.enc`, zaszyfrowane.

---

# Pierwsze podejście (29.12.2026)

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

**Porównanie obejmuje 1113 z 1126 dokumentów.** Stare: 790 z 790. Współczesne: 323 z 336; 13 pominięto tak samo we wszystkich trzech modelach. Przyczyna ≈ rozbity wzorzec (miara znaków albo wyrazów bez wartości); nie wykluczono powtórzonego identyfikatora ❓. Powtórka samym `eng` pomija tak samo 8 z 158 współczesnych angielskich, więc z tych 13 ≈ 8 jest angielskich i 5 polskich.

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

**Sprawdzone 30.12, wynik na górze pliku.** Lista zostaje jako zapis tego, co planowano.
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
