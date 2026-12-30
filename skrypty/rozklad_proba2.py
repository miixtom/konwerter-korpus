#!/usr/bin/env python3
"""Rozkład różnic punktu do obecnego na dokumenty (opis po ocenie, bez wpływu na progi): rozklad_proba2.py <katalog z wynik_*.json> <punkt>. Same liczby, bez nazw dokumentów."""
import collections, contextlib, io, sys
with contextlib.redirect_stdout(io.StringIO()):
    P = {"__name__": "x"}
    try: exec(open(__file__.replace("rozklad_", "progi_")).read(), P)
    except SystemExit: pass
D, G, MA, dz = P["D"], P["G"], P["MA"], P["dz"]; W = sys.argv[2]; K = ("ld", "lb", "bow"); braki = collections.Counter()
for g in G:
    A, B = D["obecny", g], D[W, g]; print(f"## {g}: {len(A)} dok.")
    for k in K:
        H = collections.defaultdict(float)
        for i in A: H[dz(i)] += B[i][k] - A[i][k]
        x = sorted(H.values()); n = len(A) if k == "bow" else 1; s = sum(x)
        print(f"  {k}: suma {s / n:+.2f}; gorsze {sum((v < 0) if k == 'bow' else (v > 0) for v in x)}, lepsze {sum((v > 0) if k == 'bow' else (v < 0) for v in x)}, równe {x.count(0)} dzieł; najniższe {[round(v, 1) for v in x[:4]]}, najwyższe {[round(v, 1) for v in x[-4:]]}; bez jednego najgorszego dzieła {(s - (x[0] if k == 'bow' else x[-1])) / n:+.2f}")
import glob, json
for f in glob.glob(sys.argv[1] + "/**/wynik_*.json", recursive=True):
    for r in json.load(open(f)):
        g = P["grupa"](r)
        if g and r["wersja"] == "obecny@eng" and r["id"] in MA[g] and r["id"] not in D["obecny", g]: braki[g, r.get("lb") is None, r.get("bow") is None, r.get("li"), tuple(sorted(k for k, v in r.items() if v is None))] += 1
for b, n in braki.items(): print("bez wyniku:", n, dict(zip(("grupa", "brak liczb", "brak wyrazów", "li", "puste pola"), b)))
