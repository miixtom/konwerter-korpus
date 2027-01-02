#!/usr/bin/env python3
"""Próba rozstrzygająca, wersja 2: jak często zasada przepuszcza model lepszy, równy i gorszy. moc_rozstrz2.py [powtórzeń]
Dane: dane/czyste/ocena/dobor_SG_dok.tsv (158 prawdziwych skanów, osiem modeli S i G wobec obecnego). Model „równy”: w każdym dokumencie losowo zamieniamy wyniki obu modeli, więc prawdziwa różnica wynosi zero w każdej mierze.
Szkoda: dodatkowe błędy (Poisson) proporcjonalne do błędów obecnego modelu. Warunki liczy rozstrzygnij.py, ten sam kod co w próbie."""
import collections, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rozstrzygnij import GRUPY, werdykt
N = dict(zip(GRUPY, (210, 106, 96))); M = [x + y for x in "GS" for y in "abcd"]; g0 = np.random.default_rng(11); B = int((sys.argv + ["400"])[1])
D = collections.defaultdict(dict)
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../dane/czyste/ocena/dobor_SG_dok.tsv"), encoding="utf-8"):
    _, m, g, i, ln, ld, lg, lm, lb, b = l.rstrip("\n").split("\t"); D[m, g][i] = (int(lb), float(b))


def proba(rownaj, szkoda, slowa=0.0):
    """Jedno losowanie zestawu: rownaj = grupy bez prawdziwej różnicy, szkoda = {grupa: dodatkowy udział błędów}, slowa = prawdziwa strata wyrazów w tych grupach."""
    m = M[g0.integers(len(M))]; P = {}
    for g in GRUPY:
        I = sorted(D["obecny", g]); a = np.array([[*D["obecny", g][i], *D[m, g][i]] for i in I], float); a = a[g0.integers(0, len(a), N[g])]
        if g in rownaj: z = g0.random(len(a)) < 0.5; a[z] = a[z][:, [2, 3, 0, 1]]
        if g in szkoda: a[:, 2] += g0.poisson(szkoda[g] * np.maximum(a[:, 0], 0.5)); a[:, 3] -= slowa
        P[g] = a
    return P


if __name__ == "__main__":
    W = set(GRUPY); S = [("jak w próbie S i G", set(), {}, 0), ("równy obecnemu", W, {}, 0)] + [(f"gorszy o {h:.0%} wszędzie", W, {g: h for g in W}, 0) for h in (0.05, 0.1, 0.2, 0.3)]
    S += [(f"lepszy, ale {g} gorsze o {h:.0%}", {g}, {g: h}, 0) for g in GRUPY for h in (0.1, 0.2)] + [("błędy równe, wyrazy −0,3 pkt", W, {g: 0 for g in W}, 0.3), ("błędy równe, wyrazy −0,5 pkt", W, {g: 0 for g in W}, 0.5)]
    print("model | przyjęty | odrzucony | nierozstrzygnięty | który warunek najczęściej blokuje")
    for n, r, h, s in S:
        C = collections.Counter(); K = collections.Counter()
        for _ in range(B):
            w, L = werdykt(proba(r, h, s)); C[w] += 1; K.update(x[0] for x in L if x[1] != "✓")
        print(n, "|", " | ".join(f"{100 * C[x] / B:.0f}%" for x in ("PRZYJĘTY", "ODRZUCONY", "NIEROZSTRZYGNIĘTY")), "|", ", ".join(f"{k} {100 * v / B:.0f}%" for k, v in K.most_common(3)))
