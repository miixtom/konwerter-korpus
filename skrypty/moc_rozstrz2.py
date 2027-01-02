#!/usr/bin/env python3
"""Próba rozstrzygająca, wersja 2: jak często zasada przepuszcza model lepszy, równy i gorszy. moc_rozstrz2.py [powtórzeń]
Dane: dane/czyste/ocena/dobor_SG_dok.tsv (158 prawdziwych skanów, osiem modeli S i G wobec obecnego). Model „równy”: w każdym dokumencie losowo zamieniamy wyniki obu modeli, więc prawdziwa różnica wynosi zero w każdej mierze.
Szkoda: dodatkowe błędy (Poisson) proporcjonalne do błędów obecnego modelu. Warunki liczy rozstrzygnij.py, ten sam kod co w próbie."""
import collections, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rozstrzygnij import GRUPY, werdykt
N = dict(zip(GRUPY, (203, 103, 84))); M = [x + y for x in "GS" for y in "abcd"]; g0 = np.random.default_rng(11); sklad = np.random.default_rng(12); B = int((sys.argv + ["400"])[1])
D = collections.defaultdict(dict)
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../dane/czyste/ocena/dobor_SG_dok.tsv"), encoding="utf-8"):
    _, m, g, i, ln, ld, lg, lm, lb, b = l.rstrip("\n").split("\t"); D[m, g][i] = (int(lb), float(b), int(lg), int(lm))


def pary(m, g):
    a = np.array([[*D["obecny", g][i], *D[m, g][i]] for i in sorted(D["obecny", g])], float)
    return a[:, [0, 1, 4, 5, 2, 3, 6, 7]]


def dodaj(a, ile, g):
    """Sztuczne błędy dzielimy wg udziału rodzajów u obecnego w danej grupie.
    Osobne ziarno zachowuje te same dokumenty i sumy co w symulacji sprzed 5c."""
    o = np.array(list(D["obecny", g].values())).sum(axis=0)
    p = o[2:4] / o[0]
    a[:, 6:8] += sklad.multinomial(ile.astype(int), [*p, 1 - sum(p)])[:, :2]
    a[:, 2] += ile


def proba(rownaj, szkoda, slowa=0.0, skupiona={}, zaslona={}):
    """Jedno losowanie zestawu: rownaj = grupy bez prawdziwej różnicy, szkoda = {grupa: dodatkowy udział błędów}, slowa = prawdziwa strata wyrazów w tych grupach."""
    m = M[g0.integers(len(M))]; P = {}
    for g in GRUPY:
        a = pary(m, g); a = a[g0.integers(0, len(a), N[g])]
        if g in rownaj:
            z = g0.random(len(a)) < 0.5
            a[z] = a[z][:, [2, 3, 0, 1, 6, 7, 4, 5]]
        if g in szkoda:
            dodaj(a, g0.poisson(szkoda[g] * np.maximum(a[:, 0], 0.5)), g)
            a[:, 3] -= slowa
        if skupiona.get(g):
            dodaj(a, np.round(skupiona[g] * np.where(a[:, 0] >= 10, a[:, 0], 0)), g)
        if zaslona.get(g):
            t = (a[:, 0] + a[:, 2]) / 2 >= 10
            a[t, 2] = a[t, 0]
            a[t, 6:8] = a[t, 4:6]
            dodaj(a, np.where(t, np.round((1 + zaslona[g]) * a[:, 0]) - a[:, 0], 0), g)
        P[g] = a
    return P


def pokrycie(B):
    """Czy przedziały 95% mylą się najwyżej w ok. 5%: prawdziwa szkoda ustawiona dokładnie na granicy warunku, więc każde ✓ to pomyłka."""
    import rozstrzygnij as R
    print("warunek | grupa | pomyłek przy prawdziwej wartości dokładnie na granicy (oczekiwane 5%)")
    for g in GRUPY:
        C = collections.Counter(); A = {m: pary(m, g) for m in M}
        for _ in range(B):
            a = A[M[g0.integers(len(M))]]; x = a[g0.integers(0, len(a), N[g])]
            d = np.log((a[:, 2] + R.PLUS) / (a[:, 0] + R.PLUS)); y = np.log((x[:, 2] + R.PLUS) / (x[:, 0] + R.PLUS)) - d.mean() + np.log(R.GR); C["1"] += R.stan(y.mean(), y.std(ddof=1) / len(y) ** 0.5, np.log(R.GR)) == "✓"
            t = R.trudne(a[:, 0], a[:, 2])[0]; z, se = R.trudne(x[:, 0], x[:, 2]); C["2b"] += R.stan(z - t + np.log(R.GR_GRUPY), se, np.log(R.GR_GRUPY)) == "✓"
            v = x[:, 3] - x[:, 1] - (a[:, 3] - a[:, 1]).mean() + R.WYR; C["3"] += R.stan(v.mean(), v.std(ddof=1) / len(v) ** 0.5, R.WYR, False) == "✓"
        print(" ; ".join(f"{k} | {g} | {100 * v / B:.1f}%" for k, v in sorted(C.items())))


if __name__ == "__main__":
    pokrycie(5 * B)
    W = set(GRUPY); S = [("jak w próbie S i G", set(), {}, 0), ("równy obecnemu", W, {}, 0)] + [(f"gorszy o {h:.0%} wszędzie", W, {g: h for g in W}, 0) for h in (0.05, 0.1, 0.2, 0.3)]
    S += [(f"lepszy, ale {g} gorsze o {h:.0%}", {g}, {g: h}, 0) for g in GRUPY for h in (0.1, 0.2)] + [("błędy równe, wyrazy −0,3 pkt", W, {g: 0 for g in W}, 0.3), ("błędy równe, wyrazy −0,5 pkt", W, {g: 0 for g in W}, 0.5)]
    print("model | przyjęty | odrzucony | nierozstrzygnięty | który warunek najczęściej blokuje")
    S = [(*x, {}, {}) for x in S] + [(f"lepszy, ale w {g} trudne dzieła (≥ 10 błędów) gorsze o {h:.0%}", {g}, {}, 0, {g: h}, {}) for g in GRUPY for h in (0.2, 0.3)] + [(f"lepszy, także w łatwych z {g}, ale wszystkie trudne tam gorsze o {h:.0%}", set(), {}, 0, {}, {g: h}) for g in GRUPY for h in (0.2, 0.3)]
    for n, r, h, s, sk, za in S:
        C = collections.Counter(); K = collections.Counter()
        for _ in range(B):
            w, L = werdykt(proba(r, h, s, sk, za)); C[w] += 1; K.update(x[0] for x in L if x[1] != "✓")
        print(n, "|", " | ".join(f"{100 * C[x] / B:.0f}%" for x in ("PRZYJĘTY", "ODRZUCONY", "NIEROZSTRZYGNIĘTY")), "|", ", ".join(f"{k} {100 * v / B:.0f}%" for k, v in K.most_common(3)))
