#!/usr/bin/env python3
"""Kopie linii ze słabo widocznym tekstem i pełnym wzorcem: para do smieci_linii.py. Śmieci uczą, czego nie czytać, te linie, czego nie pomijać.
  python3 slaby_tekst.py <katalog linii> <udział> [podgląd.png]
SLABE_LICZBY=2: linie z cyframi losowane 2 razy częściej. Osłabiany jest sam tusz (różnica do papieru), papier zostaje.
Kopia „zw” ze słabego tekstu przechodzi też przez smieci_linii.py, gdy uruchomić go później (SMIECI_WEJSCIE=zw): blady tekst i śmieci obok.
Granica czytelności: tusz nie spada poniżej MIN_TUSZ odcieni i 2,5 odchylenia szumu papieru, bo inaczej linia uczyłaby zgadywania."""
import glob, os, random, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
D, UD = (sys.argv[1], float(sys.argv[2])) if len(sys.argv) > 2 else (".", 0.0); MIN_TUSZ = 28; LICZBY = float(os.environ.get("SLABE_LICZBY") or 1)
RODZAJE = {"bledsza": 3, "nierowna": 3, "tasma": 3, "rozmyta": 2, "drobna": 2}


def gladkie(w, skala, g, lo, hi):
    """Pole 1-wymiarowe wzdłuż wiersza, od lo do hi, zmienne co ok. skala pikseli."""
    n = max(3, int(w / skala) + 2); return np.interp(np.arange(w), np.linspace(0, w - 1, n), g.uniform(lo, hi, n))


def oslab(a, rodzaj, rr, g):
    """a: obraz linii (float, 0–255) → ten sam tekst słabiej widoczny."""
    h, w = a.shape; t = float(np.percentile(a, 80)); tusz = np.clip(t - a, 0, None); reszta = np.minimum(t - a, 0); szum = float(np.std(a[a > t - 12])) if (a > t - 12).any() else 2.0
    if rodzaj in ("rozmyta", "drobna"):
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        if rodzaj == "drobna": s = rr.uniform(14, 20) / h; s = min(s * 1.6, 0.8); im = im.resize((max(8, int(w * s)), max(8, int(h * s))), Image.BILINEAR).resize((w, h), Image.BICUBIC)
        else: im = im.filter(ImageFilter.GaussianBlur(h * rr.uniform(0.02, 0.045)))
        b = np.asarray(im).astype(np.float32); tusz = np.clip(t - b, 0, None); reszta = 0; m = rr.uniform(0.6, 1.0)
    elif rodzaj == "bledsza": m = rr.uniform(0.25, 0.55)
    elif rodzaj == "nierowna": m = gladkie(w, h * rr.uniform(2, 6), g, rr.uniform(0.2, 0.4), 1.0)[None, :]
    else:                                                           # taśma maszyny: każdy znak z inną siłą, czasem słabszy dół albo góra
        k = max(1, int(0.55 * h)); m = np.repeat(g.uniform(rr.uniform(0.25, 0.45), 1.0, w // k + 2), k)[:w]; m = np.convolve(np.pad(m, 3, "edge"), np.ones(7) / 7, "valid")[None, :]
        if rr.random() < 0.5: m = m * np.linspace(*rr.choice([(1, 0.45), (0.45, 1)]), h)[:, None]
    mocny = float(np.percentile(tusz, 97)); prog = min(1.0, max(MIN_TUSZ, 2.5 * szum) / max(1.0, mocny))
    return np.clip(t - reszta - tusz * np.maximum(m, prog), 0, 255)


def jeden(f):
    rr = random.Random("slabe1" + os.path.basename(f)); g = np.random.default_rng(rr.randrange(1 << 30)); tx = open(f[:-4] + ".gt.txt", encoding="utf-8").read().strip()
    if rr.random() >= UD * (LICZBY if any(c.isdigit() for c in tx) else 1): return 0
    a = np.asarray(Image.open(f).convert("L")).astype(np.float32); h, w = a.shape; r = rr.choices(list(RODZAJE), list(RODZAJE.values()))[0]; b = f[:-4] + "zw"
    Image.fromarray(oslab(a, r, rr, g).astype(np.uint8)).save(b + ".jpg", quality=88); open(b + ".gt.txt", "w", encoding="utf-8").write(tx + "\n")
    open(b + ".box", "w", encoding="utf-8").write(f"WordStr 0 0 {w} {h} 0 #{tx}\n\t {w} 0 {w + 1} {h} 0\n"); return 1


if __name__ == "__main__":
    F = [f for f in sorted(glob.glob(D + "/*.jpg")) if not f[:-4].endswith(("zs", "zw"))]
    with ProcessPoolExecutor(os.cpu_count()) as ex: n = sum(ex.map(jeden, F, chunksize=64))
    print(f"linie ze słabym tekstem: {n} z {len(F)}")
    if len(sys.argv) > 3:
        L = sorted(glob.glob(D + "/*zw.jpg")); random.Random(1).shuffle(L); A = Image.new("L", (1500, 60 * 24), 255)
        for i, f in enumerate(L[:24]): im = Image.open(f); r = min(54 / im.height, 1490 / im.width); A.paste(im.resize((int(im.width * r), int(im.height * r))), (4, 60 * i + 2))
        A.save(sys.argv[3])
