#!/usr/bin/env python3
"""Kontrola K na znanych skanach. Argumenty to osobne katalogi liczby-* z przebiegów 53285728498 i 53288894044."""
import csv
from pathlib import Path
import sys
from podsumuj_duzy import wczytaj
from rozstrzygnij import GRUPY, tablice, werdykt
from wybor_przepisu import XX


def kontrola(stare, xx):
    d, md = wczytaj(stare, None)
    x, mx = wczytaj(xx, None)
    if set(md) != {"K", "obecny"} or md != mx:
        sys.exit("Oczekiwano tylko modelu K i obecnego w obu przebiegach")
    # Identyfikatory są istotne, bo obie serie angielskie mają taki sam typ.
    plik = Path(__file__).resolve().parents[1] / "dane/czyste/ocena/dobor_SG_dok.tsv"
    wzorzec = {g: set() for g in GRUPY}
    with plik.open(encoding="utf-8") as f:
        for _, model, grupa, dokument, *_ in csv.reader(f, delimiter="\t"):
            if model == "obecny" and grupa in wzorzec:
                wzorzec[grupa].add(dokument)
    for g, n in zip(GRUPY, (44, 44, 70)):
        wyniki = x["obecny", XX] if g == "XX" else d["obecny", g]
        if len(wyniki) != n or set(wyniki) != wzorzec[g]:
            sys.exit(f"{g} – oczekiwano {n} dokumentów z próby S i G, zgodnych {len(wzorzec[g].intersection(wyniki))}")
    p = tablice(d, x, "K")
    wynik, warunki = werdykt(p)
    print("K:", wynik, "– dzieł", {g: len(p[g]) for g in GRUPY})
    for nazwa, stan, opis in warunki:
        print(stan, nazwa, "|", opis)
    if wynik == "PRZYJĘTY":
        sys.exit("Kontrola przeszła. Nie zamrażać zasad.")


if __name__ == "__main__":
    kontrola(*sys.argv[1:])
