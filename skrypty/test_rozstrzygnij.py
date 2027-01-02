"""Werdykt próby rozstrzygającej na zmyślonych tablicach: trzy stany, każdy warunek osobno, kontrola czułości."""
import os, subprocess, sys, tempfile
import numpy as np
import test_wybor_przepisu as T
from rozstrzygnij import GRUPY, werdykt
g = np.random.default_rng(3); N = (210, 106, 96)
def tab(f, w=0.1, zm=None):
    P = {}
    for k, n in zip(GRUPY, N): o = g.poisson(g.gamma(0.6, 8, n)).astype(float); P[k] = np.c_[o, np.full(n, 97.0), g.poisson(o * f.get(k, 1.0)), 97 + w + g.normal(0, 0.5, n)]
    if zm: zm(P)
    return P
L = {k: 0.8 for k in GRUPY}; s = lambda W, p: {x[0]: x[1] for x in W if x[0].startswith(p)}
assert werdykt(tab(L))[0] == "PRZYJĘTY"; assert werdykt(tab({k: 1.3 for k in GRUPY}))[0] == "ODRZUCONY"
assert werdykt(tab(dict(L, XX=1.15)))[0] != "PRZYJĘTY"; w, W = werdykt(tab(dict(L, XX=1.7))); assert w == "ODRZUCONY" and s(W, "1.")["1. typowy dokument, XX"] == "✗", "strata w jednej grupie nie ginie w średniej"
w, W = werdykt(tab({}, 0.1)); assert w != "PRZYJĘTY", "równy model nie dowodzi niczego w każdej grupie"
w, W = werdykt(tab(L, -0.6)); assert w == "ODRZUCONY" and set(s(W, "3.").values()) == {"✗"}
def wielka(P): P["XX"][0] = (900, 90, 2600, 90)                 # jeden ogromny dokument: widzi go warunek 2, choć typowy dokument jest lepszy
w, W = werdykt(tab(L, zm=wielka)); assert w != "PRZYJĘTY" and s(W, "2.")["2. wszystkie błędy, średnia grup"] != "✓"
def katastrofy(P): P["XX"][:14, 3] -= 9
w, W = werdykt(tab(L, zm=katastrofy)); assert w != "PRZYJĘTY" and s(W, "4.")["4. duże straty w dokumentach"] != "✓"
# cała droga z plików, z kontrolą czułości
def pliki(nowy, kontrola, n=N):
    st = lambda v: (lambda i, t, j: int(v * (1 + int("".join(c for c in i if c.isdigit())) % 9))); M = {"obecny": (st(10), 0), "N": (st(nowy), .1), "K": (st(kontrola), .1)}
    with tempfile.TemporaryDirectory() as t:
        T.plik(t + "/d", [(f"WS-en-{i}_en", "stare", "en") for i in range(n[0])] + [(f"WS-pl-{i}_pl", "stare", "pl") for i in range(n[1])], M); T.plik(t + "/x", [(f"WS-en-{i}_en", "stare", "en") for i in range(n[2])], M)
        r = subprocess.run([sys.executable, T.SK + "/rozstrzygnij.py", t + "/d", t + "/x", "N", "K"], capture_output=True, text=True); return r.returncode, r.stdout.strip().split("\n")[-1], r.stderr
assert pliki(8, 14)[:2] == (0, "WERDYKT: PRZYJĘTY"), pliki(8, 14); assert pliki(14, 14)[1] == "WERDYKT: ODRZUCONY"; assert "NIEWAŻNY" in pliki(8, 8)[1]
assert pliki(8, 14, (210, 106, 60))[0] == 1, "za mało dokumentów"
print("rozstrzygnij: 12 z 12")
