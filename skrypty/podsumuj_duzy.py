#!/usr/bin/env python3
"""Dowolne warianty wobec obecnego modelu: podsumuj_duzy.py <katalog z wynik_*.json> [podkatalog z dawnymi przebiegami]. Same liczby, bez werdyktu o progach.
Warianty „Xa” i „Xb” to dwa losowania: wiersz „X” to ich średnia. Dawne przebiegi dokładają warianty; ich „obecny” musi się zgadzać z nowym, inaczej kod 1."""
import collections, glob, json, os, sys
from statistics import mean
from podsumuj_krok import G, grupa
from podsumuj_sf10 import przedzial, punkt, stosunek


def wczytaj(kat, dod):
    D = collections.defaultdict(dict); S = []; dod = os.path.abspath(dod) + os.sep if dod else None
    for f in sorted(glob.glob(kat + "/**/wynik_*.json", recursive=True)):
        st = bool(dod) and os.path.abspath(f).startswith(dod)
        for r in json.load(open(f, encoding="utf-8")):
            g = grupa(r); m = r["wersja"].replace("@eng", "")
            if not g or (r["jezyk"][:2] == "en") != r["wersja"].endswith("@eng") or r.get("lb") is None or r.get("bow") is None: continue
            if m == "obecny" and st: S.append((g, r)); continue
            D[m, g][r["id"]] = r
    if not any(D["obecny", g] for g in G): sys.exit("NIEPEŁNE: brak obecnego modelu")
    inne = sum(1 for g, r in S if r["id"] not in D["obecny", g] or any(abs(r[k] - D["obecny", g][r["id"]][k]) > 1e-6 for k in ("lg", "lm", "ld", "lb", "bow")))
    if inne: sys.exit(f"INNY POMIAR: obecny model nie powtarza dawnego wyniku w {inne} dokumentach")
    M = sorted({m for m, _ in D}); zle = [f"{m}, {g}: {len(D[m, g])} z {len(D['obecny', g])}" for m in M for g in G if set(D[m, g]) != set(D["obecny", g])]
    if zle: sys.exit("NIEPEŁNE: " + "; ".join(zle))
    return D, M


def main():
    D, M = wczytaj(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None); O = punkt(D, "obecny"); P = {m: punkt(D, m) for m in M}; R = {}
    for m in M: R[m] = (stosunek(P[m], O), [P[m]])
    for m in M:
        if m.endswith("a") and m[:-1] + "b" in P: R[m[:-1] + " (średnia a, b)"] = (mean([R[m][0], R[m[:-1] + "b"][0]]), [P[m], P[m[:-1] + "b"]])
    print("wariant | stosunek błędów w liczbach | " + " | ".join(G) + " | razem błędów   (w grupie: błędy = dodane + zgubione i zmienione; wyrazy)")
    for m, (s, p) in sorted(R.items(), key=lambda x: x[1][0]):
        q = lambda g, k: mean(x[g][k] for x in p)
        print(f"{m} | {s:.3f} | " + " | ".join(f"{q(g, 'lb'):.0f} = {q(g, 'ld'):.0f} + {q(g, 'str'):.0f}; {q(g, 'bow'):+.2f}" for g in G) + f" | {sum(q(g, 'lb') for g in G):.0f}")
    print("różnica do obecnego, 95% z losowania dzieł:")
    for m in M:
        if m != "obecny": print(f"  {m}: " + "; ".join("{} {:+.0f} ({:+.0f} do {:+.0f})".format(g, *przedzial(D, m, "obecny", g)) for g in G))
    # dokumenty, które najbardziej zmieniają wynik: sama nazwa publicznego dokumentu i różnice
    for g in G:
        for w in sorted({m[:-1] for m in M if m != "obecny" and m[-1] in "ab"} | {m for m in M if m != "obecny" and m[-1] not in "ab"}):
            V = [m for m in M if m == w or m[:-1] == w and m[-1] in "ab"]; ro = lambda k: sorted((mean(D[m, g][i][k] for m in V) - r[k], i) for i, r in D["obecny", g].items())
            b, l = ro("bow"), ro("lb"); print(f"{g}, {w}: wyrazy najgorsze " + ", ".join(f"{i} {x:+.1f}" for x, i in b[:5]) + f"; mediana {b[len(b) // 2][0]:+.2f} | liczby najgorsze " + ", ".join(f"{i} {x:+.0f}" for x, i in l[:-5:-1]) + "; najlepsze " + ", ".join(f"{i} {x:+.0f}" for x, i in l[:3]))
if __name__ == "__main__": main()
