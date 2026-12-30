#!/usr/bin/env python3
"""Czy dodana cyfra zależy od wycięcia wiersza: test_marginesu.py <przypadki.json> <katalog docs> nazwa=tessdata ... — same liczby.
Przypadek: dokument, strona, ramka wiersza z odczytu aplikacji (piksele strony 300 dpi), dodana liczba, który model ją dodał. Wiersz czytany osobno (psm 7) z marginesem 0–0,3 wysokości."""
import collections, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
P = json.load(open(sys.argv[1])); D = sys.argv[2]; M = [a.split("=", 1) for a in sys.argv[3:]]; L = re.compile(r"\d+(?:[.,:/]\d+)*"); T = tempfile.mkdtemp(); MG = (0, .06, .12, .2, .3); S = {}
def strona(k):
    d, p = k; b = f"{T}/{d}_{p}"
    if not os.path.exists(f"{D}/{d}/{d}.pdf"): return
    subprocess.run(["pdftoppm", "-cropbox", "-r", "300", "-gray", "-png", "-singlefile", "-f", str(p), "-l", str(p), f"{D}/{d}/{d}.pdf", b]); S[k] = b + ".png"
def jeden(a):
    i, q, m = a; im = Image.open(S[(q["dok"], q["p"])]); s = im.width / q["W"]; h = q["y1"] - q["y0"]; b = [q["x0"] - .3 * h, q["y0"] - m * h, q["x1"] + .3 * h, q["y1"] + m * h]; f = f"{T}/{i}_{m}.png"
    im.crop((max(0, int(b[0] * s)), max(0, int(b[1] * s)), min(im.width, int(b[2] * s)), min(im.height, int(b[3] * s)))).save(f); r = {}
    for n, td in M: o = subprocess.run(["tesseract", f, "-", "--psm", "7", "--tessdata-dir", td, "-l", "eng", "-c", "user_defined_dpi=300"], capture_output=True, text=True, env=dict(os.environ, OMP_THREAD_LIMIT="1")).stdout; r[n] = q["x"] in L.findall(o)
    return q["grupa"], m, r
with ThreadPoolExecutor(4) as ex: list(ex.map(strona, {(q["dok"], q["p"]) for q in P}))
Z = [(i, q, m) for i, q in enumerate(P) if (q["dok"], q["p"]) in S for m in MG]; C = collections.Counter(); N = collections.Counter()
with ThreadPoolExecutor(4) as ex:
    for g, m, r in ex.map(jeden, Z): N[g, m] += 1; C.update((g, m, n) for n, v in r.items() if v)
for g in sorted({k[0] for k in N}):
    print(f"## {g}: {N[g, 0]} przypadków; ile z nich daje tę samą dodaną liczbę przy marginesie {MG}")
    for n, _ in M: print(f"{n:12s} " + " ".join(f"{C[g, m, n]:4d}" for m in MG))
