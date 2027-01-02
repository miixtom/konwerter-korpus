#!/usr/bin/env python3
"""Granica czytelności sztucznych skanów: czytelne_linie.py <katalog> [usun]. OFIC = katalog oficjalnego modelu.
Wiersz odpada, gdy odczyt jest podobny do wzorca w mniej niż 60% albo gdy nie widać w nim ani połowy liczb; inaczej uczyłby zgadywania. Odczyt nigdy nie zmienia wzorca. Jawne są tylko liczby."""
import collections, difflib, glob, os, re, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from czyste_linie import norm, odczyt, plaski


def sklejony(t):
    """Wzorzec bez odstępów między wyrazami (błąd warstwy tekstu w PDF). Adresy i DOI nie są błędem."""
    return any(sum(c.isalpha() for c in w) >= 28 and not re.search(r"[/@\\_]|www|http", w) for w in t.split())


def powod(t, o):
    if sklejony(t) or len(o.split()) >= 5 and len(t.split()) < 0.7 * len(o.split()): return "wzorzec bez odstępów"
    if difflib.SequenceMatcher(None, plaski(t), plaski(o), autojunk=False).ratio() < 0.6: return "tekst nieczytelny"
    l = re.findall(r"\d+", t); c = collections.Counter(re.findall(r"\d+", o))
    if l and sum((collections.Counter(l) & c).values()) < len(l) / 2: return "liczby nieczytelne"


def ubylo_liczb(t, przed, po):
    """Czy po zmianie obrazu zniknęła liczba z wzorca, którą na poprzednim obrazie było widać."""
    L = lambda x: collections.Counter(re.findall(r"\d+", x)); w = L(t); return bool((w & L(przed)) - L(po))


if __name__ == "__main__":
    F = sorted(glob.glob(sys.argv[1] + "/**/*.jpg", recursive=True)); R = collections.Counter()
    def jeden(f): return f, powod(norm(open(f[:-4] + ".gt.txt", encoding="utf-8").read()), odczyt(f, "eng"))
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        for f, p in ex.map(jeden, F):
            R[p or "czytelne"] += 1
            if p and "usun" in sys.argv: os.remove(f); os.remove(f[:-4] + ".gt.txt")
    print("czytelność:", ", ".join(f"{k} {v} ({100 * v / max(1, len(F)):.1f}%)" for k, v in R.most_common()))
