#!/usr/bin/env python3
"""Wyniki ocena8.yml razem: podsumuj_k8.py <wynik.json> <odniesienie> <wersja> [...] < pliki wynik_*.json w katalogu bieżącym.
Tylko dokumenty ocenione we WSZYSTKICH wersjach. Różnica zgodności wyrazów i błędów w liczbach z 95% przedziałem (losowanie dokumentów). Same liczby.
Dokument, którego nie da się porównać (np. rozbity wzorzec), jest wypisany z liczbą i przyczyną.
CZESCI=14: brak części, pusta część, pliki z dwóch przebiegów, dokument bez wyniku albo bez wiersza lub miar którejś wersji kończy się kodem 1 (wynik i tak jest wypisany, ale jako niepełny)."""
import collections, glob, json, os, random, sys
wyj, odn, *W = sys.argv[1:]; WS = [odn, *W]; D = collections.defaultdict(dict); wsz = collections.Counter(); zle = []; jest = set(); braki = collections.Counter(); wid = collections.defaultdict(dict); powt = collections.Counter()
for f in sorted(glob.glob("wynik_*.json")):
    try: L = json.load(open(f))
    except ValueError: zle.append("pusty plik " + f); continue
    if not L: zle.append("pusta część " + f); continue
    n = int(f.rsplit("_", 1)[1][:-5])
    if n in jest: zle.append(f"część {n} jest dwa razy, pliki z różnych przebiegów")
    jest.add(n)
    for r in L:
        w, k = r["wersja"], (r["typ"], (r.get("jezyk") or "?")[:2], r["id"]); wsz[w] += 1
        if w in wid[k]: powt[w] += 1; continue
        wid[k][w] = "brak" if "brak" in r else "rozbity" if r.get("rozbity") else "bez miar" if r.get("bow") is None or r.get("cer") is None else ""
        if "brak" in r: braki[w + ", " + r["brak"]] += 1
        elif not wid[k][w]: D[k][w] = r
if os.environ.get("CZESCI"): zle += [f"brak części {i}" for i in range(int(os.environ["CZESCI"])) if i not in jest]
zle += [f"bez wyniku: {k}: {n}" for k, n in sorted(braki.items())] + [f"powtórzony dokument: {w}: {n}" for w, n in sorted(powt.items())]
if not wid: zle.append("żadnego dokumentu")
OPIS = {"brak": "bez wyniku", "rozbity": "rozbity wzorzec (nie nadaje się do pomiaru)", "bez miar": "bez CER lub zgodności wyrazów", None: "bez wiersza"}; wyk = collections.Counter()
for w in WS:      # rozbity wzorzec to cecha dokumentu, więc wyklucza go jawnie; brak wiersza albo miar to wynik niepełny
    for s in ("bez miar", None):
        n = sum(v.get(w) == s for v in wid.values() if w in v or s is None)
        if n: zle.append(f"{OPIS[s]}: {w}: {n}")
for k, v in wid.items():
    p = [(w, v.get(w)) for w in WS if v.get(w) != ""]
    if p: wyk[f"{k[0]} {k[1]}: " + ("; ".join(f"{OPIS[s]} ({', '.join(w for w, x in p if x == s)})" for s in dict.fromkeys(x for _, x in p)))] += 1
print("wierszy według wersji:", dict(wsz)); print(f"dokumentów {len(wid)}, w porównaniu {len(wid) - sum(wyk.values())}, wykluczonych {sum(wyk.values())}")
for k, n in sorted(wyk.items()): print(f"  wykluczone {n}: {k}")
out = dict(braki=zle, dokumentow=len(wid), wykluczone=dict(sorted(wyk.items()))); sr = lambda x: sum(x) / len(x); rr = random.Random(1)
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
