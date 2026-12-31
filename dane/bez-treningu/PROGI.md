# Trzy drogi bez treningu: warianty i progi (zapisane 31.12.2026, przed pomiarem)

Zlecenie: KonwerterPDF #387, punkt 6. Model OCR bez zmian, zmienia się tylko obraz przed odczytem albo wiersze po odczycie. Każda droga osobno, wobec obecnej aplikacji, na tych samych dokumentach „dobor” co trzecie doświadczenie.

| Wariant | Co robi |
|---|---|
| T1 | wyrównuje tło i kontrast na każdej stronie |
| T2 | to samo, tylko na stronach bladych: papier jaśniejszy od najciemniejszych 10% tuszu o mniej niż 170 (zwykłe skany: co najmniej 196) |
| W1 | usuwa każdy wiersz z cyfrą, w którym nie ma wyrazu z 3 literami |
| W2 | jak W1, ale zostawia wiersze z samych cyfr i znaków używanych w liczbach |
| Z | „o,630” → „0,630”: samotne „o” przed przecinkiem i 2–3 cyframi |

Grupy: stare ang., stare pol., współczesne ang. BN, współczesne ang. spoza BN. „Stosunek” to średnia po grupach: błędy w liczbach wariantu przez błędy obecnej aplikacji.

**Bez szkody (wszystkie warianty):** w żadnej grupie wyrazy nie spadają o więcej niż 0,05 pkt, a błędy w liczbach nie rosną o więcej niż 1%.

**Zysk:**
- T1, T2: stosunek najwyżej 1,00 i w co najmniej jednej grupie wyrazy lepsze o co najmniej 0,20 pkt.
- W1, W2: stosunek najwyżej 0,98 i co najmniej 4 usunięte błędne liczby na każdą zgubioną prawdziwą.
- Z: mniej błędów w liczbach łącznie i w żadnym dokumencie więcej niż teraz.

Wariant spełnia progi tylko wtedy, gdy ma zysk i nie szkodzi. Gdy spełniają je oba z pary (T albo W), dalej idzie ten z niższym stosunkiem. Progów po wyniku nie zmieniamy.

**Co oznacza spełnienie:** zgodę na zmianę w aplikacji i osobną kontrolę (75 skanów, zeszyty, telefon), nie wdrożenie. Dokumenty „dobor” były już oglądane, więc wynik nie jest niezależnym dowodem.
