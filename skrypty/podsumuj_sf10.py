#!/usr/bin/env python3
"""Odczyt czwartego doświadczenia (SF10) dokładnie według HIPOTEZA-ENG.md: podsumuj_sf10.py <katalog z wynik_*.json> <podkatalog z dawnymi przebiegami>. Same liczby. Kod 1: dane niepełne albo pomiar obecnego modelu inny niż dawniej."""
import collections, glob, json, os, random, re, sys
from statistics import mean
from podsumuj_krok import G, grupa
NOWE = ("SF10a", "SF10b"); PARY = {"SF10a": "SF1a", "SF10b": "SF1b"}
STOSUNEK, WYRAZY, WZROST, LUZ = 1.05, -0.30, 1.05, 10


def wczytaj(kat, dawne):
    D = collections.defaultdict(dict); stary = collections.defaultdict(list)
    for f in sorted(glob.glob(kat + "/**/wynik_*.json", recursive=True)):
        z_dawnych = os.path.abspath(f).startswith(os.path.abspath(dawne) + os.sep)
        for r in json.load(open(f, encoding="utf-8")):
            g = grupa(r); m = r["wersja"].replace("@eng", "")
            if not g or (r["jezyk"][:2] == "en") != r["wersja"].endswith("@eng"): continue
            if m == "obecny" and z_dawnych: stary[g, r["id"]].append(r); continue        # dawny pomiar tylko do porównania
            if r.get("lb") is not None and r.get("bow") is not None: D[m, g][r["id"]] = r
    M = ("obecny", *NOWE, *PARY.values()); zle = []
    for g in G:
        ID = set().union(*(D[m, g] for m in M))
        zle += [f"{m}, {g}: brak {len(ID - set(D[m, g]))}" for m in M if ID - set(D[m, g]) or not ID]
    if zle: sys.exit("NIEPEŁNE: " + "; ".join(zle))
    # dawny i nowy pomiar obecnego modelu: te same dokumenty z wynikiem i te same liczby w każdym
    pola = ("lg", "lm", "ld", "lb", "bow"); ma = lambda r: all(r.get(k) is not None for k in pola)
    A = {k for k, R in stary.items() if any(map(ma, R))}; N = {(g, i) for g in G for i in D["obecny", g]}
    inne = (A ^ N) | {(g, i) for g, i in A & N if not all(ma(r) and all(abs(r[k] - D["obecny", g][i][k]) <= 1e-6 for k in pola) for r in stary[g, i])}
    if inne: sys.exit(f"INNY POMIAR: obecny model nie powtarza dawnego wyniku w {len(inne)} z {len(A | N)} dokumentów (bez pary: {len(A ^ N)})")
    return D


def punkt(D, m): return {g: dict(ld=sum(r["ld"] for r in D[m, g].values()), str=sum(r["lg"] + r["lm"] for r in D[m, g].values()), lb=sum(r["lb"] for r in D[m, g].values()),
                                  bow=mean(r["bow"] - D["obecny", g][i]["bow"] for i, r in D[m, g].items())) for g in G}
def stosunek(p, o): return mean(p[g]["lb"] / max(1, o[g]["lb"]) for g in G)


def progi(A, B, O):
    """Każde losowanie: stosunek i wyrazy. Średnia losowań: w każdej grupie najwyżej 5% więcej błędów oraz zgubionych i zmienionych; przy małych liczbach te drugie mają luz 10 błędów."""
    W = []
    for n, p in zip(NOWE, (A, B)):
        W.append((f"{n}: stosunek ≤ {STOSUNEK}", stosunek(p, O), stosunek(p, O) <= STOSUNEK))
        g = min(G, key=lambda g: p[g]["bow"]); W.append((f"{n}: wyrazy, najgorsza grupa ({g}) ≥ {WYRAZY}", p[g]["bow"], p[g]["bow"] >= WYRAZY))
    for g in G:
        for k, op, gr in (("lb", "błędy w liczbach", WZROST * O[g]["lb"]), ("str", "zgubione i zmienione", max(WZROST * O[g]["str"], O[g]["str"] + LUZ))):
            x = (A[g][k] + B[g][k]) / 2; W.append((f"średnia, {g}: {op} ≤ {gr:.1f}", x, x <= gr))
    return W


def przedzial(D, m, odn, g, n=2000):
    d = collections.defaultdict(float)
    for i, r in D[m, g].items(): d[re.sub(r"p\d+$", "", i)] += r["lb"] - D[odn, g][i]["lb"]
    v = list(d.values()); rr = random.Random(1); X = sorted(sum(rr.choices(v, k=len(v))) for _ in range(n)); return sum(v), X[int(.025 * n)], X[int(.975 * n) - 1]


def main():
    D = wczytaj(sys.argv[1], sys.argv[2]); O = punkt(D, "obecny"); P = {m: punkt(D, m) for m in (*NOWE, *PARY.values())}
    for m, p in P.items(): print(f"{m}: stosunek {stosunek(p, O):.3f} | " + " | ".join(f"{g}: dodane {v['ld']}, zgub.+zmien. {v['str']}, wyrazy {v['bow']:+.2f}" for g, v in p.items()))
    for m in NOWE:
        for odn in ("obecny", PARY[m]): print(f"{m} − {odn}, błędy w liczbach (95%, losowanie dzieł): " + "; ".join("{}: {:+.0f} ({:+.0f} do {:+.0f})".format(g, *przedzial(D, m, odn, g)) for g in G))
    W = progi(P["SF10a"], P["SF10b"], O)
    for o, x, ok in W: print("✓" if ok else "✗", o, f"→ {x:.3f}")
    print("WNIOSEK:", "progi spełnione: osobna próba rozstrzygająca na nieoglądanych dokumentach" if all(w[2] for w in W) else "progi niespełnione: koniec strojenia kroku na tych danych, najpierw nowe trudne linie")
if __name__ == "__main__": main()
