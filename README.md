# konwerter-korpus

Narzędzia do budowy bazy testowej i treningowej OCR (stare i nowe druki, polski i angielski) dla aplikacji KonwerterPDF.

- Źródła: Wikiźródła (skany książek z korektą, domena publiczna), Biblioteka Nauki (publikacje w otwartym dostępie).
- Przepływ `Baza`: pobranie → przygotowanie → linie tekstu z obrazem → archiwa.
- Archiwa w wydaniu `dane` są **zaszyfrowane (AES-256)**; repozytorium nie rozpowszechnia treści dokumentów.
- `modele/` — modele Tesseract dotrenowane z tessdata_best (Apache 2.0).
