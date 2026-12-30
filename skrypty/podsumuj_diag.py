#!/usr/bin/env python3
"""Wynik diag_liczby.yml razem: podsumuj_diag.py <katalog z wynik_*.json> [w|s] [odniesienie=obecny] — tabela na grupę i tryb, różnica do odniesienia z 95% przedziałem (losowanie dzieł, nie części). Same liczby.
Tryb: „pol+eng” jak ocena K8; „eng” = sam model eng (dokumenty angielskie), jak aplikacja po rozpoznaniu języka; „pol@pol” = ten sam polski dokument czytany samym pol."""
import collections, glob, json, random, re, sys
kat = sys.argv[1]; pol = sys.argv[2] if len(sys.argv) > 2 else ""; odn = sys.argv[3] if len(sys.argv) > 3 else "obecny"
D = collections.defaultdict(dict); braki = collections.Counter()
for f in glob.glob(kat + "/**/wynik_*.json", recursive=True):
    for r in json.load(open(f)):
        if pol and r["polowa"] != pol: continue
        if r.get("lb") is None or r.get("bow") is None:
            if not (r["wersja"].endswith("@eng") and r["jezyk"] == "pl" or r["wersja"] == "pol@pol" and r["jezyk"] == "en"): braki[r["wersja"]] += 1
            continue
        D[(r["typ"], r["jezyk"][:2], "eng" if r["wersja"].endswith("@eng") else "pol+eng")].setdefault(r["id"], {})[r["wersja"].replace("@eng", "")] = r
dz = lambda i: re.sub(r"p\d+$", "", i); rr = random.Random(1)
def przedzial(P, f):
    G = collections.defaultdict(float); [G.__setitem__(dz(i), G[dz(i)] + f(v)) for i, v in P.items()]; G = list(G.values()); X = sorted(sum(rr.choices(G, k=len(G))) for _ in range(2000)); return sum(G), X[50], X[1949]
for g in sorted(D):
    W = sorted({w for v in D[g].values() for w in v}); P = {i: v for i, v in D[g].items() if all(w in v for w in W)}
    if not P or odn not in W: continue
    print(f"## {g[0]} {g[1]}, tryb {g[2]}: {len(P)} dok. ({len({dz(i) for i in P})} dzieł), {sum(v[odn]['li'] for v in P.values())} liczb")
    for w in sorted(W, key=lambda w: w != odn):
        s = {k: sum(v[w][k] for v in P.values()) for k in ("lg", "lm", "ld", "lb")}; a = przedzial(P, lambda v: v[w]["lb"] - v[odn]["lb"]); d = przedzial(P, lambda v: v[w]["ld"] - v[odn]["ld"]); b = przedzial(P, lambda v: (v[w]["bow"] - v[odn]["bow"]) / len(P))
        print(f"{w:16s} wyrazy {sum(v[w]['bow'] for v in P.values()) / len(P):.2f} ({b[0]:+.2f}; {b[1]:+.2f}..{b[2]:+.2f})  zgub. {s['lg']} zmien. {s['lm']} dod. {s['ld']} ({d[0]:+.0f}; {d[1]:+.0f}..{d[2]:+.0f}) razem {s['lb']} ({a[0]:+.0f}; {a[1]:+.0f}..{a[2]:+.0f})")
if braki: print("bez wyniku:", dict(braki))
