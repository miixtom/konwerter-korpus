"""E5: stałe wykrycia, zmieniamy tylko sposób ustalania poziomu nagłówka.

python3 skrypty/poziomy_ksiazek.py pilot.npz > poziomy.jsonl
Dane i podział jak w PILOT-ksiazki.md. Żadnych tekstów ani tytułów w wynikach.
"""
import json
from pathlib import Path
import sys
import time

import lightgbm as lgb
import numpy as np

from pilot_ksiazki import detektor, ocena, wczytaj


def kontekst(x, g, cechy):
    """Częstość i ranga stylów w obrębie książki, bez dostępu do etykiet."""
    def kolumna(nazwa):
        return x[:, cechy.index(nazwa)]

    # Krótkie, wyodrębnione wiersze jako przybliżenie tytułów również w starszym OCR.
    kandydat = ((kolumna("words") <= 20) & (kolumna("alpha") > 0.3)
                & (kolumna("toc_page") == 0) & (kolumna("rep_edge") < 0.1)
                & ((kolumna("gap_up") > 0.7) | (kolumna("numbering") == 1)))
    stopien = np.rint(kolumna("h_body") * 10).astype(int)
    wersaliki = kolumna("upper") > 0.8
    wynik = np.zeros((len(g), 4), dtype=np.float32)
    if np.any(g[1:] < g[:-1]):
        raise ValueError("Wiersze dokumentu muszą być zgrupowane")
    granice = np.r_[0, np.flatnonzero(g[1:] != g[:-1]) + 1, len(g)]
    for a, b in zip(granice[:-1], granice[1:]):
        h = stopien[a:b]
        maska = kandydat[a:b]
        rozmiary, liczby = np.unique(h[maska], return_counts=True)
        czeste = rozmiary[(liczby >= 3) & (rozmiary > 10)]
        wynik[a:b, 0] = len(czeste) - np.searchsorted(czeste, h, side="right")
        wynik[a:b, 1] = len(czeste)
        styl = h * 2 + wersaliki[a:b]
        _, indeks = np.unique(styl, return_inverse=True)
        czestosc = np.bincount(indeks[maska], minlength=indeks.max() + 1)
        wynik[a:b, 2] = czestosc[indeks]
        wynik[a:b, 3] = czestosc[indeks] / np.maximum(1, np.bincount(indeks)[indeks])
    return wynik


def miary(wariant, poziom, prawda, trafienia, grupy, czas, ile):
    zgodne = (poziom == prawda) & trafienia
    pary = []
    for k in np.unique(grupy):
        w = grupy == k
        pary.append([int(zgodne[w].sum()), int(trafienia[w].sum())])
    return dict(wariant=wariant, poprawne=int(zgodne.sum()), pary=pary,
                poziom=float(zgodne.sum() / max(1, trafienia.sum())),
                czas_s=round(czas, 4), trening_nag=ile)


def detektor_c(katalog, x, y, g, cechy, nowe, ksiazka, podzial):
    """Odtwórz test C10 przed ograniczeniem oceny do książek."""
    raport = json.loads((katalog / "wyniki.json").read_text())
    if (katalog / "cechy.txt").read_text().strip().split(",") != cechy:
        raise ValueError("Inna kolejność cech")
    bledy = [k for k, v in raport["zalozenia"].items() if not v["ok"]]
    if bledy:
        # Tylko analiza nagłówków. Zachowaj błąd C4 w raporcie eksperymentu.
        c4 = raport["zalozenia"]["C4_licznosc_rol"]
        if bledy != ["C4_licznosc_rol"] or any(r.startswith("nag") for r in c4["za_malo"]):
            raise ValueError(raport["wynik"])
        for r in c4["za_malo"]:
            print(f"{katalog}: C4 {r}, trening {c4['trening'][r]}/1000, "
                  f"test {c4['test'][r]}/200. Tylko pomiar.", file=sys.stderr)
    cele = raport["zalozenia"]["C10_cele_O2_O3"]
    prog = cele["prog"]
    model = lgb.Booster(model_file=str(katalog / "model.txt"))
    test = np.flatnonzero((nowe & (podzial < 15))[g])
    start = time.perf_counter()
    p = model.predict(x[test], num_threads=2)
    czas = time.perf_counter() - start
    nag = [raport["role"].index(f"nag{i}") for i in (1, 2, 3)]
    pt = np.column_stack((1 - p[:, nag].sum(axis=1), p[:, nag]))
    miara = ocena(pt, y[test], prog)
    if (round(miara["F1"], 4) != cele["O2_F1"]
            or round(miara["poziom"], 4) != cele["O3_poziom_trafny"]):
        raise ValueError("Inny podział lub dane niż w raporcie treningu C")
    maska = ksiazka[g[test]]
    wybrane = test[maska]
    return pt[maska], y[wybrane], g[wybrane], prog, dict(
        straznik=raport["wynik"], predykcja_c_s=round(czas, 3),
        ksiazki_test=len(np.unique(g[wybrane])))


def main(plik, modele=None):
    x, y, g, ksiazka, nowe, kosz, probka, cechy = wczytaj(plik)
    start = time.perf_counter()
    styl = kontekst(x, g, cechy)
    czas_stylu = time.perf_counter() - start
    for fold in range(3):
        podzial = (kosz + 25 * fold) % 100
        if modele:
            dane = detektor_c(Path(modele) / str(fold), x, y, g, cechy, nowe, ksiazka, podzial)
        else:
            dane = detektor(x, y, g, ksiazka, nowe, podzial, "baza", probka)
        pt, yt, gt, prog, opis = dane
        test = np.flatnonzero((ksiazka & nowe & (podzial < 15))[g])
        wykryte = pt[:, 1:].sum(axis=1) >= prog
        if not np.array_equal(gt, g[test]) or not np.array_equal(yt, y[test]):
            raise ValueError("Niezgodny podział testowy")
        idx = test[wykryte]
        prawda = yt[wykryte]
        trafienia = prawda > 0
        grupy = gt[wykryte]
        poziom = 1 + pt[wykryte, 1:].argmax(axis=1)
        wyniki = [miary("baza", poziom, prawda, trafienia, grupy, 0, 0)]
        for starsze in (False, True):
            dokumenty = ksiazka & (podzial >= 25) & (nowe | starsze)
            train = np.flatnonzero(dokumenty[g] & (y > 0))
            if np.intersect1d(g[train], gt).size:
                raise ValueError("Książka testowa w treningu")
            for ranga in (False, True):
                start = time.perf_counter()
                xt, xp = x[train], x[idx]
                if ranga:
                    xt = np.column_stack((xt, styl[train]))
                    xp = np.column_stack((xp, styl[idx]))
                param = dict(objective="multiclass", num_class=3, num_threads=2,
                             learning_rate=0.1, num_leaves=15, min_data_in_leaf=30,
                             deterministic=True, force_col_wise=True, verbosity=-1)
                model = lgb.train(param, lgb.Dataset(xt, y[train] - 1), 50)
                poziom = model.predict(xp, num_threads=2).argmax(axis=1) + 1
                nazwa = ("archiwum" if starsze else "nowe") + ("_styl" if ranga else "")
                wyniki.append(miary(nazwa, poziom, prawda, trafienia, grupy,
                                    time.perf_counter() - start, len(train)))
        print(json.dumps(dict(fold=fold, czas_stylu_s=round(czas_stylu, 3),
                              detektor=ocena(pt, yt, prog), warianty=wyniki, **opis)), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
