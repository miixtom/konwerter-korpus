#!/usr/bin/env python3
"""Usuwa pary, w których druk ma wersaliki albo kapitaliki, a warstwa PDF zwykłe litery („Professional Deformations”): kapitaliki.py <katalog>.
Kandydaci: linie, w których co najmniej połowa dłuższych wyrazów zaczyna się wielką literą. Odczyt oficjalnym modelem (OFIC) tylko odrzuca linię."""
import collections, glob, os, re, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from czyste_linie import odczyt


def udzial(t): L = [c for c in t if c.isalpha()]; return sum(c.isupper() for c in L) / max(1, len(L))


def kandydat(t): w = [x for x in re.findall(r"[^\W\d_]+", t) if len(x) >= 4]; return bool(w) and sum(x[0].isupper() for x in w) >= len(w) / 2 and udzial(t) < 0.6


def zla(f):
    t = open(f[:-4] + ".gt.txt", encoding="utf-8").read(); return kandydat(t) and udzial(odczyt(f, {"pl": "pol", "en": "eng"}[os.path.basename(f).rsplit("_", 2)[0].rstrip("abc")[-2:]])) > udzial(t) + 0.35


if __name__ == "__main__":
    F = [f for f in sorted(glob.glob(sys.argv[1] + "/**/*.jpg", recursive=True)) if not os.path.basename(f).startswith("SZ-")]; n = collections.Counter()
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        for f, z in zip(F, ex.map(zla, F)):
            if z: n[os.path.basename(os.path.dirname(f))] += 1; os.remove(f); os.remove(f[:-4] + ".gt.txt")
    print(f"wersaliki w druku, zwykłe litery we wzorcu: usunięto {sum(n.values())} z {len(F)}", dict(n))
