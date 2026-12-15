# Etykiety nagłówków reguł (wzorzec.py) vs ramki DocLayNet

Dokumentów 78, stron 720; nagłówków wzorcowych 1430, z reguł 1171.
**Ogółem: P 0.698 • R 0.571 • F1 0.628** (TP 817, FP 354, FN 613)

| Kategoria DocLayNet | P | R | F1 | wzorc. nagł. |
|---|---|---|---|---|
| financial_reports | 0.653 | 0.504 | 0.569 | 680 |
| government_tenders | 0.697 | 0.824 | 0.755 | 432 |
| laws_and_regulations | 0.882 | 0.321 | 0.470 | 234 |
| scientific_articles | 0.860 | 0.512 | 0.642 | 84 |

Poziom na dopasowanych parach: zgodny 430/817 (52.6%) — poziom DocLayNet też z rangi stopnia (dln_b.py), więc to zgodność dwóch heurystyk, nie prawda.

**Fałszywe nagłówki reguł — rola wg ramek DocLayNet:** tabela 148, tekst 86, pagina 30, nag 30, ilustracja 28, lista 23, poza 6, podpis 3

**Pominięte nagłówki — jak oznaczyły je reguły:** tekst 566, lista 24, pagina 12, nag 6, podpis 5

**Typografia pominiętych:** pogrubiony 343, jak tekst (bez sygnału typografii) 229, większy stopień 41

Przykłady (≤ 3):
- fn:lista: (d) Income Tax | (a) Goodwill | (b) Share-based compensation benefits
- fn:nag: JULY 04 | THE COMPANY'S APPROACH TO ESTABLISHING AN EFFECTIVE SYSTEM OF CORPORAT | Other income (expense), net
- fn:pagina: Notes to Financial Statements | NOTES TO CONSOLIDATED FINANCIAL STATEMENTS | NOTES TO CONSOLIDATED FINANCIAL STATEMENTS
- fn:podpis: Exhibit 32 | Table of Contents | TABLE OF CONTENTS
- fn:tekst: Other Routing | Precision Runway Monitor (PRM) | PRM Radar
- fp:ilustracja: PFD depicts flying straight and level | HDG | 1.0 NM
- fp:lista: 2.  Summary of significant accounting policies continued | II.10.1. | II.10.2.
- fp:nag: Experiment and Modelling | Distribution for Unknown Functions | 33% to $1.12 billion
- fp:pagina: CORPORATE AND SHAREHOLDER INFORMATION | NOTES | NOTES
- fp:podpis: RAY ELLIOTT | Gas Distribution Volume of Gas Distributed | Gas Distribution Number of Active
- fp:poza: Pitch attitude nose-low right turn | SAUL CENTERS, INC. | MD&A
- fp:tabela: Sales to external customers Inter-segment sales | Total sales revenue Other revenue | Total segment revenue
- fp:tekst: Change 1 January 30, 2020 | DO NOT DESTROY BASIC DATED | 3. Flight  Plan.
