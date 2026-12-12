# konwerter-korpus

Narzędzia do budowy bazy testowej i treningowej OCR (stare i nowe druki, polski i angielski) dla aplikacji KonwerterPDF.

- Źródła: Wikiźródła (skany książek z korektą, domena publiczna), Biblioteka Nauki (publikacje w otwartym dostępie).
- Przepływ `Baza`: pobranie → przygotowanie → linie tekstu z obrazem → archiwa.
- Archiwa w wydaniu `dane` są **zaszyfrowane (AES-256)**; repozytorium nie rozpowszechnia treści dokumentów.
- `modele/` — modele Tesseract dotrenowane z tessdata_best (Apache 2.0).

## Konwersja offline na emulatorze

Przepływ `Konwersja offline na emulatorze (W1/W2)` pobiera najnowszy APK z
KonwerterPDF. Używa sekretu `KONWERTERPDF_READ_TOKEN` z dostępem `Contents: read`
do tego repozytorium. APK zostaje w katalogu tymczasowym runnera.

Przepływ sprawdza publikacje co trzy godziny i zapamiętuje zaliczone wydania.
Można go też uruchomić ręcznie lub zdarzeniem `repository_dispatch` z typem
`konwerterpdf-release` wysłanym do tego repozytorium. Przy ręcznym uruchomieniu
opcja `proba_negatywna` symuluje brak komunikatu dla uszkodzonej próbki. Wtedy
przebieg powinien się zakończyć błędem W2 widocznym w podsumowaniu.
