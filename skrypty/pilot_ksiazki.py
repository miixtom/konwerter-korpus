"""Porównanie wariantów wykrywania nagłówków na tych samych książkach.

Wejście: ZRZUT z trenuj_c.py, pełne wiersze, po jednej wersji na OAI.
Tylko eksperyment: 4 klasy (pozostałe, nag1–3), bez eksportu do aplikacji.
"""
import json
import sys
import time

import lightgbm as lgb
import numpy as np


UDZIAL_TLA = 0.12


def ocena(p, y, prog):
    wykryte = p[:, 1:].sum(axis=1) >= prog
    trafione = wykryte & (y > 0)
    poziom = 1 + p[:, 1:].argmax(axis=1)
    tp = int(trafione.sum())
    return {
        "F1": 2 * tp / max(1, int(wykryte.sum() + (y > 0).sum())),
        "poziom": int(((poziom == y) & trafione).sum()) / max(1, tp),
        "trafienia": tp,
        "wykryte": int(wykryte.sum()),
        "wzorzec": int((y > 0).sum()),
    }


def detektor(x, y, g, ksiazka, nowe, koszyk, wariant, probka):
    wal = nowe & ksiazka & (koszyk >= 15) & (koszyk < 25)
    test = nowe & ksiazka & (koszyk < 15)
    trening = (koszyk >= 25) & (nowe | (ksiazka & (wariant == "archiwum")))
    if not wal.any() or not test.any() or not trening.any():
        raise ValueError("Pusty podział danych")
    start = time.perf_counter()
    indeks = np.flatnonzero(trening[g] & probka)
    wagi = np.where(y[indeks] == 0, 1 / UDZIAL_TLA, 1.0)
    if wariant == "waga":
        suma = wagi.sum()
        wagi[ksiazka[g[indeks]]] *= 2
        wagi *= suma / wagi.sum()
    parametry = dict(objective="multiclass", num_class=4, num_threads=4,
                     learning_rate=0.15, num_leaves=31, min_data_in_leaf=50,
                     max_bin=31, verbosity=-1, deterministic=True, force_col_wise=True)
    model = lgb.train(parametry, lgb.Dataset(x[indeks], y[indeks], weight=wagi), 50)
    czas = time.perf_counter() - start
    pw = model.predict(x[wal[g]], num_threads=4)
    yw = y[wal[g]]
    prog = max(np.arange(0.05, 0.96, 0.025), key=lambda t: ocena(pw, yw, t)["F1"])
    pt = model.predict(x[test[g]], num_threads=4)
    yt = y[test[g]]
    gt = g[test[g]]
    return pt, yt, gt, prog, dict(ksiazki_trening=int((trening & ksiazka).sum()),
                                  ksiazki_test=int(test.sum()), ksiazki_wal=int(wal.sum()),
                                  wiersze=len(indeks), trening_s=round(czas, 3))


def porownaj(x, y, g, ksiazka, nowe, koszyk, fold, wariant, probka):
    pt, yt, gt, prog, opis = detektor(x, y, g, ksiazka, nowe, koszyk, wariant, probka)
    wyniki = ocena(pt, yt, prog)
    wyniki["F1_srednia_ksiazek"] = np.mean([
        ocena(pt[gt == k], yt[gt == k], prog)["F1"] for k in np.unique(gt)
    ])
    print(json.dumps(dict(fold=fold, wariant=wariant, prog=prog, **opis, **wyniki)), flush=True)


def wczytaj(plik):
    with np.load(plik) as dane:
        if not dane["pelne_wiersze"] or not dane["grupa_oai"]:
            raise ValueError("Wymagany podział OAI, TEKST_PROBKA=1 i AUG=0")
        x, g = dane["X"], dane["G"]
        role = list(dane["ROLE"])
        etykiety = dane["Y"]
        y = np.zeros(len(g), dtype=np.int32)
        for nr in (1, 2, 3):
            y[etykiety == role.index(f"nag{nr}")] = nr
        grupy = dane["grupa"]
        rodzaj = dane["rodzaj"]
        cechy = list(dane["cechy"])
        kolumna = cechy.index("stroke_rel")
    aktywne = np.unique(g)
    if len(set(grupy[aktywne])) != len(aktywne):
        raise ValueError("Wybierz tylko jedną wersję każdego OAI")
    kosz = np.array([int(h, 16) % 100 for h in grupy])
    nowe = np.zeros(len(grupy), dtype=bool)
    nowe[g[np.isfinite(x[:, kolumna])]] = True
    nowe &= np.isin(rodzaj, ["books", "articles"])
    ksiazka = (rodzaj == "books") & np.isin(np.arange(len(grupy)), aktywne)
    if not (ksiazka & ~nowe).any():
        raise ValueError("Brak starszych książek bez pomiaru grubości pisma")
    # Identyczna próbka pozostałych wierszy we wszystkich wariantach.
    probka = (y > 0) | (np.random.default_rng(42).random(len(g)) < UDZIAL_TLA)
    return x, y, g, ksiazka, nowe, kosz, probka, cechy


def main(plik):
    x, y, g, ksiazka, nowe, kosz, probka, _ = wczytaj(plik)
    warianty = ["baza", "waga", "archiwum"]
    for fold in range(3):
        for wariant in warianty[fold:] + warianty[:fold]:
            porownaj(x, y, g, ksiazka, nowe, (kosz + 25 * fold) % 100,
                     fold, wariant, probka)


if __name__ == "__main__":
    main(sys.argv[1])
