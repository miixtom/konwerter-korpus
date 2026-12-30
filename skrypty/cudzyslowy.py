#!/usr/bin/env python3
"""Wikiźródła: proste cudzysłowy i apostrofy we wzorcu, gdy druk ma pochyłe. Znak zmienia wyłącznie dowód z obrazu: odczyt linii OFICJALNYM modelem w tym
samym miejscu ORAZ to, że cały dokument jest drukowany pochyłymi. Sam odczyt linii nie wystarcza w żadną stronę (obejrzane 29.12): „residents'” prostym drukiem
bywa czytane jako „residents’” (27 z 27 linii z PDF), a pochyłe „there’s” jako „there's” (11 z 20 linii Wikiźródeł).
Dokument: pochyły, gdy co najmniej 3 odczyty i 60% z nich jest pochyłych; prosty, gdy co najmniej 3 odczyty i najwyżej 15% pochyłych; inaczej niepewny.
Linia z prostym znakiem: „popraw” w pochyłym, gdy każdy prosty znak ma pochyły odczyt tej samej rodziny; „bez zmian” w prostym, gdy każdy odczytano jako prosty;
w każdym innym przypadku „odrzuć”. Tekst poprawionej linii różni się od wzorca tylko tymi znakami. Publikacji z PDF (BN-) skrypt nie dotyka: ich znaki pochodzą z pliku.
Użycie: cudzyslowy.py <katalog linii>  — poprawia i usuwa pary w miejscu; wypisuje same liczby. OFIC: katalog z oficjalnym modelem."""
import collections, glob, os, sys
from concurrent.futures import ThreadPoolExecutor
from rapidfuzz.distance import Levenshtein as Lv

RODZINA = {'"': "“”„", "'": "’‘"}


def pary(gt, o):
    """Dla każdego prostego znaku wzorca: (pozycja, znak odczytu w tym miejscu albo None). Zamiana liczy się tylko 1:1."""
    P = {}
    for op in Lv.opcodes(gt, o):
        if op.tag in ("equal", "replace"):
            for k in range(op.src_end - op.src_start): P[op.src_start + k] = o[op.dest_start + k]
    return [(i, P.get(i)) for i, c in enumerate(gt) if c in RODZINA]


def strona_zla(gt, i, z):
    """Odczyt przeczy układowi tekstu albo znak może być primem („S'”, „15'”), a nie apostrofem."""
    przed, po = gt[i - 1:i], gt[i + 1:i + 2]
    if z in "“„": return przed.isalnum()
    if z == "”": return (not przed or przed == " ") and po.isalnum() or przed.isdigit()
    if z == "‘": return przed.isalnum()
    return not po.isalpha() and (przed.isdigit() or przed.isalpha() and not gt[max(0, i - 2):i - 1].isalnum())


def dokument(P):
    """Rodzaj druku z wszystkich prostych znaków dokumentu: lista (znak wzorca, odczyt)."""
    k = sum(1 for g, z in P if z and z in RODZINA[g]); p = sum(1 for g, z in P if z == g); n = k + p
    return "niepewny" if n < 3 or 0.15 < k / n < 0.6 else "pochyły" if k / n >= 0.6 else "prosty"


def decyzja(gt, o, druk):
    P = pary(gt, o)
    if not P: return "bez zmian", gt
    if druk == "prosty" and all(z == gt[i] for i, z in P): return "bez zmian", gt
    if druk != "pochyły" or any(not z or z not in RODZINA[gt[i]] or strona_zla(gt, i, z) for i, z in P): return "odrzuć", gt
    t = list(gt)
    for i, z in P: t[i] = z
    return "popraw", "".join(t)


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from czyste_linie import odczyt
    D = collections.defaultdict(list); n = collections.Counter(); S = []
    for f in sorted(glob.glob(sys.argv[1] + "/**/WS-*.jpg", recursive=True)):
        t = open(f[:-4] + ".gt.txt", encoding="utf-8").read().strip(); d = os.path.basename(f).rsplit("_", 2)[0].rstrip("abc"); n[d[-2:] + " wszystkich linii"] += 1
        if set(t) & set(RODZINA): S.append((f, t, d))
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex: O = list(ex.map(lambda x: odczyt(x[0], {"pl": "pol", "en": "eng"}[x[2][-2:]]), S))
    for (f, t, d), o in zip(S, O): D[d] += [(t[i], z) for i, z in pary(t, o)]
    R = {d: dokument(P) for d, P in D.items()}; n.update(f"{d[-2:]} dokumentów, druk {r}" for d, r in R.items())
    for (f, t, d), o in zip(S, O):
        s, w = decyzja(t, o, R[d]); n[f"{d[-2:]} linii: {s}"] += 1; g = f[:-4] + ".gt.txt"
        if s == "popraw": open(g, "w", encoding="utf-8").write(w + "\n")
        if s == "odrzuć": os.remove(f); os.remove(g)
    for k, v in sorted(n.items()): print(f"{k}: {v}")


if __name__ == "__main__": main()
