# Trening eng na czystych danych: hipoteza i progi (zapisane 29.12.2026, przed treningiem)

**Hipoteza.** Oficjalny model douczony na ok. 25–30 tys. czystych linii (stare i współczesne po równo) dorówna obecnemu, mimo 8–10 razy mniejszych danych, bo obecny zyskał głównie na alfabecie (– ’ “ … ° ± ×, polskie litery), a nie na liczbie linii.

**Progi na liniach testowych** (int8, te same linie, obie grupy angielskie osobno):
1. Lepszy od oficjalnego: błąd znaków niższy w obu grupach.
2. Nie gorszy od obecnego o więcej niż 0,3 pkt błędu znaków w żadnej grupie.
3. Liczby: nie więcej zgubionych i zmienionych niż w obecnym, w sumie obu grup.

Spełnione 1–3: porównanie w całej aplikacji; tam próg z planu (najwyżej 0,3 pkt zgodności wyrazów gorzej, nie więcej błędów w liczbach). Niespełnione: wykaz rodzajów znaków, w których nowy przegrywa, i najwyżej jeden kolejny pełny trening w tym zadaniu.

**Krótka próba** (45 min, krok uczenia 0,001 i 0,0003) wybiera krok według części „dobor”, nie według testu.

**Zastrzeżenia.** Obecny model mógł widzieć część tych dokumentów w swoim treningu (te same serwisy), więc porównanie może go faworyzować, nie nowy. Linie testowe przeszły luźną kontrolę zgodności z odczytem oficjalnego modelu (0,6), a linie ze starych druków także dopasowanie tym modelem, co lekko faworyzuje oficjalny.
