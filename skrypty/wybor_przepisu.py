#!/usr/bin/env python3
"""Werdykt próby S i G dokładnie według HIPOTEZA-ENG.md: wybor_przepisu.py <wyniki „dobor”> <wyniki skanów XX> [przepisy, domyślnie G,S].
Z jednym katalogiem „-” zamiast „dobor” liczy tylko próg 5 (skany XX). Kod 1: dane niepełne."""
import collections, random, sys
from statistics import mean
from podsumuj_duzy import wczytaj
from podsumuj_krok import G as GRUPY
XX = "stare ang."                                               # w osobnym przebiegu skany XX mają typ „stare”, język angielski


def suma(D, m, g, k="lb"): return sum(r[k] for r in D[m, g].values())
def bow(D, m, g): return mean(r["bow"] - D["obecny", g][i]["bow"] for i, r in D[m, g].items())
def los(M, p): return sorted(m for m in M if len(m) == len(p) + 1 and m.startswith(p) and m[-1] in "abcd")
def zgz(D, m, g): return suma(D, m, g, "lg") + suma(D, m, g, "lm")


def prog5(X, L):
    o = suma(X, "obecny", XX); b = mean(suma(X, m, XX) for m in L); w = mean(bow(X, m, XX) for m in L)
    return b <= 1.05 * o and w >= -0.30, f"XX: błędy {b:.0f} przy {o} ({100 * (b / max(1, o) - 1):+.1f}%), wyrazy {w:+.2f}"


def progi(D, L):
    st = lambda m: mean(suma(D, m, g) / max(1, suma(D, "obecny", g)) for g in GRUPY); W = []
    W.append((all(st(m) <= 1.05 for m in L), "1. stosunki " + ", ".join(f"{st(m):.3f}" for m in L)))
    n = {m: min(bow(D, m, g) for g in GRUPY) for m in L}; W.append((all(x >= -0.30 for x in n.values()), "2. wyrazy, najgorsza grupa " + ", ".join(f"{x:+.2f}" for x in n.values())))
    a = {g: (mean(suma(D, m, g) for m in L), suma(D, "obecny", g)) for g in GRUPY}; W.append((all(x <= 1.05 * o for x, o in a.values()), "3. błędy " + ", ".join(f"{g} {x:.0f}/{o}" for g, (x, o) in a.items())))
    a = {g: (mean(zgz(D, m, g) for m in L), zgz(D, "obecny", g)) for g in GRUPY}; W.append((all(x <= max(1.05 * o, o + 10) for x, o in a.values()), "4. zgubione i zmienione " + ", ".join(f"{g} {x:.0f}/{o}" for g, (x, o) in a.items())))
    return W


def porownaj(D, X, A, B):
    """S wobec G na trzech grupach prawdziwych skanów; pary o tym samym ziarnie."""
    grupy = [(D, "stare ang.", "stare ang."), (D, "stare pol.", "stare pol."), (X, XX, "XX")]
    r = {n: mean(suma(K, m, g) for m in A) / max(1, mean(suma(K, m, g) for m in B)) for K, g, n in grupy}
    para = [mean(suma(K, a, g) / max(1, suma(K, b, g)) for K, g, _ in grupy) for a, b in zip(A, B)]; wyg = sum(x < 1 for x in para)
    return mean(r.values()) < 1 and wyg >= 3 and max(r.values()) <= 1.05, f"średnia {mean(r.values()):.3f} (" + ", ".join(f"{k} {v:.3f}" for k, v in r.items()) + "); pary " + ", ".join(f"{x:.3f}" for x in para) + f", wygrane {wyg} z {len(para)}"


def przedzial(D, m, g, n=2000):
    """95% różnicy błędów wobec obecnego z losowania dokumentów."""
    r = random.Random(5); R = [D[m, g][i]["lb"] - x["lb"] for i, x in D["obecny", g].items()]; s = sorted(sum(r.choice(R) for _ in R) for _ in range(n)); return s[int(0.025 * n)], s[int(0.975 * n)]


def main():
    X, MX = wczytaj(sys.argv[2], None); P = (sys.argv + ["G,S"])[3].split(","); ok = {}
    print(f"skany XX: {len(X['obecny', XX])} dokumentów"); print("wariant | błędy = dodane + zgubione i zmienione | różnica, 95% | wyrazy")
    for m in sorted(MX, key=lambda m: suma(X, m, XX)): print(f"{m} | {suma(X, m, XX)} = {suma(X, m, XX, 'ld')} + {zgz(X, m, XX)} | {suma(X, m, XX) - suma(X, 'obecny', XX):+d} ({'{:+d} do {:+d}'.format(*przedzial(X, m, XX))}) | {bow(X, m, XX):+.2f}")
    if sys.argv[1] == "-":
        for p in P: L = [p] if p in MX else los(MX, p); o, t = prog5(X, L); print(f"{p}: próg 5", "SPEŁNIONY" if o else "NIESPEŁNIONY", "|", t, "|", L)
        return
    D, MD = wczytaj(sys.argv[1], None)
    for p in P:
        L = los(MD, p)
        if len(L) != 4 or los(MX, p) != L: sys.exit(f"NIEPEŁNE: {p} ma losowania {L} i {los(MX, p)}")
        W = progi(D, L) + [(lambda x: (x[0], "5. " + x[1]))(prog5(X, L))]; ok[p] = all(w[0] for w in W); print(f"{p}:", "DOPUSZCZONY" if ok[p] else "NIEDOPUSZCZONY")
        for w, t in W: print("  ", "✓" if w else "✗", t)
    if P != ["G", "S"]: return
    w, t = porownaj(D, X, los(MD, "S"), los(MD, "G")); print("S wobec G, prawdziwe skany:", t)
    print("WERDYKT:", "S" if ok["S"] and w else "G" if ok["G"] else "żaden z tych przepisów")


if __name__ == "__main__": main()
