# Raport z korpusu

`RAPORT.md`: ostatni pełny raport (do 60 wierszy), dwie wersje aplikacji na tych samych 40 publicznych książkach roboczych. `<wersja>.tsv`: miary każdej książki.
`zestaw.tsv`: identyfikator, rekord OAI Biblioteki Nauki, SHA-256 PDF, liczba stron. Zamrożonego testu tu nie ma i nie wolno go dopisać.

Uruchomienie: zmiana `raport.conf` (push) albo Actions → „Raport z korpusu” → Run workflow. Bez zegara.
Wynik: zielony = bez spadków; czerwony = spadek albo niepełny pomiar (przyczyna w raporcie). Przy próbie negatywnej zielony = spadek wykryto.

Nowa wersja: w KonwerterPDF `tests/korpus/struktura/pakuj_raport.sh`, potem trzy pliki z wyjścia na gałąź `raport-narzedzia` (jeden commit, zaszyfrowane).
Kod aplikacji i skrypty miar są tylko w tej zaszyfrowanej paczce. Dziennik pokazuje najwyżej nazwę wyjątku.
