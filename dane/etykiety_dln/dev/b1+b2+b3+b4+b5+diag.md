# Etykiety nagłówków reguł (wzorzec.py) vs ramki DocLayNet

Dokumentów 83, stron 720; nagłówków wzorcowych 778, z reguł 1078.
**Ogółem: P 0.553 • R 0.766 • F1 0.642** (TP 596, FP 482, FN 182)

| Kategoria DocLayNet | P | R | F1 | wzorc. nagł. |
|---|---|---|---|---|
| manuals | 0.707 | 0.940 | 0.807 | 336 |
| financial_reports | 0.473 | 0.619 | 0.536 | 239 |
| patents | 0.415 | 0.650 | 0.507 | 203 |
| laws_and_regulations | 0.000 | 0.000 | 0.000 | 0 |

Poziom na dopasowanych parach: zgodny 298/596 (50.0%) — poziom DocLayNet też z rangi stopnia (dln_b.py), więc to zgodność dwóch heurystyk, nie prawda.

**Fałszywe nagłówki reguł — rola wg ramek DocLayNet:** tekst 175, tabela 147, ilustracja 75, pagina 42, lista 13, poza 12, podpis 11, nag 6, wzor 1

**Pominięte nagłówki — jak oznaczyły je reguły:** tekst 166, lista 6, nag 6, podpis 4

**Typografia pominiętych:** jak tekst (bez sygnału typografii) 93, większy stopień 70, pogrubiony 19

**Pominięte — przyczyna odrzucenia przez reguły (WZ_DIAG):** styl 90, mala_litera 20, brak_liter 18, nie_pierwszy 10, grafika 9, brak_liter+numer 6, ? 6, lista_num 5, podpis 4, brak_liter+dlugi 3, dlugi 3, koniec_znak 2, mala_litera+grafika 2, styl+brak_liter+numer 2, styl+brak_liter 1

Przykłady (≤ 3):
- fn:lista: (a) Cost and Valuation | (b) Depreciation | 16. RECONCILIATION OF CANADIAN GAAP TO U.S. GAAP
- fn:nag: (45)  Date  of Patent: | (45)  Date of Patent: | (45)  Date of Patent:
- fn:podpis: Figure 11-18   Customer Network Settings | Table of Contents | TABLE 4 - ALLOCATION OF THE ALLOWANCE FOR LOAN LOSSES
- fn:tekst: 7 | In the subsequent sections of this chapter we primarily focus on the c | B
- fp:ilustracja: RAPPORT DE RECHERCHE INTERNATIONALE | RAPPORT DE RECHERCHE INTERNATIONALE | IIG .
- fp:lista: Troubleshooting | 1. Montauban Hospital, Montauban, France | 2. Maricopa County, Jail Expansion Program, Phoenix, Arizona
- fp:nag: L’INVENTION | RADIATION-SENSITIVE  RESIN COMPOSITION,  RESIST  FILM, PATTERN FORMING | RADIATION-SENSITIVE  RESIN COMPOSITION,  RESIST  FILM, PATTERN FORMATI
- fp:pagina: 8456ch_Physical Planning.fm | Appendix A. Glossary | Appendix D. Copyright
- fp:podpis: Tableau 1 | Tableau 2 | Managing Director, Bob Thorn, and Chief Financial Officer, Peter Birtl
- fp:poza: CHECKLIST | RESPONSIBLE MANAGEMENT | PERFORMANCE EVALUATION
- fp:tabela: D Copyright | Index | Keyword
- fp:tekst: SELECT * FROM PRODUCTS | [USERDB] | Bertrand Dufrasne
- fp:wzor: Change"
