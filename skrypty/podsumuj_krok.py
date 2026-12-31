#!/usr/bin/env python3
"""Odczyt trzeciego doświadczenia dokładnie według HIPOTEZA-ENG.md: podsumuj_krok.py <katalog z wynik_*.json>. Same liczby. Kod 1: dane niepełne."""
import collections, glob, json, sys
from statistics import mean
G = {"stare ang.": ("stare", "en", None), "stare pol.": ("stare", "pl", None), "wsp. ang. BN": ("nowe", "en", False), "wsp. ang. spoza BN": ("nowe", "en", True)}
PARY = {k: [k + "a", k + "b"] for k in ("K1", "S1", "F1", "SF1")}; WAR = dict(PARY, K3=["K3a"], SF3=["SF3a"], K10=["K10a"]); ODN = ["nowy", "PBo", "K1aO", "SF1aO"]


def grupa(r): return next((g for g, (t, j, i) in G.items() if r["typ"] == t and r["jezyk"][:2] == j and (i is None or i != r["id"].startswith("BN-"))), None)


def wczytaj(kat):
    D = collections.defaultdict(dict); ID = collections.defaultdict(set)
    for f in glob.glob(kat + "/**/wynik_*.json", recursive=True):
        for r in json.load(open(f, encoding="utf-8")):
            g = grupa(r)
            if not g or (r["jezyk"][:2] == "en") != r["wersja"].endswith("@eng"): continue
            if r.get("lb") is not None and r.get("bow") is not None: D[r["wersja"].replace("@eng", ""), g][r["id"]] = r; ID[g].add(r["id"])
    M = ["obecny", *ODN, *(p for w in WAR.values() for p in w)]
    zle = [f"{m}, {g}: brak {len(ID[g] - set(D[m, g]))}" for g in G for m in M if ID[g] - set(D[m, g]) or not ID[g]]
    if zle: sys.exit("NIEPEŁNE: " + "; ".join(zle))      # dokument wypada tylko wtedy, gdy nie ma go u żadnego modelu
    return D


def licz(D):
    s = lambda m, g, k: sum(r[k] for r in D[m, g].values()); O = {(g, k): s("obecny", g, k) for g in G for k in ("ld", "lb")}
    def punkt(m): return {g: dict(ld=s(m, g, "ld"), str=s(m, g, "lg") + s(m, g, "lm"), lb=s(m, g, "lb"), bow=mean(r["bow"] - D["obecny", g][i]["bow"] for i, r in D[m, g].items())) for g in G}
    P = {m: punkt(m) for m in ["obecny", *ODN, *(p for w in WAR.values() for p in w)]}
    iloraz = lambda m: mean(P[m][g]["lb"] / max(1, O[g, "lb"]) for g in G)
    return P, iloraz


def werdykt(P, iloraz):
    W = {}
    for w, p in WAR.items():
        if w == "K10": continue                            # odtworzenie dawnego kroku, tylko odniesienie
        W[w] = (mean(map(iloraz, p)), min(mean(P[x][g]["bow"] for x in p) for g in G))
    dobre = {w: v for w, v in W.items() if v[1] >= -0.30}
    if not dobre: n = max(W, key=lambda w: W[w][1]); return W, n, "BRAK DOBREGO PRZEPISU: żaden wariant nie mieści się w 0,30 pkt wyrazów; najmniejsza strata " + n
    n = min(dobre, key=lambda w: dobre[w][0]); return W, n, ("próba rozstrzygająca przepisem " if W[n][0] <= 1.05 else "bez próby rozstrzygającej, najlepszy ") + f"{n} (średnia stosunków {W[n][0]:.3f})"


def main():
    P, iloraz = licz(wczytaj(sys.argv[1]))
    print("| Punkt | stosunek błędów | " + " | ".join(f"{g}: dodane / zgub.+zmien. / wyrazy" for g in G) + " |\n|---|---|" + "---|" * len(G))
    for m in sorted(P, key=iloraz): print(f"| {m} | {iloraz(m):.3f} | " + " | ".join(f"{v['ld']} / {v['str']} / {v['bow']:+.2f}" for v in P[m].values()) + " |")
    E = {"śmieci": (("S1", "SF1"), ("K1", "F1")), "słaby tekst": (("F1", "SF1"), ("K1", "S1"))}
    for nazwa, (z, bez) in E.items():
        for g in G:
            for k in ("ld", "str", "bow"):
                x = [mean(P[w + p][g][k] for w in z) - mean(P[w + p][g][k] for w in bez) for p in "ab"]; szum = mean(abs(P[w + "a"][g][k] - P[w + "b"][g][k]) for w in PARY)
                print(f"{nazwa}, {g}, {dict(ld='dodane', str='zgub.+zmien.', bow='wyrazy')[k]}: {mean(x):+.2f} (a {x[0]:+.2f}, b {x[1]:+.2f}; szum {szum:.2f}) {'' if abs(mean(x)) > szum and x[0] * x[1] > 0 else 'nierozstrzygnięte'}")
    W, _, t = werdykt(P, iloraz)
    for w, (i, b) in sorted(W.items(), key=lambda x: x[1]): print(f"{w}: stosunek {i:.3f}, najgorsza grupa wyrazów {b:+.2f}")
    print("WNIOSEK:", t)
if __name__ == "__main__": main()
