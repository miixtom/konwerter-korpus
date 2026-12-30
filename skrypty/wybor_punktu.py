#!/usr/bin/env python3
"""Wybór punktu z próby według zasady z HIPOTEZA-ENG.md: wybor_punktu.py <katalogi z wynik_*.json> — średnia stosunków błędów w liczbach do obecnego modelu
(stare i współczesne angielskie samym eng, stare polskie pol+eng) na połowie „w”; obok połowa „s” i całość. Same liczby."""
import collections, glob, json, sys
D = collections.defaultdict(dict)
for k in sys.argv[1:]:
    for f in sorted(glob.glob(k + "/**/wynik_*.json", recursive=True)):
        for r in json.load(open(f)):
            if r.get("lb") is not None and r.get("bow") is not None: D[r["wersja"]][r["id"]] = r
GR = [("stare en eng", "stare", "en", "@eng"), ("nowe en eng", "nowe", "en", "@eng"), ("stare pl pol+eng", "stare", "pl", "")]; T = []
for m in sorted({v.replace("@eng", "") for v in D if v != "pol@pol"}):
    w = {}
    for q in ("w", "s", "ws"):
        for g, typ, j, s in GR:
            A, B = D["obecny" + s], D[m + s]; I = [i for i in A if A[i]["typ"] == typ and A[i]["jezyk"][:2] == j and A[i]["polowa"] in q]
            if any(i not in B for i in I): print("brak dokumentów", m, g, sum(i not in B for i in I))
            I = [i for i in I if i in B]; w[q, g] = [sum(X[i][k] for i in I) for X in (A, B) for k in ("lb", "ld")] + [sum(B[i]["bow"] - A[i]["bow"] for i in I) / max(1, len(I))]
    T.append((sum(w["w", g[0]][2] / max(1, w["w", g[0]][0]) for g in GR) / 3, m, w))
for x, m, w in sorted(T, key=lambda t: t[0]):
    print(f"{m:12s} wynik wyboru (w) {x:.3f}, sprawdzian (s) {sum(w['s', g[0]][2] / max(1, w['s', g[0]][0]) for g in GR) / 3:.3f} | " + " | ".join(f"{g[0]}: błędy {w['ws', g[0]][2]}, dodane {w['ws', g[0]][3]} (w {w['w', g[0]][3]}, s {w['s', g[0]][3]}), wyrazy {w['ws', g[0]][4]:+.2f}" for g in GR))
