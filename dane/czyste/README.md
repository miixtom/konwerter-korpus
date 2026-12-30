# Czyste źródła do treningu (same metadane, bez treści)

- `lista.jsonl`: 775 PDF z Biblioteki Nauki (377 polskich, 398 angielskich), CC BY, pobrane i sprawdzone 29.12.2026: sumy SHA-256 i SHA-1, strony, linie, język, brak zapisu sprzecznego z CC BY.
- `*.kand.jsonl`: kandydaci według metadanych; plik jeszcze niepobrany, sumę dopisze pobieranie. OAPEN: serwer odpowiadał błędem 503.
- `*.stat.json`: ile dokumentów według licencji. `*.spr.json`: ile plików przyjęto i dlaczego resztę odrzucono.

Każdy wpis przechodzi `skrypty/licencje.py`, a całość `python3 skrypty/rozlacznosc.py dane/czyste/lista.jsonl dane/czyste/*.kand.jsonl` (W6).
Wolne Lektury: tylko tekst utworu z domeny publicznej, bez przypisów i opracowania (mają wolną licencję typu SA).
Project Gutenberg: domena publiczna w USA i wszyscy twórcy zmarli do 1955 r.; teksty pobierać z serwera lustrzanego, bez nagłówka i nazwy PG.
CC BY wymaga podania autora: lista autorów powstaje z tych plików.
29.12.2026: kontrola W6 pomijała wpisy „Indeks:”/„Index:” z zestawu oceny; po poprawce usunięto 102 skany z Wikiźródeł i 1 książkę z Gutenberga. Po zmianie zestawu oceny: `python3 skrypty/czyste_zrodla.py filtruj dane/czyste`.
- `linie/`: rejestr 1217 dokumentów, z których powstały archiwa `czyste_linie_*`, ich sumy, liczby i czcionki. `HIPOTEZA-ENG.md`: progi przed treningiem. `WYNIK-ENG.md`: wynik. `trening/`: liczby z prób i testu.
- Uruchamianie: `czyste.conf` (dane), `trening_czysty.conf` (trening), `k8_wynik.conf` (podsumowanie oceny; `<znacznik>_<numer przebiegu>`, a dla wyników sprzed 30.12 sam znacznik); działają po wypchnięciu na gałąź wpisaną w przepływie.
- `lista_dobor2.jsonl`: współczesne angielskie spoza Biblioteki Nauki, tylko do oceny „dobor”, nigdy do treningu. Kandydatów daje `skrypty/zrodla_dobor2.py`, sprawdza `czyste_zrodla.py sprawdz`. OAPEN i Europe PMC nie oddają plików programom (30.12.2026).
- `dobor_stare2.jsonl`: 56 starych książek z oceny drugiej krótkiej próby (28 angielskich, 28 polskich). Odtąd zawsze część „dobor”: `czyste_linie.podzial` nie wpuści ich do treningu, także innych tomów tego dzieła.
