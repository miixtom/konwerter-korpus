# Porównanie BN na wspólnych wejściach

Przepływ porownanie_bn.yml reaguje na paczkę na gałęzi codex/pomiar-bn.
Używa wyłącznie zestawu oceny z dane/ocena_bn.txt. Na ośmiu runnerach pobiera po
dziesięć PDF i tworzy po jednym wzorcu na książkę. Uruchamia obie wersje harnessu
oraz ocena_struktury.py z ae914a2 bez trzeciego argumentu (miarka v2).

Paczka narzedzia-p2.tar.xz.aes i narzedzia-p2.klucz mają format narzedzia-p
z narzedzia-b. Zawierają wyłącznie narzędzia pomiarowe, bez książek.
Wymagane ścieżki w paczce dodatkowej to port/v1482/before i port/v1482/after
(klasy JVM), roles, korpus/run_k.py i struktura/wzorzec.py. Nie przechowujemy
paczki eksperymentu na main. Plik wariant_bn.txt wybiera standard (dwa harnessy)
lub tabele (ten sam harness after, progi bazowe 90 i 85).

Po zakończeniu pobierz osiem artefaktów do osobnego katalogu i uruchom:

    gh run download RUN_ID -D wynik
    python3 skrypty/ocena_ksiazek/raport_bn.py wynik

Wartości średnie dotyczą par, dla których istnieje dana miara po obu stronach.
Pliki diff porównują kolejność i liczność tokenów tekstowych EPUB i DOCX
z zachowaniem interpunkcji. Pomijają odstępy. Nie dowodzą kompletności grafiki,
formatowania ani poprawności OCR. Każdy ubytek lub zmiana kolejności wymaga oceny.
