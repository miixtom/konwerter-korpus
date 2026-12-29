#!/usr/bin/env python3
"""Proste cudzysłowy i apostrofy we wzorcu („"”, „'”), gdy druk ma pochyłe. Znak zmienia wyłącznie dowód z obrazu: odczyt linii OFICJALNYM modelem
w tym samym miejscu. decyzja(wzorzec, odczyt) → (stan, tekst):
  „bez zmian”  nie ma prostych znaków albo odczyt też widzi prosty;
  „popraw”     każdy prosty znak ma w odczycie pochyły odpowiednik tej samej rodziny; tekst różni się tylko tymi znakami;
  „odrzuć”     przy choć jednym prostym znaku brak dowodu (nic, inny znak albo niespójna strona cudzysłowu).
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
    """Otwierający cudzysłów po literze albo zamykający przed literą i po spacji: odczyt przeczy układowi tekstu."""
    przed, po = gt[i - 1:i], gt[i + 1:i + 2]
    if z in "“„": return przed.isalnum()
    if z == "”": return (not przed or przed == " ") and po.isalnum()
    if z == "‘": return przed.isalnum()
    return False


def decyzja(gt, o):
    P = pary(gt, o); t = list(gt); zm = 0
    for i, z in P:
        if z == gt[i]: continue
        if z is None or z not in RODZINA[gt[i]] or strona_zla(gt, i, z): return "odrzuć", gt
        t[i] = z; zm += 1
    if zm and zm < len(P): return "odrzuć", gt            # w jednej linii i prosty, i pochyły: odczyt niepewny
    return ("popraw", "".join(t)) if zm else ("bez zmian", gt)


def main():
    from czyste_linie import odczyt
    F = [f for f in sorted(glob.glob(sys.argv[1] + "/**/*.jpg", recursive=True)) if not os.path.basename(f).startswith("SZ-")]; n = collections.Counter()
    def jeden(f):
        g = f[:-4] + ".gt.txt"; t = open(g, encoding="utf-8").read().strip(); dok = os.path.basename(f).rsplit("_", 2)[0].rstrip("abc"); gr = ("stare-" if dok.startswith("WS-") else "nowe-") + dok[-2:]
        if not set(t) & set(RODZINA): return gr, "bez prostych"
        s, w = decyzja(t, odczyt(f, {"pl": "pol", "en": "eng"}[dok[-2:]]))
        if s == "popraw": open(g, "w", encoding="utf-8").write(w + "\n")
        if s == "odrzuć": os.remove(f); os.remove(g)
        return gr, s
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex: n.update(ex.map(jeden, F))
    for (g, s), k in sorted(n.items()): print(f"{g} {s}: {k}")


if __name__ == "__main__": main()
