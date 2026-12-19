# K5 — protokół przed jednorazową oceną

1. SHA-256 ID BN (z sufiksem języka) rosnąco, po 40. OAI sprawdzany po pobraniu.
   Tylko dev do decyzji o parametrach. D1, D2 i D3 nigdy nie są źródłem strojenia.
2. Pary z gałęzi pary, fecbfb7. Kwalifikacja na podstawie wejścia (50458457084).
   Wyłączenie treningu po ID, adresie EPUB i tytule. Sprawdzenie z 52 plikami metadanych
   struktura-p (507 dokumentów) przez skrypty/k5/sprawdz.py. 5 pierwszych z każdej części
   PG i po 3 Pressbooks z największą liczbą bloków z pytajnikiem (pośredni wskaźnik pytań).
   3 pierwsze dramaty Wolnych Lektur dodatkowo do D2. Teksty pozostają w źródłach.
3. D1 liczymy na wszystkich 46 EN i dodatkowo na parach spełniających próg zgodności
   G2b (≥80% wierszy PDF dopasowanych do EPUB, co najmniej 30 książek).
   Kontrola źródeł 50459601715 wykazała niską zgodność części par. Raportujemy oba
   wyniki, bez wymiany książek. Pozycja z EPUB liczona raz, strona pierwszego dopasowania.
   Ograniczenie to pominięcie niedopasowanych pozycji EPUB, zwłaszcza w słabszych parach.
4. Kategorie są wielokrotne. BN wg większości stron. W D2 skany to dodatkowe kopie
   rastrowe 180 dpi trzech publicznych PDF. Nie zwiększają liczebności D1.
   D3 według dane/wzorzec_reczny. Miarka v2 z ręcznym TSV i bez niego.
5. Pomiar testowy z osobnymi katalogami OCR i bez współdzielenia przygotowanych stron.
   Na nieparzystych runnerach nowa wersja pierwsza. Suma czasu przebiegów, maksymalna
   suma RSS procesów z próbek co 100 ms. To porównanie harnessu JVM, nie sterty Androida.
   Wynik dev pierwszej rundy używał GNU time (maksimum pojedynczego procesu).
6. Po rozpakowaniu artefaktów k5-0 itd. w katalogu D uruchomić
   `python3 skrypty/k5/wyniki.py D dev` lub `python3 skrypty/k5/wyniki.py D test`.
   Pominięte nieokreślone miary nie są zerami. Analiza zmian na podstawie *.trace.

Zamrożenie po [drugim dev](https://github.com/miixtom/konwerter-korpus/actions/runs/50460567806).
Identyczne miary struktury w obu kolejnościach (F1 0,896090, R 0,965318, nav_link 0,958292).
Wybór przed szkieletem spisu zachowuje możliwość przywrócenia wpisów. Do testu bez przebudowy
narzędzi od rewizji f572932. Na teście żadnego wariantu alternatywnego ani strojenia.
