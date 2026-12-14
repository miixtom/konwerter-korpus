# Przewodnik recenzji — konwerter-korpus

Odpowiadaj po polsku, zwięźle. Każda uwaga: ryzyko jednym zdaniem, konkretny kontrprzykład (wejście → oczekiwany wynik → co zrobi kod), propozycja poprawki. Bez uwag o stylu i nazwach zmiennych.

## Kontekst
Repozytorium publiczne: dane treningowe i pomiary modelu ról wierszy (nagłówek, poziom, pagina, lista, podpis, przypis) dla aplikacji KonwerterPDF (PDF/skan → EPUB/DOCX). Ciężkie obliczenia w GitHub Actions na darmowych minutach.

## Co sprawdzać najpierw (warunki konieczne)
1. **Prywatność (W5):** żadne książki użytkownika ani dane prywatne nie mogą trafić do repo, wydań, artefaktów, logów ani treningu. Przepływ w tym publicznym repo nie może dostawać tokenu do repozytoriów prywatnych.
2. **Rozłączność:** zestaw oceny nigdy nie trafia do treningu (strażnik Z2).
3. **Niezmienniki treści (W4):** zmiana nie może zmieniać liczb, przeczeń, nazw ani jednostek w tekście.
4. **Kompletność (W3):** żadna strona ani wiersz nie znika po cichu; brak raportu przebiegu to błąd (Z0).
5. **Sekrety:** tylko przez GitHub Secrets; nic w logach. Akcje zewnętrzne przypięte do pełnego SHA.

## Potem
- Wyzwalacze przepływów: push na `ccr-*` i `struktura-b` uruchamia długie przebiegi — zwróć uwagę, czy zmiana nie uruchomi ich niepotrzebnie.
- Pomiar: decyzje na średniej z 3 foldów, nie na jednym; porównania tylko na tych samych danych.
- Równoważność optymalizacji: przyspieszenie nie może zmienić wyniku (remisy w `argmax`, kolejność).
- Odporność: ponowienia sieci, częściowe awarie, puste wejście, limity API GitHuba (1000 plików na wydanie).
