#!/usr/bin/env python3
"""Wybór modelu do próby rozstrzygającej według HIPOTEZA-ENG.md, „Pełny trening przepisu S”: wybor_modelu.py <wyniki „dobor”> <wyniki skanów XX> <kandydaci po przecinku>.
Kandydat przechodzi pięć progów próby S i G, liczonych dla jednego modelu. Wygrywa najniższa średnia stosunków błędów w trzech grupach prawdziwych skanów. Kod 1: dane niepełne."""
import sys
from statistics import mean
from podsumuj_duzy import wczytaj
from wybor_przepisu import XX, prog5, progi, suma


def prawdziwe(D, X, m):
    return {n: suma(K, m, g) / max(1, suma(K, "obecny", g)) for K, g, n in ((D, "stare ang.", "stare ang."), (D, "stare pol.", "stare pol."), (X, XX, "XX"))}


def main():
    D, MD = wczytaj(sys.argv[1], None); X, MX = wczytaj(sys.argv[2], None); ok = {}
    for m in MD:
        if m == "obecny": continue
        if m not in MX: sys.exit(f"NIEPEŁNE: {m} bez wyniku na skanach XX")
        r = prawdziwe(D, X, m); print(f"{m}: prawdziwe skany {mean(r.values()):.3f} (" + ", ".join(f"{k} {v:.3f}" for k, v in r.items()) + ")")
        W = progi(D, [m]) + [(lambda x: (x[0], "5. " + x[1]))(prog5(X, [m]))]
        for w, t in W: print("  ", "✓" if w else "✗", t)
        if m in sys.argv[3].split(",") and all(w[0] for w in W): ok[m] = mean(r.values())
    brak = set(sys.argv[3].split(",")) - set(MD)
    if brak: sys.exit("NIEPEŁNE: brak kandydatów " + ", ".join(sorted(brak)))
    print("WYBÓR:", min(ok, key=ok.get) if ok else "żaden kandydat nie spełnia progów")


if __name__ == "__main__": main()
