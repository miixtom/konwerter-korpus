#!/usr/bin/env python3
"""Próba rozstrzygająca: werdykt według HIPOTEZA-ENG.md. rozstrzygnij.py <wyniki starych druków> <wyniki skanów XX> <model> <kontrola czułości>. Kod 1: dane niepełne.
Każdy warunek ma trzy stany: ✓ (dowód, że nie jest gorzej niż granica), ✗ (dowód szkody ponad granicę), ? (nie wiadomo). Przyjęty = same ✓. Odrzucony = choć jeden ✗. Reszta = nierozstrzygnięty, czyli nie zaliczenie.
Jednostką jest dzieło: części o tym samym kluczu czyste_linie.grupa() są łączone. Granice jednostronne 95%: warunki 1–3 z przybliżenia normalnego po dziełach, warunek 4 dokładnie z rozkładu dwumianowego. Warunki 5a–5c nie mają przedziałów, więc mogą tylko wstrzymać przyjęcie."""
import collections, functools, json, math, os, sys
import numpy as np
GRUPY = ["stare ang.", "stare pol.", "XX"]; Z = 1.645; GR = 1.05; GR_GRUPY = 1.10; GR_SUMA = 1.15; GR_TRUDNE = 1.20; WAGA = 20; TRUDNE_OD, TRUDNYCH_MIN = 10, 5; WYR = -0.30; PLUS = 2.0
DUZA_L, DUZA_W, DUZE = 20, 5.0, 0.03                            # „duża strata” w dziele: o tyle więcej błędów w liczbach albo mniej punktów wyrazów; najwyżej taki udział dzieł
MINIMUM = (193, 98, 80)                                         # 95% z 203, 103 i 84 dzieł


def stan(x, se, granica, gorzej_gdy_wiecej=True):
    if not gorzej_gdy_wiecej: x, granica = -x, -granica
    return "✓" if x + Z * se <= granica else "✗" if x - Z * se > granica else "?"


def trudne(o, n):
    """Zmiana w trudnych dziełach: średnia logarytmów z warunku 1 ważona liczbą błędów, ale najwyżej WAGA, żeby żadne dzieło nie decydowało samo. → (logarytm, błąd standardowy)"""
    d = np.log((n + PLUS) / (o + PLUS)); w = np.minimum((o + n) / 2, WAGA); s = max(w.sum(), 1e-9); x = (w * d).sum() / s; return x, ((w * (d - x)) ** 2).sum() ** 0.5 / s * (len(o) / (len(o) - 1)) ** 0.5


def ogon(k, n, p): return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))      # P(najwyżej k zdarzeń)


def udzial(k, n, a=0.05):
    """Dokładne jednostronne granice 95% częstości (Clopper i Pearson): (dolna, górna)."""
    def szukaj(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) else (lo, m)
        return lo
    return (0.0 if k == 0 else szukaj(lambda p: 1 - ogon(k - 1, n, p) < a)), (1.0 if k == n else szukaj(lambda p: ogon(k, n, p) > a))


def werdykt(P):
    """P: grupa → tablica dzieł [błędy obecnego, wyrazy obecnego, błędy nowego, wyrazy nowego, zgubione i zmienione obecnego (2 kolumny), to samo nowego] → (słowo, lista warunków (nazwa, stan, opis))."""
    W = []; S = []
    for g in GRUPY:
        o, wo, n, wn, go, mo, gn, mn = np.asarray(P[g], float).T; k = len(o)
        d = np.log((n + PLUS) / (o + PLUS)); x, se = d.mean(), d.std(ddof=1) / k ** 0.5
        W.append((f"1. typowe dzieło, {g}", stan(x, se, np.log(GR)), f"{np.exp(x):.3f} ({np.exp(x - Z * se):.3f} do {np.exp(x + Z * se):.3f})"))
        x, se = trudne(o, n); S.append((x, se)); T = (o + n) / 2 >= TRUDNE_OD; s2 = stan(x, se, np.log(GR_GRUPY))
        # bez kilku trudnych dzieł w próbie wąski przedział niczego nie dowodzi (uwaga Codexa)
        W.append((f"2b. dzieła ważone błędami, {g}", "?" if s2 == "✓" and T.sum() < TRUDNYCH_MIN else s2, f"{np.exp(x):.3f} ({np.exp(x - Z * se):.3f} do {np.exp(x + Z * se):.3f}), trudnych {T.sum()}"))
        r = float(np.exp(d[T].mean())) if T.any() else 1.0; W.append((f"5b. same trudne dzieła, {g}", "✓" if r <= GR_TRUDNE else "?", f"{r:.3f} na {T.sum()} dziełach z co najmniej {TRUDNE_OD} błędami; sama liczba, bez przedziału"))
        r = n.sum() / max(1, o.sum()); W.append((f"5a. zwykła suma błędów, {g}", "✓" if r <= GR_SUMA else "?", f"{r:.3f} ({n.sum():.0f} przy {o.sum():.0f}); sama liczba, bez przedziału"))
        # 5c: mniej dopisanych liczb nie może maskować wzrostu pozostałych błędów.
        przed, po = int(go.sum() + mo.sum()), int(gn.sum() + mn.sum())
        limit = przed + max(10, przed // 10)
        W.append((f"5c. zgubione i zmienione liczby, {g}", "✓" if po <= limit else "?",
                  f"{po} ({gn.sum():.0f} + {mn.sum():.0f}) przy {przed} ({go.sum():.0f} + {mo.sum():.0f}), limit {limit}, bez przedziału"))
        v = wn - wo; x, se = v.mean(), v.std(ddof=1) / k ** 0.5
        W.append((f"3. wyrazy, {g}", stan(x, se, WYR, False), f"{x:+.2f} ({x - Z * se:+.2f} do {x + Z * se:+.2f})"))
    x, se = np.mean([a for a, _ in S]), sum(b * b for _, b in S) ** 0.5 / len(S); W.append(("2a. dzieła ważone błędami, średnia grup", stan(x, se, np.log(GR)), f"{np.exp(x):.3f} ({np.exp(x - Z * se):.3f} do {np.exp(x + Z * se):.3f})"))
    A = np.vstack([P[g] for g in GRUPY]).astype(float); t = int(((A[:, 2] - A[:, 0] >= DUZA_L) | (A[:, 1] - A[:, 3] >= DUZA_W)).sum()); z = int(((A[:, 0] - A[:, 2] >= DUZA_L) | (A[:, 3] - A[:, 1] >= DUZA_W)).sum()); lo, hi = udzial(t, len(A))
    W.append(("4. dzieła z dużą stratą", "✓" if hi <= DUZE else "✗" if lo > DUZE else "?", f"{t} z {len(A)}, czyli {100 * lo:.1f}% do {100 * hi:.1f}%; dla porównania dużo lepszych {z}")); W.sort()
    s = [w[1] for w in W]; return "ODRZUCONY" if "✗" in s else "PRZYJĘTY" if set(s) == {"✓"} else "NIEROZSTRZYGNIĘTY", W


@functools.lru_cache(None)
def dziela():
    """Dokument → klucz dzieła, ze wszystkich list źródeł."""
    from czyste_linie import CZ, grupa
    return {f"{d['id']}_{d['jezyk']}": grupa(d) for f in ("wikizrodla.kand", "wikizrodla2.kand", "skany_xx.kand", "dobor_stare2") for d in map(json.loads, open(f"{CZ}/{f}.jsonl", encoding="utf-8"))}


def tablice(D, X, m, bez=frozenset()):
    from wybor_przepisu import XX
    P = {}
    for K, g, n in ((D, "stare ang.", "stare ang."), (D, "stare pol.", "stare pol."), (X, XX, "XX")):
        G = collections.defaultdict(list)
        for i, r in sorted(K["obecny", g].items()):
            if i in bez: continue
            q = K[m, g][i]
            G[dziela().get(i, i)].append((r["lb"], r["bow"], q["lb"], q["bow"],
                                          r["lg"], r["lm"], q["lg"], q["lm"]))
        def polacz(czesci):
            a = np.asarray(czesci, float)
            w = a.sum(axis=0)
            w[[1, 3]] = a[:, [1, 3]].mean(axis=0)
            return w
        P[n] = np.array([polacz(v) for v in G.values()])
    return P


def main():
    from podsumuj_duzy import wczytaj
    D, MD = wczytaj(sys.argv[1], None); X, MX = wczytaj(sys.argv[2], None); nowy, kontrola = sys.argv[3:5]; T = {}
    bez = frozenset(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dane", "czyste", "rozstrz_wylaczone.txt"), encoding="utf-8").read().split())
    # najpierw pełna kontrola obu modeli: przy błędzie przebiegu nikt nie może zobaczyć ani jednej liczby kandydata
    for m in (nowy, kontrola):
        if m not in MD or m not in MX: sys.exit(f"NIEPEŁNE: brak modelu {m}")
        T[m] = tablice(D, X, m, bez); n = {g: len(T[m][g]) for g in GRUPY}
        if any(n[g] < x for g, x in zip(GRUPY, MINIMUM)): sys.exit(f"NIEPEŁNE: dzieł {n}, potrzeba co najmniej {MINIMUM}")
        if all((a[:, 0] == a[:, 2]).all() and (a[:, 1] == a[:, 3]).all() for a in T[m].values()): sys.exit(f"NIEPEŁNE: {m} ma te same wyniki co obecny, wczytano zły model")
    if all((T[nowy][g][:, :4] == T[kontrola][g][:, :4]).all() for g in GRUPY): sys.exit("NIEPEŁNE: kandydat i kontrola mają te same wyniki, wczytano zły model")
    def pisz(m):
        w, L = werdykt(T[m]); print(f"{m}: {w}   (dzieł { {g: len(T[m][g]) for g in GRUPY} })")
        for t, s, o in L: print("  ", s, t, "|", o)
        return w
    if pisz(kontrola) == "PRZYJĘTY": print("WERDYKT: NIEWAŻNY, kontrola czułości przeszła, więc test nie wykrywa gorszego modelu. Wyniku kandydata nie podajemy."); return
    print("WERDYKT:", pisz(nowy))


if __name__ == "__main__": main()
