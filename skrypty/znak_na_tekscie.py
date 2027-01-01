#!/usr/bin/env python3
"""Czy model oddaje prawdziwy tekst jako śmieć: znak_na_tekscie.py <katalog linii dobor> <katalog modelu eng> <znak>. Linie są czyste, więc każdy znak śmieci to błąd. Same liczby."""
import collections, glob, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
D, M, Z = sys.argv[1:]; F = [f for f in sorted(glob.glob(D + "/*.jpg")) if Z not in open(f[:-4] + ".gt.txt", encoding="utf-8").read()]
def czyt(f): return subprocess.run(["tesseract", f, "-", "--psm", "7", "--tessdata-dir", M, "-l", "eng"], capture_output=True, text=True, env=dict(os.environ, OMP_THREAD_LIMIT="1")).stdout
n = collections.Counter(); z = collections.Counter(); k = collections.Counter()
with ThreadPoolExecutor(os.cpu_count()) as ex:
    for f, o in zip(F, ex.map(czyt, F)):
        g = "stare" if os.path.basename(f).startswith("WS-") else "nowe"; t = open(f[:-4] + ".gt.txt", encoding="utf-8").read().strip(); n[g] += 1
        if Z in o: z[g] += 1; k[g] += len("".join(o.replace(Z, "").split())) < 0.95 * len("".join(t.split()))
print("znak śmieci na czystych liniach:", "; ".join(f"{g}: {z[g]} z {n[g]}, w tym z ubytkiem tekstu {k[g]}" for g in sorted(n)))
