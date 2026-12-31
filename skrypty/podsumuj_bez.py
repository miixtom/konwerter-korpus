#!/usr/bin/env python3
"""Odczyt próby bez treningu według dane/bez-treningu/PROGI.md: podsumuj_bez.py <katalog z wynik_*.json>. Same liczby i identyfikatory. Kod 1: dane niepełne."""
import collections, glob, json, sys
from statistics import mean
from podsumuj_krok import G, grupa
WAR = ("T1", "T2", "W1", "W2", "Z"); K = ("lg", "lm", "ld", "lb")


def wczytaj(kat):
    D = collections.defaultdict(dict); ID = collections.defaultdict(set)
    for f in glob.glob(kat + "/**/wynik_*.json", recursive=True):
        for r in json.load(open(f, encoding="utf-8")):
            g = grupa(r)
            if not g or (r["jezyk"][:2] == "en") != r["wersja"].endswith("@eng"): continue
            if r.get("lb") is not None and r.get("bow") is not None: D[r["wersja"].replace("@eng", ""), g][r["id"]] = r; ID[g].add(r["id"])
    zle = [f"{m}, {g}: brak {len(ID[g] - set(D[m, g]))}" for g in G for m in ("obecny", *WAR) if ID[g] - set(D[m, g]) or not ID[g]]
    if zle: sys.exit("NIEPEŁNE: " + "; ".join(zle))
    return D


def ocen(D):
    s = lambda m, g, *k: sum(r[x] for r in D[m, g].values() for x in k); W = {}
    for m in WAR:
        q = {g: dict(lb=s(m, g, "lb"), lb0=s("obecny", g, "lb"), dod=s(m, g, "ld") - s("obecny", g, "ld"), str=s(m, g, "lg", "lm") - s("obecny", g, "lg", "lm"),
                     bow=mean(r["bow"] - D["obecny", g][i]["bow"] for i, r in D[m, g].items())) for g in G}
        st = mean(v["lb"] / max(1, v["lb0"]) for v in q.values()); szkoda = [g for g, v in q.items() if v["bow"] < -0.05 or v["lb"] > v["lb0"] * 1.01]
        gorsze = sorted(i for g in G for i, r in D[m, g].items() if r["lb"] > D["obecny", g][i]["lb"]); lepsze = sum(r["lb"] < D["obecny", g][i]["lb"] for g in G for i, r in D[m, g].items())
        dod, strata = -sum(v["dod"] for v in q.values()), sum(v["str"] for v in q.values())
        zysk = (st <= 1 and max(v["bow"] for v in q.values()) >= 0.20) if m[0] == "T" else (st <= 0.98 and dod > 0 and dod >= 4 * strata) if m[0] == "W" else (sum(v["lb"] - v["lb0"] for v in q.values()) < 0 and not gorsze)
        W[m] = dict(q=q, st=st, szkoda=szkoda, zysk=zysk, gorsze=gorsze, lepsze=lepsze, dod=dod, strata=strata, ok=zysk and not szkoda)
    dalej = [min(p, key=lambda m: W[m]["st"]) for p in ([m for m in WAR if m[0] == r and W[m]["ok"]] for r in "TWZ") if p]
    return W, dalej


def main():
    W, dalej = ocen(wczytaj(sys.argv[1]))
    print("| Wariant | stosunek | " + " | ".join(f"{g}: dodane / zgub.+zmien. / wyrazy" for g in G) + " |\n|---|---|" + "---|" * len(G))
    for m, w in W.items(): print(f"| {m} | {w['st']:.3f} | " + " | ".join(f"{v['dod']:+d} / {v['str']:+d} (z {v['lb0']}) / {v['bow']:+.2f}" for v in w["q"].values()) + " |")
    for m, w in W.items(): print(f"{m}: zysk {'tak' if w['zysk'] else 'nie'}, szkoda: {', '.join(w['szkoda']) or 'brak'}; dokumentów lepszych {w['lepsze']}, gorszych {len(w['gorsze'])} {w['gorsze'][:12]}; mniej dodanych {w['dod']}, więcej straconych {w['strata']}")
    print("WNIOSEK: dalej idą:", ", ".join(dalej) or "żaden wariant")
if __name__ == "__main__": main()
