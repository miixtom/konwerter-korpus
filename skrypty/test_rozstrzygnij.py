"""Werdykt próby rozstrzygającej na zmyślonych tablicach: trzy stany, każdy warunek osobno, kontrola czułości."""
import os, subprocess, sys, tempfile
import numpy as np
import test_wybor_przepisu as T
from rozstrzygnij import GRUPY, ogon, udzial, werdykt
g = np.random.default_rng(3); N = (203, 103, 84)
def tab(f, w=0.1, zm=None):
    P = {}
    # oba modele losują błędy wokół tej samej trudności dzieła; losowanie wokół wyniku obecnego modelu dawałoby nowemu niezasłużoną przewagę w średniej logarytmów
    for k, n in zip(GRUPY, N): t = g.gamma(0.6, 8, n); P[k] = np.c_[g.poisson(t).astype(float), np.full(n, 97.0), g.poisson(t * f.get(k, 1.0)), 97 + w + g.normal(0, 0.5, n)]
    if zm: zm(P)
    return {k: np.c_[a, a[:, 0], np.zeros(len(a)), a[:, 2], np.zeros(len(a))] for k, a in P.items()}
L = {k: 0.8 for k in GRUPY}; s = lambda W, p: {x[0]: x[1] for x in W if x[0].startswith(p)}
assert werdykt(tab(L))[0] == "PRZYJĘTY"; assert werdykt(tab({k: 1.3 for k in GRUPY}))[0] == "ODRZUCONY"
assert werdykt(tab(dict(L, XX=1.15)))[0] != "PRZYJĘTY"; w, W = werdykt(tab(dict(L, XX=1.7))); assert w == "ODRZUCONY" and s(W, "1.")["1. typowe dzieło, XX"] == "✗", "strata w jednej grupie nie ginie w średniej"
assert sum(werdykt(tab({}, 0.1))[0] == "PRZYJĘTY" for _ in range(200)) <= 20, "równy model przechodzi najwyżej przypadkiem"
w, W = werdykt(tab(L, -0.6)); assert w == "ODRZUCONY" and set(s(W, "3.").values()) == {"✗"}
def wielka(P): P["XX"][0] = (900, 90, 2600, 90)                 # jeden ogromny dokument: widzi go warunek 2, choć typowe dzieło jest lepszy
w, W = werdykt(tab(L, zm=wielka)); assert w != "PRZYJĘTY" and s(W, "5a")["5a. zwykła suma błędów, XX"] == "?"
def katastrofy(P): P["XX"][:14, 3] -= 9
w, W = werdykt(tab(L, zm=katastrofy)); assert w != "PRZYJĘTY" and s(W, "4.")["4. dzieła z dużą stratą"] != "✓"
# przykład Codexa (PR 30): dwie grupy lepsze, a w XX wszystkie trudne dokumenty gorsze o 30%
C = {k: np.tile([5., 97., 4., 97., 0, 0, 0, 0], (n, 1)) for k, n in zip(GRUPY, N)}; C["XX"] = np.array([[50., 97., 65., 97., 0, 0, 0, 0]] * 10 + [[0., 97., 0., 97., 0, 0, 0, 0]] * 74); w, W = werdykt(C); assert w == "ODRZUCONY" and s(W, "2b")["2b. dzieła ważone błędami, XX"] == "✗"
# drugi przykład: łatwe dzieła poprawione o jeden błąd nie mogą zasłonić trudnych gorszych o 30%
C["XX"] = np.array([[50., 97., 65., 97., 0, 0, 0, 0]] * 10 + [[3., 97., 2., 97., 0, 0, 0, 0]] * 74); w, W = werdykt(C); assert w != "PRZYJĘTY" and s(W, "5b")["5b. same trudne dzieła, XX"] == "?"
# trzeci: w próbie nie trafiło się żadne trudne dzieło, więc brak rozrzutu nie jest dowodem
C["XX"] = np.tile([3., 97., 3., 97., 0, 0, 0, 0], (84, 1)); w, W = werdykt(C); assert w != "PRZYJĘTY" and s(W, "2b")["2b. dzieła ważone błędami, XX"] == "?"
# granice częstości dokładne także przy kilku zdarzeniach (przykład Codexa: 4 z 412 daje 2,21%)
assert abs(udzial(4, 412)[1] - 0.0221) < 1e-4 and udzial(0, 100)[0] == 0 and abs(ogon(3, 400, udzial(3, 400)[1]) - 0.05) < 1e-6
# cała droga z plików, z kontrolą czułości
def pliki(nowy, kontrola, n=N, pelny=False):
    st = lambda v: (lambda i, t, j: int(v * (1 + int("".join(c for c in i if c.isdigit())) % 9))); M = {"obecny": (st(10), 0), "N": (st(nowy), .1), "K": (st(kontrola), .1 if kontrola != 10 else 0)}
    with tempfile.TemporaryDirectory() as t:
        T.plik(t + "/d", [(f"WS-en-{i}_en", "stare", "en") for i in range(n[0])] + [(f"WS-pl-{i}_pl", "stare", "pl") for i in range(n[1])], M); T.plik(t + "/x", [(f"WS-en-{i}_en", "stare", "en") for i in range(n[2])], M)
        r = subprocess.run([sys.executable, T.SK + "/rozstrzygnij.py", t + "/d", t + "/x", "N", "K"], capture_output=True, text=True); return r.returncode, r.stdout if pelny else r.stdout.strip().split("\n")[-1], r.stderr
assert pliki(8, 14)[:2] == (0, "WERDYKT: PRZYJĘTY"), pliki(8, 14); assert pliki(14, 15)[1] == "WERDYKT: ODRZUCONY"; assert pliki(14, 14)[0] == 1, "kandydat równy kontroli to zły model"; r = pliki(7, 8, pelny=True); assert "NIEWAŻNY" in r[1] and "N:" not in r[1], "przy nieważnym teście wynik kandydata zostaje zakryty"
r = pliki(8, 10, pelny=True); assert r[0] == 1 and "te same wyniki" in r[2] and "N:" not in r[1], "zła kontrola przerywa przed pokazaniem kandydata"
assert pliki(8, 14, (203, 103, 60))[0] == 1, "za mało dokumentów"
# 5c: 80 → 10 dopisanych ukrywa 20 → 80 zgubionych i zmienionych.
# Pięć trudnych dzieł po 20 → 18 błędów. Pozostałe są bezbłędne.
def straty(przed, po):
    P = {g: np.zeros((n, 8)) for g, n in zip(GRUPY, N)}
    for a in P.values():
        a[:, [1, 3]] = 97
        a[:5, [0, 2]] = 20
    a = P["XX"]
    for total, col, ile, minimum in [(0, 4, przed, 20), (2, 6, po, 18)]:
        a[:5, total] = max(minimum, (ile + 4) // 5)
        a[:5, col] = ile // 10
        a[:5, col + 1] = ile // 5 - ile // 10
        a[:ile % 5, col + 1] += 1
    return werdykt(P)
w, W = straty(20, 80)
assert w == "NIEROZSTRZYGNIĘTY" and [t for t, stan, _ in W if stan != "✓"] == ["5c. zgubione i zmienione liczby, XX"]
for przed, limit in [(0, 10), (20, 30), (100, 110), (111, 122), (200, 220)]:
    for po, oczekiwany in [(limit, "✓"), (limit + 1, "?")]:
        assert s(straty(przed, po)[1], "5c")["5c. zgubione i zmienione liczby, XX"] == oczekiwany

# Dwa tomy wspólnego dzieła, z różnymi liczbami błędów obu typów.
from unittest.mock import patch
from rozstrzygnij import tablice
D = {(m, k): {"a": dict(lb=9, bow=90, lg=1, lm=2), "b": dict(lb=7, bow=94, lg=3, lm=1)}
     for m in ("obecny", "N") for k in GRUPY[:2]}
D["N", "stare ang."]["b"].update(lg=0, lm=4)
with patch("rozstrzygnij.dziela", return_value={"a": "ab", "b": "ab"}):
    assert tablice(D, D, "N")["XX"].tolist() == [[16, 92, 16, 92, 4, 3, 1, 6]]
print("rozstrzygnij: testy zaliczone, w tym 5c i łączenie tomów")
