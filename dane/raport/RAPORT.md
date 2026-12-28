# Raport z korpusu: 1.66.0 wobec 1.65.0

**Wynik: ⛔ SPADEK**

- Nowa: 1.66.0, SHA 0359338494 • poprzednia: 1.65.0, SHA ba829f039f • miary: SHA a788eda39d
- Zestaw: roboczy (dev), pełny, książek 40, policzonych w obu wersjach 40, stron 5165
- O1: 4/6 progów na średnich (paginy3, listy2) • przebieg: https://github.com/miixtom/konwerter-korpus/actions/runs/52386798153

| Miara | 1.65.0 | 1.66.0 | Cel | Książek w celu | Bez wyniku |
|---|---:|---:|---:|---:|---:|
| O2 nagłówki (nag_F1) | 0,8687 | 0,8810 | ≥ 0,90 | 23/40 | 0 |
| O3 poziomy (poziom) | 0,9458 | 0,9458 | ≥ 0,85 | 36/40 | 0 |
| O4 menu czytnika (nav_link) | 0,9571 | 0,9571 | ≥ 0,90 | 36/40 | 0 |
| O4 spis drukowany (druk_link) | 0,9494 | 0,9494 | ≥ 0,90 | 33/36 | 4 |
| O5 paginy (paginy3) | 0,0079 | 0,0077 | ≤ 0,01 | 27/37 | 3 |
| O6 listy (listy2) | 0,6346 | 0,6346 | ≥ 0,90 | 4/37 | 3 |
| O7 tekst (bow_F1) | 0,9818 | 0,9818 | bez spadku | 32/40 | 0 |

## Spadki, które blokują: 1
- O2 nagłówki (nag_F1): B606_pl 0,6419 → 0,6048
Drobne spadki książek (poniżej 0,03, nie blokują): 11. O2 nagłówki (nag_F1): B206_pl 0,8571 → 0,8475; O2 nagłówki (nag_F1): B210_en 0,9492 → 0,9481; O2 nagłówki (nag_F1): B508_pl 0,6253 → 0,6220

## Największe grupy błędów w 1.66.0 (miary poniżej celu)

| Miara | Przyczyna | Wystąpień | Książek | Zysk najwyżej |
|---|---|---:|---:|---:|
| O6 listy | złamany wiersz („r.”, „s.”, „mi.”) jako punkt listy | 338 | 32 | +12,0 pkt |
| O2 nagłówki | tabela lub rysunek jako nagłówek | 122 | 20 | +2,3 pkt |
| O6 listy | tabela lub rysunek jako lista | 159 | 19 | +2,2 pkt |
| O6 listy | lista jako akapit | 104 | 14 | +1,5 pkt |
| O2 nagłówki | tekst jako nagłówek | 55 | 15 | +0,6 pkt |
| O6 listy | brak w tekście | 189 | 7 | +0,5 pkt |

**Największa do naprawy: O6 listy, złamany wiersz („r.”, „s.”, „mi.”) jako punkt listy.** Wystąpień: 338, książek: 32, zysk najwyżej 12,0 pkt średniej. Przykłady:
- B601_pl, s. 35: „r faktycznie kierowany przez ministra”
- B605_pl, s. 25: „r w anglii”
- B501_pl, s. 18: „mi troszczyła się o ich”
W miarach, które są już w celu, największa: O4 menu czytnika, brak tytułu w spisie (wystąpień: 36, +3,8 pkt).

## Czego nie policzono
- Książki: brak braków
- Strony bez warstwy tekstowej (nie da się ocenić): 63: B005_pl s. 1, 5, 7, 91 i 4 innych; B403_pl s. 2, 6, 16, 68 i 4 innych; B510_pl s. 1, 19, 21, 45 i 3 innych; B101_pl s. 1, 3, 150, 152
- Strony, których tekst prawie zniknął z wyniku: 28: B001_pl s. 33, 56, 131, 141; B107_pl s. 46, 66, 129; B210_en s. 94, 95, 96, 97 i 9 innych; B309_pl s. 115

Uwagi: O2 i O6 mają przyczyny oszacowane z ręcznie oznaczonej próbki #337, zysk O6 liczony na `listy3`. O7 nie ma podziału na przyczyny.
„Bez wyniku” obejmuje też książki, których miara nie dotyczy (np. bez drukowanego spisu); książki z awarią są wymienione wyżej.
Zysk to pułap przy bezbłędnej naprawie całej grupy. Raport nie obejmuje DOCX, skanów, wyglądu ani telefonu.
