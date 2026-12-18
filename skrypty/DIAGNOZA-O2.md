# Porównanie BN i par

Na gałęzi codex/g2b-diagnoza plik proba_o2.txt z numerem ukończonego przebiegu
pozwala ponownie pobrać wiersze z publicznych źródeł, bez ponawiania treningu.
Wymaga dostępnych artefaktów (7 dni). Wartość pelny uruchamia obliczenia od początku.
Oba kierunki liczą O2 z sumy prawdopodobieństw nag1–3. Próg pochodzi z walidacji.
W pred zapisujemy klasę o największym prawdopodobieństwie z wybranej grupy.

Plik rozbieznosci.jsonl zawiera wszystkie błędy testu tego foldu. W pliku proba.jsonl
są tylko przykłady z jednoznacznym kandydatem z warstwy tekstowej PDF. Pole tekst_pdf
jest przybliżeniem, oryginalnego tekstu OCR w danych cech nie ma. Próbka preferuje
różne dokumenty oraz równą liczbę błędów w obie strony. Nie szacujemy na niej częstości.
Próbki do przeglądu nie służą do uczenia. Trening modelu aplikacji bez zmian.
