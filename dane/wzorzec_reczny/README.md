# D3. Wzorzec nawigacyjny K5

Dziesięć ID ustalonych w dane/k5/d3.txt. TSV ma poziom, stronę PDF od 1 i tekst.
Decyzje ręczne na podstawie [źródeł](https://github.com/miixtom/konwerter-korpus/actions/runs/50458973777)
przed obejrzeniem wyników konwertera. Jeden przeglądający. Zakładki, spis, typografia i struktura EPUB
są propozycjami, nie rozstrzygają samodzielnie. Ocena dotyczy struktury, nie składu stron.
Zostają tytuł właściwy, tytuły części, sekcji i rozdziałów, samodzielnych utworów, wykazów i aneksów.
Nie liczymy powtórzeń tytułu, wpisów w spisie, mówców, podpisów, wierszy wyróżnionych
w środku wypowiedzi, nazwisk autorów i redakcji, adresów wydawcy ani boilerplate licencji.

PG (Project Gutenberg, numery w nazwach plików, teksty angielskie, źródło EPUB z listy par fecbfb7).
We wszystkich pięciu usunięto nagłówek serwisu i tytuł standardowej licencji. W 7773 przywrócono H1
zamiast H3 tytułu. W 41836 odrzucono reklamę serii, zachowano wykaz ilustracji. W 44147 usunięto
autora, ilustratora, informacje wydawnicze i napis końcowy. W 68364 pominięto notę transkrypcji.
W 49673 zachowano również podział wewnątrz publikowanego w odcinkach utworu.

BN (identyfikatory OAI w dane/k5/bn.tsv). W B102, B602, B604 i B706 potwierdzono hierarchię
zakładek, dodano tytuły i spis. W B602 dodano trzy części bibliografii, odrzucono wiersze cytowań.
W B604 poprawiono uszkodzone znaki na podstawie zakładek i dodano śródtytuł ze strony 14.
W B706 odtworzono strony 66 i 67 ze spisu i kolejności wierszy mimo błędnego kodowania.
W B509 połączono łamane tytuły, pominięto powtórzenie z okładki i s. 26, nazwy szkół przy
przykładach, nazwiska i hasła słownika. Granica między hasłem a sekcją wymaga drugiej opinii.
