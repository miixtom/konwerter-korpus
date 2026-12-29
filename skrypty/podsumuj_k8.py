#!/usr/bin/env python3
"""Wyniki ocena8.yml razem: podsumuj_k8.py <wynik.json> <odniesienie> <wersja> [...] < pliki wynik_*.json w katalogu bieżącym.
Tylko dokumenty ocenione we WSZYSTKICH wersjach. Różnica zgodności wyrazów i błędów w liczbach z 95% przedziałem (losowanie dokumentów). Same liczby.
CZESCI=14: brak części, pusty plik albo dokument bez wyniku kończy się kodem 1 (wynik i tak jest wypisany, ale jako niepełny)."""
import collections, glob, json, os, random, sys
wyj, odn, *W = sys.argv[1:]; WS = [odn, *W]; D = collections.defaultdict(dict); wsz = collections.Counter(); zle = []; jest = set(); braki = collections.Counter()
for f in sorted(glob.glob("wynik_*.json")):
    try: L = json.load(open(f))
    except ValueError: zle.append("pusty plik " + f); continue
    jest.add(int(f.rsplit("_", 1)[1][:-5]))
    for r in L:
        wsz[r["wersja"]] += 1
        if "brak" in r: braki[r["wersja"] + ", " + r["brak"]] += 1
        elif r.get("bow") is not None and r.get("cer") is not None: D[(r["typ"], (r.get("jezyk") or "?")[:2], r["id"])][r["wersja"]] = r
if os.environ.get("CZESCI"): zle += [f"brak części {i}" for i in range(int(os.environ["CZESCI"])) if i not in jest]
zle += [f"bez wyniku: {k}: {n}" for k, n in sorted(braki.items())]
print("wierszy według wersji:", dict(wsz)); out = dict(braki=zle); sr = lambda x: sum(x) / len(x); rr = random.Random(1)
def przedzial(r, f): X = sorted(f(rr.choices(r, k=len(r))) for _ in range(2000)); return X[50], X[1949]
for g in sorted({k[:2] for k in D}):
    P = [v for k, v in D.items() if k[:2] == g and all(w in v for w in WS)]
    if not P: continue
    out["-".join(g)] = o = dict(dokumentow=len(P)); lb = all("lb" in p[w] for p in P for w in WS); print(f"## {g[0]} {g[1]}: {len(P)} dokumentów" + (f", {sum(p[odn]['li'] for p in P)} liczb we wzorcu" if lb else ""))
    for w in WS:
        b = [p[w]["bow"] for p in P]; r = [p[w]["bow"] - p[odn]["bow"] for p in P]; x, y = przedzial(r, sr)
        o[w] = dict(wyrazy=round(sr(b), 2), cer=round(sr([p[w]["cer"] for p in P]), 2), roznica=[round(sr(r), 2), round(x, 2), round(y, 2)], lepiej=sum(x > 0.1 for x in r), gorzej=sum(x < -0.1 for x in r))
        print(f"{w:12s} zgodność wyrazów {o[w]['wyrazy']:.2f}, CER {o[w]['cer']:.2f}, różnica {o[w]['roznica'][0]:+.2f} (95%: {x:+.2f} do {y:+.2f}), lepiej {o[w]['lepiej']}, gorzej {o[w]['gorzej']}")
        if lb:
            s = {k: sum(p[w][k] for p in P) for k in ("li", "lg", "lm", "ld", "lb")}; r = [p[w]["lb"] - p[odn]["lb"] for p in P]; x, y = przedzial(r, sum)
            o[w]["liczby"] = s | dict(roznica=[sum(r), x, y], lepiej=sum(x < 0 for x in r), gorzej=sum(x > 0 for x in r))
            print(f"{'':12s} liczby: zgubione {s['lg']}, zmienione {s['lm']}, dodane {s['ld']}, razem {s['lb']}; różnica {sum(r):+d} (95%: {x:+d} do {y:+d}), dokumentów lepiej {o[w]['liczby']['lepiej']}, gorzej {o[w]['liczby']['gorzej']}")
json.dump(out, open(wyj, "w"), ensure_ascii=False, indent=0)
if zle: print("NIEPEŁNE:", *zle, sep="\n  "); sys.exit(1 if os.environ.get("CZESCI") else 0)
