#!/usr/bin/env python3
"""Próba rozstrzygająca: werdykt według HIPOTEZA-ENG.md. rozstrzygnij.py <wyniki starych druków> <wyniki skanów XX> <model> <kontrola czułości>. Kod 1: dane niepełne.
Każdy warunek ma trzy stany: ✓ (dowód, że nie jest gorzej niż granica), ✗ (dowód szkody ponad granicę), ? (nie wiadomo). Przyjęty = same ✓. Odrzucony = choć jeden ✗. Reszta = nierozstrzygnięty, czyli nie zaliczenie.
Granice jednostronne 95% z przybliżenia normalnego po dokumentach; dokument to jedno dzieło."""
import sys
import numpy as np
GRUPY = ["stare ang.", "stare pol.", "XX"]; Z = 1.645; GR = 1.05; WYR = -0.30; PLUS = 2.0
DUZA_L, DUZA_W = 20, 5.0                                        # „duża strata” w dokumencie: o tyle więcej błędów w liczbach albo mniej punktów wyrazów


def stan(x, se, granica, gorzej_gdy_wiecej=True):
    if not gorzej_gdy_wiecej: x, granica = -x, -granica
    return "✓" if x + Z * se <= granica else "✗" if x - Z * se > granica else "?"


def werdykt(P):
    """P: grupa → tablica [błędy obecnego, wyrazy obecnego, błędy nowego, wyrazy nowego] → (słowo, lista warunków (nazwa, stan, opis))."""
    W = []; S = []
    for g in GRUPY:
        o, wo, n, wn = np.asarray(P[g], float).T; k = len(o)
        d = np.log((n + PLUS) / (o + PLUS)); x, se = d.mean(), d.std(ddof=1) / k ** 0.5
        W.append((f"1. typowy dokument, {g}", stan(x, se, np.log(GR)), f"{np.exp(x):.3f} ({np.exp(x - Z * se):.3f} do {np.exp(x + Z * se):.3f})"))
        r = n.sum() / max(1, o.sum()); S.append((r, ((n - r * o) ** 2).sum() ** 0.5 / max(1, o.sum())))
        v = wn - wo; x, se = v.mean(), v.std(ddof=1) / k ** 0.5
        W.append((f"3. wyrazy, {g}", stan(x, se, WYR, False), f"{x:+.2f} ({x - Z * se:+.2f} do {x + Z * se:+.2f})"))
    x, se = np.mean([a for a, _ in S]), sum(b * b for _, b in S) ** 0.5 / len(S)
    W.append(("2. wszystkie błędy, średnia grup", stan(x, se, GR), f"{x:.3f} ({x - Z * se:.3f} do {x + Z * se:.3f}); " + ", ".join(f"{g} {a:.3f}" for g, (a, _) in zip(GRUPY, S))))
    A = np.vstack([P[g] for g in GRUPY]).astype(float); t = ((A[:, 2] - A[:, 0] >= DUZA_L) | (A[:, 1] - A[:, 3] >= DUZA_W)).sum(); z = ((A[:, 0] - A[:, 2] >= DUZA_L) | (A[:, 3] - A[:, 1] >= DUZA_W)).sum(); x, se = (t - z) / len(A), (t + z) ** 0.5 / len(A)
    W.append(("4. duże straty w dokumentach", stan(x, se, 0.02), f"{t} dokumentów dużo gorszych, {z} dużo lepszych, z {len(A)}")); W.sort()
    s = [w[1] for w in W]; return "ODRZUCONY" if "✗" in s else "PRZYJĘTY" if set(s) == {"✓"} else "NIEROZSTRZYGNIĘTY", W


def tablice(D, X, m):
    from wybor_przepisu import XX
    P = {}
    for K, g, n in ((D, "stare ang.", "stare ang."), (D, "stare pol.", "stare pol."), (X, XX, "XX")): P[n] = np.array([[r["lb"], r["bow"], K[m, g][i]["lb"], K[m, g][i]["bow"]] for i, r in sorted(K["obecny", g].items())])
    return P


def main():
    from podsumuj_duzy import wczytaj
    D, MD = wczytaj(sys.argv[1], None); X, MX = wczytaj(sys.argv[2], None); W = {}
    for m in sys.argv[3:5]:
        if m not in MD or m not in MX: sys.exit(f"NIEPEŁNE: brak modelu {m}")
    for m in sys.argv[3:5]:
        P = tablice(D, X, m); n = {g: len(P[g]) for g in GRUPY}
        if any(n[g] < x for g, x in zip(GRUPY, MINIMUM)): sys.exit(f"NIEPEŁNE: dokumentów {n}, potrzeba co najmniej {MINIMUM}")
        if all((a[:, 0] == a[:, 2]).all() and (a[:, 1] == a[:, 3]).all() for a in P.values()): sys.exit(f"NIEPEŁNE: {m} ma te same wyniki co obecny, wczytano zły model")
        W[m], L = werdykt(P); print(f"{m}: {W[m]}   (dokumentów {n})")
        for t, s, o in L: print("  ", s, t, "|", o)
    if W[sys.argv[4]] == "PRZYJĘTY": print("WERDYKT: NIEWAŻNY, kontrola czułości przeszła, więc test nie wykrywa gorszego modelu"); return
    print("WERDYKT:", W[sys.argv[3]])


MINIMUM = (200, 101, 92)                                        # 95% z 210, 106 i 96 dokumentów
if __name__ == "__main__": main()
