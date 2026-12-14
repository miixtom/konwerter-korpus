# Zasady pracy w konwerter-korpus

Stosuj regułę generalną i podział ról z `CLAUDE.md` i `AGENTS.md` projektu
`miixtom/KonwerterPDF`. Claude koordynuje pracę, Codex wykonuje zlecone zadania
i przeglądy. Zmiany w tym pliku zatwierdza i scala użytkownik.

## Gałęzie i przepływy

- Pracuj na gałęzi zadania (`codex/<opis>` albo `claude/<opis>`) i oddaj zmiany
  jako PR. Codex nie pushuje na `main`, `struktura-b`, `klucz-ci` ani na gałęzie
  `ccr-*`. Przed pierwszym pushem sprawdź wyzwalacze w `.github/workflows/`.
- Ciężkie przebiegi uruchamia koordynator zgodnie z planem. W PR podaj cel,
  kryterium ukończenia, wyniki sprawdzeń i odstępstwa z przyczyną i remedium.
- PR zmieniający przepływy lub zasady oznacz `[C]`. Podaj na początku wpływ
  na budżet, ryzyko, sposób cofnięcia i zakres weryfikacji. Przepływy scala się
  według procedury klasy C z `AGENTS.md` projektu KonwerterPDF.

## Dane i prywatność

- Używaj danych z legalnych, publicznych źródeł. Książki użytkownika i inne
  prywatne dane nie mogą trafić do publicznego repozytorium, wydań, artefaktów,
  logów ani treningu. Zestaw oceny pozostaje rozłączny z danymi treningowymi.
- Przechowuj sekrety w GitHub Secrets. W kodzie i dokumentacji używaj nazw
  sekretów. W raportach podawaj zbiorcze wyniki kontroli.
- Stan zadań KonwerterPDF zapisuj we wspólnych `WSPOLPRACA.md` i `HISTORIA.md`.
