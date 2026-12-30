#!/usr/bin/env python3
"""Druga krótka próba: wybór punktu i progi 1–5 dokładnie według HIPOTEZA-ENG.md: progi_proba2.py <katalog z wynik_*.json>. Same liczby.
Kod 0: wszystkie progi spełnione, 3: nie wszystkie, 1: dane niepełne (nie ma wniosku)."""
import collections, glob, json, random, re, sys
KONTROLNE = {"obecny", "nowy", "K"}; D = collections.defaultdict(dict)
G = {"stare ang.": ("stare", "en", None), "stare pol.": ("stare", "pl", None), "wsp. ang. BN": ("nowe", "en", False), "wsp. ang. spoza BN": ("nowe", "en", True)}
def grupa(r): return next((g for g, (t, j, i) in G.items() if r["typ"] == t and r["jezyk"][:2] == j and (i is None or i != r["id"].startswith("BN-"))), None)
MA = collections.defaultdict(set); M = set()
for f in glob.glob(sys.argv[1] + "/**/wynik_*.json", recursive=True):
    for r in json.load(open(f)):
        g = grupa(r); m = r["wersja"].replace("@eng", "")
        if not g or (r["jezyk"][:2] == "en") != r["wersja"].endswith("@eng"): continue
        MA[g].add(r["id"]); M.add(m)
        if r.get("lb") is not None and r.get("bow") is not None: D[m, g][r["id"]] = r
M = sorted(M); niep = False; dz = lambda i: re.sub(r"p\d+$", "", i); rr = random.Random(1)
for g in G:
    A = D["obecny", g]; w = {A[i]["polowa"] for i in A}
    print(f"{g}: {len(A)} dok., {len({dz(i) for i in A})} dzieł, {sum(r['li'] for r in A.values())} liczb; połowa w: {sum(r['polowa'] == 'w' for r in A.values())} dok.; bez wyniku w obecnym {len(MA[g] - set(A))}")
    U = {i for m in M for i in D[m, g]}                               # dokument wypada tylko wtedy, gdy nie ma wyniku u żadnego modelu
    for m in M:
        b = U - set(D[m, g])
        if b: niep = True; print("NIEPEŁNY:", m, g, len(b))
    if not niep and w != {"w", "s"}: sys.exit(f"pusta połowa: {g}")
if niep or not {"obecny", "nowy"} <= set(M): sys.exit(1)
def s(m, g, k, q="ws"): return sum(D[m, g][i][k] for i, a in D["obecny", g].items() if a["polowa"] in q)
def bow(m, g, q="ws"): I = [i for i, a in D["obecny", g].items() if a["polowa"] in q]; return sum(D[m, g][i]["bow"] - D["obecny", g][i]["bow"] for i in I) / len(I)
def gran(g, mn, q): o, n = s("obecny", g, "ld", q), s("nowy", g, "ld", q); return min((o + n) / 2, mn * o) if n > o else o
MN = {"stare ang.": 82 / 57, "stare pol.": 48 / 32}; NW = [g for g in G if g.startswith("wsp")]
def progi(m, q="ws"):
    return [s(m, "stare ang.", "ld", q) <= gran("stare ang.", MN["stare ang."], q), s(m, "stare pol.", "ld", q) <= gran("stare pol.", MN["stare pol."], q),
            all(s(m, g, "lb", q) <= s("obecny", g, "lb", q) for g in NW), all(bow(m, g, q) >= -0.3 for g in G)]
def przedz(f, g):                                                   # 95%, losowanie dzieł
    H = collections.defaultdict(float)
    for i in D["obecny", g]: H[dz(i)] += f(i)
    H = list(H.values()); X = sorted(sum(rr.choices(H, k=len(H))) for _ in range(2000)); return X[50], X[1949]
srednia = lambda m, q: sum(s(m, g, "lb", q) / max(1, s("obecny", g, "lb", q)) for g in G) / len(G)
print("\ngranice dodanych: " + ", ".join(f"{g} ≤ {gran(g, MN[g], 'ws'):.1f}" for g in MN) + "; błędy w liczbach: " + ", ".join(f"{g} ≤ {s('obecny', g, 'lb')}" for g in NW))
print("\n| Punkt | wybór (w) | (s) | " + " | ".join(f"{g}: dod. / błędy / wyrazy" for g in G) + " | progi 1–4 |\n|---" * 1 + "|---" * (len(G) + 3) + "|")
for m in sorted(M, key=lambda m: srednia(m, "w")):
    print(f"| {m} | {srednia(m, 'w'):.3f} | {srednia(m, 's'):.3f} | " + " | ".join(f"{s(m, g, 'ld')} / {s(m, g, 'lb')} / {bow(m, g):+.2f}" for g in G) + " | " + "".join("✓" if p else "✗" for p in progi(m)) + " |")
KA = [m for m in M if m not in KONTROLNE]; dobre = [m for m in KA if all(progi(m, "w"))]; W = min(dobre or KA, key=lambda m: (srednia(m, "w"), m))
print(f"\nWYBRANY: {W} (punktów spełniających 1–4 na połowie w: {len(dobre)} {dobre})"); P = progi(W)
P5 = all(s(W, g, "ld", "s") < s("nowy", g, "ld", "s") for g in MN); P.append(P5)
for g in G:
    A = D["obecny", g]; B = D[W, g]; a = przedz(lambda i: B[i]["ld"] - A[i]["ld"], g); b = przedz(lambda i: B[i]["lb"] - A[i]["lb"], g); c = przedz(lambda i: (B[i]["bow"] - A[i]["bow"]) / len(A), g)
    print(f"  {g}: dodane {s(W, g, 'ld')} (obecny {s('obecny', g, 'ld')}, pierwszy nowy {s('nowy', g, 'ld')}; różnica do obecnego {a[0]:+.0f}..{a[1]:+.0f}); błędy {s(W, g, 'lb')} (obecny {s('obecny', g, 'lb')}; {b[0]:+.0f}..{b[1]:+.0f}); zgub.+zmien. {s(W, g, 'lg') + s(W, g, 'lm')} (obecny {s('obecny', g, 'lg') + s('obecny', g, 'lm')}); wyrazy {bow(W, g):+.2f} ({c[0]:+.2f}..{c[1]:+.2f})")
for i, p in enumerate(P, 1): print(f"  próg {i}: {'spełniony' if p else 'NIESPEŁNIONY'}")
print("  połowa s, dodane (wybrany / pierwszy nowy): " + ", ".join(f"{g} {s(W, g, 'ld', 's')} / {s('nowy', g, 'ld', 's')}" for g in MN))
print("inne punkty spełniające 1–4 na całości (nie wybrane, tylko informacja):", [m for m in KA if m != W and all(progi(m))])
print("WNIOSEK:", "pełny trening warto" if all(P) else "pełnego treningu nie uruchamiać"); sys.exit(0 if all(P) else 3)
