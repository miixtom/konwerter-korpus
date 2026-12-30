#!/usr/bin/env python3
"""Wybór punktu z próby według zasady z HIPOTEZA-ENG.md: wybor_punktu.py <katalogi z wynik_*.json> — średnia stosunków błędów w liczbach do obecnego modelu
(stare i współczesne angielskie samym eng, stare polskie pol+eng) na połowie „w”; obok połowa „s” i całość. Same liczby.
Punkt bez wyniku choćby jednego dokumentu, który ma obecny model, nie bierze udziału w wyborze; pusta grupa odniesienia przerywa. W obu razach kod wyjścia 1."""
import collections, glob, json, sys
D = collections.defaultdict(dict)
for k in sys.argv[1:]:
    for f in sorted(glob.glob(k + "/**/wynik_*.json", recursive=True)):
        for r in json.load(open(f)):
            if r.get("lb") is not None and r.get("bow") is not None: D[r["wersja"]][r["id"]] = r
GR = [("stare en eng", "stare", "en", "@eng"), ("nowe en eng", "nowe", "en", "@eng"), ("stare pl pol+eng", "stare", "pl", "")]; T = []; NIEP = []
for m in sorted({v.replace("@eng", "") for v in D if v != "pol@pol"}):
    w = {}; ma = lambda s, typ, j: {i for i, r in D[s].items() if r["typ"] == typ and r["jezyk"][:2] == j}
    br = {g: len(ma("obecny" + s, typ, j) - ma(m + s, typ, j)) for g, typ, j, s in GR}
    if any(br.values()): NIEP.append(m); print("NIEPEŁNY, poza wyborem:", m, {g: n for g, n in br.items() if n}); continue
    for q in ("w", "s", "ws"):
        for g, typ, j, s in GR:
            A, B = D["obecny" + s], D[m + s]; I = [i for i in A if A[i]["typ"] == typ and A[i]["jezyk"][:2] == j and A[i]["polowa"] in q]
            if not I: sys.exit(f"pusta grupa odniesienia: {g}, połowa {q}")
            w[q, g] = [sum(X[i][k] for i in I) for X in (A, B) for k in ("lb", "ld")] + [sum(B[i]["bow"] - A[i]["bow"] for i in I) / max(1, len(I))]
    T.append((sum(w["w", g[0]][2] / max(1, w["w", g[0]][0]) for g in GR) / 3, m, w))
for x, m, w in sorted(T, key=lambda t: t[0]):
    print(f"{m:12s} wynik wyboru (w) {x:.3f}, sprawdzian (s) {sum(w['s', g[0]][2] / max(1, w['s', g[0]][0]) for g in GR) / 3:.3f} | " + " | ".join(f"{g[0]}: błędy {w['ws', g[0]][2]}, dodane {w['ws', g[0]][3]} (w {w['w', g[0]][3]}, s {w['s', g[0]][3]}), wyrazy {w['ws', g[0]][4]:+.2f}" for g in GR))
sys.exit(1 if NIEP else 0)
