#!/usr/bin/env python3
"""Grupa „trudne skany” (dane/czyste/trudne_skany.txt, wybrana przed oceną) osobno, same prawdziwe stare druki (współczesne postarza dawny generator): podsumuj_trudne.py <katalog z wynik_*.json> [podkatalog z dawnymi przebiegami]. Same liczby."""
import os, sys
from statistics import mean
from podsumuj_duzy import wczytaj
from podsumuj_krok import G


def main():
    D, M = wczytaj(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    T = set(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dane", "czyste", "trudne_skany.txt")).read().split())
    I = [(g, i) for g in G for i in D["obecny", g] if i in T and i.startswith("WS-")]; T = {i for i in T if i.startswith("WS-")}; print(f"trudne skany: {len(I)} z {len(T)} dokumentów ma wynik")
    if len(I) < 0.8 * len(T): sys.exit("za mało trudnych dokumentów z wynikiem")
    P = {m: (sum(D[m, g][i]["lb"] for g, i in I), sum(D[m, g][i]["lb"] - D[m, g][i]["ld"] for g, i in I), mean(D[m, g][i]["bow"] - D["obecny", g][i]["bow"] for g, i in I)) for m in M}
    for m in M:
        if m.endswith("a") and m[:-1] + "b" in P: P[m[:-1] + " (średnia a, b)"] = tuple(mean(x) for x in zip(P[m], P[m[:-1] + "b"]))
    print("wariant | błędy w liczbach | w tym zgubione i zmienione | wyrazy wobec obecnego")
    for m, (b, z, w) in sorted(P.items(), key=lambda x: x[1][0]): print(f"{m} | {b:.0f} | {z:.0f} | {w:+.2f}")


if __name__ == "__main__": main()
