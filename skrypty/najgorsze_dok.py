#!/usr/bin/env python3
"""Dokumenty z największą stratą punktu wobec obecnego modelu, do obejrzenia (opis po ocenie, bez wpływu na progi): najgorsze_dok.py <katalog z wynik_*.json> <punkt> [plik na listę dzieł].
Wypisuje same liczby i identyfikatory publicznych dokumentów."""
import collections, contextlib, io, sys
with contextlib.redirect_stdout(io.StringIO()):
    P = {"__name__": "x"}
    try: exec(open(__file__.replace("najgorsze_dok", "progi_proba2")).read(), P)
    except SystemExit: pass
D, G, dz = P["D"], P["G"], P["dz"]; W = sys.argv[2]; ILE = {"stare ang.": (5, 2), "stare pol.": (2, 4), "wsp. ang. BN": (2, 3), "wsp. ang. spoza BN": (3, 4)}; wyb = []
for g in G:
    A, B = D["obecny", g], D[W, g]; b, l = collections.defaultdict(float), collections.defaultdict(int)
    for i in A: b[dz(i)] += B[i]["bow"] - A[i]["bow"]; l[dz(i)] += B[i]["lb"] - A[i]["lb"]
    x = sorted(b, key=lambda d: b[d])[:ILE[g][0]]; x += [d for d in sorted(l, key=lambda d: -l[d])[:ILE[g][1]] if d not in x]; wyb += x
    print(f"## {g}\n dokument | liczb | zgub./zmien./dod. i wyrazy: " + ", ".join(m for m in ("obecny", W, "K", "nowy")))
    for d in x:
        for i in sorted(i for i in A if dz(i) == d): print(f" {i} | {A[i]['li']} | " + " | ".join(f"{r['lg']}/{r['lm']}/{r['ld']} {r['bow']:.1f}" for r in (D[m, g][i] for m in ("obecny", W, "K", "nowy"))))
if len(sys.argv) > 3: open(sys.argv[3], "w").write(" ".join(wyb))
