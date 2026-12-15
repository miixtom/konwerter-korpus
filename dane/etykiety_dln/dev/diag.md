# Etykiety nagłówków reguł (wzorzec.py) vs ramki DocLayNet

Dokumentów 83, stron 720; nagłówków wzorcowych 778, z reguł 876.
**Ogółem: P 0.533 • R 0.600 • F1 0.565** (TP 467, FP 409, FN 311)

| Kategoria DocLayNet | P | R | F1 | wzorc. nagł. |
|---|---|---|---|---|
| manuals | 0.700 | 0.896 | 0.786 | 336 |
| financial_reports | 0.387 | 0.372 | 0.380 | 239 |
| patents | 0.356 | 0.379 | 0.368 | 203 |
| laws_and_regulations | 0.000 | 0.000 | 0.000 | 0 |

Poziom na dopasowanych parach: zgodny 206/467 (44.1%) — poziom DocLayNet też z rangi stopnia (dln_b.py), więc to zgodność dwóch heurystyk, nie prawda.

**Fałszywe nagłówki reguł — rola wg ramek DocLayNet:** tekst 145, ilustracja 94, tabela 72, pagina 59, poza 23, podpis 8, lista 7, wzor 1

**Pominięte nagłówki — jak oznaczyły je reguły:** tekst 300, lista 7, podpis 4

**Typografia pominiętych:** jak tekst (bez sygnału typografii) 135, pogrubiony 102, większy stopień 74

**Pominięte — przyczyna odrzucenia przez reguły (WZ_DIAG):** styl 184, mala_litera 48, blok>3 23, brak_liter 18, nie_pierwszy 7, brak_liter+numer 6, lista_num 6, podpis 4, brak_liter+dlugi 3, dlugi 3, blok>3+mala_litera 2, koniec_znak 2, styl+brak_liter+numer 2, styl+brak_liter 1, lista 1

Przykłady (≤ 3):
- fn:lista: (a) Cost and Valuation | (b) Depreciation | 16. RECONCILIATION OF CANADIAN GAAP TO U.S. GAAP
- fn:podpis: Figure 11-18   Customer Network Settings | Table of Contents | TABLE 4 - ALLOCATION OF THE ALLOWANCE FOR LOAN LOSSES
- fn:tekst: 7 | pullSource.sh | barBuild.sh
- fp:ilustracja: Functions | Multi-Cloud Deployment | Bare Metal
- fp:lista: Troubleshooting | 1. Montauban Hospital, Montauban, France | 2. Maricopa County, Jail Expansion Program, Phoenix, Arizona
- fp:pagina: 8456TOC.fm | 8456spec.fm | 8456ch_RAS.fm
- fp:podpis: Tableau 1 | Tableau 2 | Managing Director, Bob Thorn, and Chief Financial Officer, Peter Birtl
- fp:poza: Front cover | Front cover | CHECKLIST
- fp:tabela: D Copyright | Index | Keyword
- fp:tekst: Bertrand Dufrasne | Gabor Andorko | Sherri Brunson
- fp:wzor: Change"
