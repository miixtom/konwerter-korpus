#!/usr/bin/env python3
"""Wyniki ocena8.yml razem: podsumuj_k8.py <wynik.json> <odniesienie> <wersja> [...] < pliki wynik_*.json w katalogu bieżącym.
Tylko dokumenty ocenione we WSZYSTKICH wersjach. Różnica zgodności wyrazów z 95% przedziałem (losowanie dokumentów). Same liczby."""
import collections, glob, json, random, sys
wyj, odn, *W = sys.argv[1:]; D = collections.defaultdict(dict); wsz = collections.Counter()
for f in sorted(glob.glob("wynik_*.json")):
    try: L = json.load(open(f))
    except ValueError: print("pusty plik:", f); continue
    for r in L:
        wsz[r["wersja"]] += 1
        if r.get("bow") is not None and r.get("cer") is not None: D[(r["typ"], (r.get("jezyk") or "?")[:2], r["id"])][r["wersja"]] = r
print("ocenionych według wersji:", dict(wsz)); out = {}; sr = lambda x: sum(x) / len(x); rr = random.Random(1)
for g in sorted({k[:2] for k in D}):
    P = [v for k, v in D.items() if k[:2] == g and all(w in v for w in [odn, *W])]
    if not P: continue
    out["-".join(g)] = o = dict(dokumentow=len(P)); print(f"## {g[0]} {g[1]}: {len(P)} dokumentów")
    for w in [odn, *W]:
        b = [p[w]["bow"] for p in P]; r = [p[w]["bow"] - p[odn]["bow"] for p in P]; X = sorted(sr(rr.choices(r, k=len(r))) for _ in range(2000))
        o[w] = dict(wyrazy=round(sr(b), 2), cer=round(sr([p[w]["cer"] for p in P]), 2), roznica=[round(sr(r), 2), round(X[50], 2), round(X[1949], 2)], lepiej=sum(x > 0.1 for x in r), gorzej=sum(x < -0.1 for x in r))
        print(f"{w:12s} zgodność wyrazów {o[w]['wyrazy']:.2f}, CER {o[w]['cer']:.2f}, różnica {o[w]['roznica'][0]:+.2f} (95%: {X[50]:+.2f} do {X[1949]:+.2f}), lepiej {o[w]['lepiej']}, gorzej {o[w]['gorzej']}")
json.dump(out, open(wyj, "w"), ensure_ascii=False, indent=0)
