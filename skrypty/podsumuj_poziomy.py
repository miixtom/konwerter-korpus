"""python3 skrypty/podsumuj_poziomy.py poziomy.jsonl > wyniki.csv"""
import csv
import json
from pathlib import Path
import sys

import numpy as np


def podsumuj(proby):
    proby = sorted(proby, key=lambda p: p["fold"])
    if [p["fold"] for p in proby] != [0, 1, 2]:
        raise ValueError("Potrzebne trzy różne podziały 0–2")
    nazwy = ["baza", "nowe", "nowe_styl", "archiwum", "archiwum_styl"]
    if any([w["wariant"] for w in p["warianty"]] != nazwy for p in proby):
        raise ValueError("Niespójne warianty")
    generator = np.random.default_rng(42)
    punkty = []
    losowania = []
    liczby = []
    for p in proby:
        # Wszystkie warianty dostają te same książki, również przy losowaniu.
        pary = np.array([w["pary"] for w in p["warianty"]])
        poprawne, n = pary[:, :, 0], pary[0, :, 1]
        if (not np.all(pary[:, :, 1] == n) or n.sum() != p["detektor"]["trafienia"]
                or n.sum() == 0 or np.any(poprawne > n)):
            raise ValueError("Niezgodny zestaw trafień")
        liczby.append(poprawne.sum(axis=1))
        punkty.append(poprawne.sum(axis=1) / n.sum())
        ix = generator.integers(len(n), size=(10000, len(n)))
        mianownik = n[ix].sum(axis=1)
        ix = ix[mianownik > 0]
        if len(ix) < 10000:
            raise ValueError("Pusta próba bootstrap, za mało książek z trafieniami")
        losowania.append(poprawne[:, ix].sum(axis=2) / mianownik)
    srednia = np.mean(punkty, axis=0)
    bootstrap = np.mean(losowania, axis=0)
    # Oprócz porównania z bazą oddzielamy efekt starszych książek od efektu stylu.
    for i, j in [(i, 0) for i in range(len(nazwy))] + [(3, 1), (4, 2), (4, 3)]:
        dol, gora = np.percentile(bootstrap[i] - bootstrap[j], [2.5, 97.5])
        czas = np.mean([p["warianty"][i]["czas_s"] for p in proby])
        yield [nazwy[i], nazwy[j], *[100 * t[i] for t in punkty], 100 * srednia[i],
               100 * (srednia[i] - srednia[j]), 100 * dol, 100 * gora,
               sum(t[i] for t in liczby), czas]


if __name__ == "__main__":
    proby = [json.loads(l) for l in Path(sys.argv[1]).read_text().splitlines() if l.strip()]
    w = csv.writer(sys.stdout, delimiter=";")
    w.writerow(["Wariant", "Porównanie z", "Podział 0 (%)", "Podział 1 (%)", "Podział 2 (%)",
                "Średnia (%)", "Zmiana (pp)", "Bootstrap 2,5% (pp)", "Bootstrap 97,5% (pp)",
                "Poprawne poziomy", "Uczenie i predykcja dodatkowego modelu (s)"])
    for row in podsumuj(proby):
        w.writerow([f"{v:.3f}".replace(".", ",") if isinstance(v, float) else v for v in row])
