#!/usr/bin/env python3
"""Wyniki dokumentów jako tabela w logu: wyniki_dok.py <katalog z wynik_*.json>. Jawne są tylko liczby i identyfikatory publicznych dokumentów.
Artefaktów nie da się pobrać z sesji Claude, a log tak. Kolumny: model, grupa, dokument, liczb we wzorcu (gdy podane), dodane, zgubione, zmienione, wszystkie, wyrazy."""
import glob, json, sys
from podsumuj_krok import grupa
W = set()
for f in glob.glob(sys.argv[1] + "/**/wynik_*.json", recursive=True):
    for r in json.load(open(f, encoding="utf-8")):
        g = grupa(r)
        if not g or (r["jezyk"][:2] == "en") != r["wersja"].endswith("@eng") or r.get("lb") is None or r.get("bow") is None: continue
        W.add("\t".join(map(str, ("DOK", r["wersja"].replace("@eng", ""), g, r["id"], r.get("ln", r.get("lw", "")), r["ld"], r["lg"], r["lm"], r["lb"], round(r["bow"], 3)))))
        pola = sorted(r)
print("POLA", pola); print("\n".join(sorted(W)))
