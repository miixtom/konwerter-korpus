#!/usr/bin/env python3
"""Zasada wyboru i progi na danych sztucznych: python3 skrypty/test_progi_proba2.py"""
import json, os, subprocess, sys, tempfile
SK = os.path.dirname(os.path.abspath(__file__)); GR = [("stare", "en", "WS"), ("stare", "pl", "WS"), ("nowe", "en", "BN"), ("nowe", "en", "OAPEN")]
def uruchom(modele, brak=()):
    """modele: nazwa → {(typ, język, źródło): (dodane, zgubione, wyrazy)}; 4 dokumenty na grupę, po dwa na połowę"""
    R = []
    for m, w in modele.items():
        for g in GR:
            for k in range(4):
                if (m, g, k) in brak: continue
                d, z, b = w.get(g, w["*"]); R.append(dict(wersja=m + ("@eng" if g[1] == "en" else ""), typ=g[0], jezyk=g[1], id=f"{g[2]}-{k}_{g[1]}", polowa="ws"[k % 2], li=50, lg=z, lm=0, ld=d, lb=d + z, bow=90 + b))
    with tempfile.TemporaryDirectory() as t:
        json.dump(R, open(t + "/wynik_0.json", "w")); p = subprocess.run([sys.executable, SK + "/progi_proba2.py", t], capture_output=True, text=True); return p.returncode, p.stdout + p.stderr
S, L, N, I = GR; O = {"*": (10, 10, 0)}; X = {"*": (10, 10, 0), S: (20, 10, 0), L: (20, 10, 0)}; baza = dict(obecny=O, nowy=X)
def spr(nazwa, w, kod, tekst=""): assert w[0] == kod and tekst in w[1], (nazwa, w[0], w[1][-1500:]); print("OK", nazwa)
spr("wszystkie progi", uruchom(baza | {"A": {"*": (9, 10, 0.1)}}), 0, "WYBRANY: A")
spr("dodane w granicy 1,44", uruchom(baza | {"A": {"*": (9, 10, 0), S: (14, 6, 0)}}), 0)
spr("dodane ponad granicą 1,44, choć poniżej połowy nadmiaru", uruchom(baza | {"A": {"*": (9, 10, 0), S: (15, 5, 0)}}), 3, "próg 1: NIESPEŁNIONY")
spr("gorszy tylko poza BN", uruchom(baza | {"A": {"*": (9, 9, 0), I: (10, 11, 0)}}), 3, "próg 3: NIESPEŁNIONY")
spr("wyrazy", uruchom(baza | {"A": {"*": (9, 9, 0), L: (9, 9, -0.31)}}), 3, "próg 4: NIESPEŁNIONY")
spr("spełniający progi przed niższą średnią", uruchom(baza | {"A": {"*": (1, 1, 0), I: (10, 11, 0)}, "B": {"*": (9, 10, 0)}}), 0, "WYBRANY: B")
spr("kontrolny K nie jest wybierany", uruchom(baza | {"K": {"*": (1, 1, 0)}, "A": {"*": (9, 10, 0)}}), 0, "WYBRANY: A")
spr("niepełny punkt przerywa", uruchom(baza | {"A": {"*": (1, 1, 0)}}, {("A", S, 0)}), 1, "NIEPEŁNY")
