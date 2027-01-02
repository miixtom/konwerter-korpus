#!/usr/bin/env python3
"""Poprawki wierszy współczesnych tuż przed treningiem: skany_w_treningu.py <katalog tr> <udział skanów 0–1>. OFIC = katalog oficjalnego modelu.
1. Wzorzec bez odstępów między wyrazami: wiersz odpada. 2. Zadany udział wierszy dostaje wady prawdziwych skanów (skan_dopasuj.py) zamiast dotychczasowego obrazu, pod tą samą nazwą.
Gdy wyniku nie da się odczytać albo zniknęła choć jedna liczba widoczna wcześniej (czytelne_linie.py), zostaje dotychczasowy obraz. Wybór zależy tylko od nazwy pliku, więc jest taki sam w każdym zadaniu i losowaniu. Jawne są tylko liczby."""
import collections, glob, hashlib, io, os, random, sys, tempfile
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from czyste_linie import norm, odczyt
from czytelne_linie import powod, ubylo_liczb
from skan_dopasuj import wzor, zloz
SKLEJONY = "wzorzec bez odstępów"


def jeden(x):
    f, W, ud = x; t = norm(open(f[:-4] + ".gt.txt", encoding="utf-8").read())
    przed = odczyt(f, "eng")
    if powod(t, przed) == SKLEJONY:
        for k in (".jpg", ".gt.txt", ".box"): os.remove(f[:-4] + k)
        return "usunięty: " + SKLEJONY
    if int(hashlib.md5(("skany3:" + os.path.basename(f)).encode()).hexdigest(), 16) % 1000 >= 1000 * ud: return "bez zmian"
    rr = random.Random("skan3:" + os.path.basename(f)); z = next((z for z in (wzor(rr.choice(W)) for _ in range(4)) if z), None)
    b = z and zloz(np.asarray(Image.open(f).convert("L")).astype(np.float32), z, rr)
    if not b: return "bez zmian: za krótki"
    with tempfile.NamedTemporaryFile(suffix=".jpg") as h:
        h.write(b); h.flush()
        po = odczyt(h.name, "eng")
        if powod(t, po): return "bez zmian: skan nieczytelny"
        if ubylo_liczb(t, przed, po): return "bez zmian: zniknęła liczba"
    open(f, "wb").write(b); w, h = Image.open(io.BytesIO(b)).size; wz = open(f[:-4] + ".gt.txt", encoding="utf-8").read().strip()
    open(f[:-4] + ".box", "w", encoding="utf-8").write(f"WordStr 0 0 {w} {h} 0 #{wz}\n\t {w} 0 {w + 1} {h} 0\n"); return "skan"


if __name__ == "__main__":
    D, ud = sys.argv[1], float(sys.argv[2]); F = sorted(glob.glob(D + "/BN-*.jpg")); K = collections.defaultdict(list)
    for f in sorted(glob.glob(D + "/WS-*.jpg")):
        if f[:-4].rsplit("_", 1)[-1][2:3] != "t": K[os.path.basename(f).rsplit("_", 2)[0]].append(f)
    W = [f for d in sorted(K) for f in random.Random(d).sample(K[d], min(40, len(K[d])))]
    if ud and len(K) < 20: sys.exit(f"za mało książek na wzorce wad: {len(K)}")
    with ProcessPoolExecutor(os.cpu_count()) as ex: R = collections.Counter(ex.map(jeden, ((f, W, ud) for f in F), chunksize=32))
    print(f"wiersze współczesne {len(F)}:", dict(R.most_common()), "| wzorce wad", len(W), "z książek", len(K))
    if R["usunięty: " + SKLEJONY] > 0.06 * len(F): sys.exit("usunięto ponad 6% wierszy, coś jest nie tak")
