#!/usr/bin/env python3
"""Kopie linii ze śmieciami skanu przed i za tekstem; wzorzec bez zmian, więc model uczy się, że śmieci nie dają żadnego znaku.
  python3 smieci_linii.py <katalog linii> <udział> [podgląd.png]
SMIECI_ZNAK=¤: każde śmieci mają własny znak we wzorcu (przed i za tekstem), a SMIECI_SAME=<udział linii> dokłada linie z samych śmieci z wzorcem „¤”.
Tesseract nie przyjmuje pustego wzorca, więc bez tego znaku model na samych śmieciach musi zgadywać literę albo cyfrę; aplikacja znak usuwa.
BEZ_POLOWEK=1: w liniach z samych śmieci nie ma ściętych wierszy (to jednak tekst, a model miałby go oddać jako śmieć).
SMIECI_GRUPY=stare: kopie dostają tylko linie prawdziwych skanów (WS-*); bez niej wszystkie.
Śmieci powstają wyłącznie z tych samych linii treningowych: plamy, przebitka (odbicie lustrzane), połówki wierszy, faktura papieru, czarny brzeg skanu."""
import glob, os, random, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
D, UD = sys.argv[1], float(sys.argv[2]); F = sorted(glob.glob(D + ("/WS-*.jpg" if os.environ.get("SMIECI_GRUPY") == "stare" else "/*.jpg")))
def tlo(a): return float(np.percentile(a, 80))                     # papier, nie biel
def papier(w, h, t, rr, g, sz=None):
    """tło z ziarnem; sz = siła faktury"""
    s = sz if sz is not None else rr.uniform(0, 3); a = g.normal(0, 1, (max(2, h // 3), max(2, w // 3))); im = Image.fromarray(((a - a.min()) / (np.ptp(a) + 1e-6) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(rr.uniform(0.3, 1.5)))
    b = np.asarray(im).astype(np.float32); b = (b - b.mean()) / (b.std() + 1e-6); return np.clip(t + s * b, 0, 255)
def inna(h, rr): o = Image.open(rr.choice(F)).convert("L"); return np.asarray(o.resize((max(8, o.width * h // o.height), h))).astype(np.float32)
def smiec(h, t, rr, g, polowki=True):
    r = rr.choices(["plama", "przebitka", "polowka", "faktura", "brzeg"], [3, 3, 3 if polowki else 0, 2, 1])[0]; w = int(h * rr.uniform(0.5, 6)); a = papier(w, h, t, rr, g)
    if r == "plama":
        y, x = np.mgrid[0:h, 0:w]
        for _ in range(rr.randint(1, 4)):
            cx, cy, q = rr.uniform(0, w), rr.uniform(0.1, 0.95) * h, rr.uniform(0.05, 0.3) * h; m = np.exp(-(((x - cx) / (q * rr.uniform(0.6, 1.8))) ** 2 + ((y - cy) / q) ** 2) ** rr.uniform(0.7, 2)); a -= m * t * rr.uniform(0.25, 0.8)
        a += g.normal(0, 3, a.shape)
    elif r in ("przebitka", "polowka"):
        o = inna(h, rr); w = min(w, o.shape[1]); a = a[:, :w]; x = rr.randint(0, o.shape[1] - w); o = o[:, x:x + w]; c = np.clip(tlo(o) - o, 0, 255)
        if r == "przebitka": c = c[:, ::-1] * rr.uniform(0.2, 0.55); c = np.roll(c, int(rr.uniform(-.4, .4) * h), 0)
        else:                                                      # pusty odstęp: z góry dół jednego wiersza, z dołu góra drugiego
            k = int(h * rr.uniform(0.15, 0.4)); d = np.zeros_like(c); s = rr.choice("gdo")
            if s in "go": d[:k] = c[int(.85 * h) - k:int(.85 * h)]
            if s in "do": d[h - k:] = c[int(.15 * h):int(.15 * h) + k]
            c = d
        a -= c
    elif r == "faktura": a = papier(w, h, t, rr, g, rr.uniform(8, 35))
    else:
        k = rr.uniform(.2, 1) * w; x = np.arange(w); m = 1 / (1 + np.exp((x - k) / rr.uniform(1, 6))); a = a * (1 - m * rr.uniform(.6, 1)) + g.normal(0, 3, a.shape)
        if rr.random() < .5: a = a[:, ::-1]
    return np.clip(a, 0, 255)
ZNAK = os.environ.get("SMIECI_ZNAK") or ""; SAME = float(os.environ.get("SMIECI_SAME") or 0)
def zapisz(a, b, tx):
    h, W = a.shape; Image.fromarray(a.astype(np.uint8)).save(b + ".jpg", quality=88)
    open(b + ".gt.txt", "w", encoding="utf-8").write(tx + "\n"); open(b + ".box", "w", encoding="utf-8").write(f"WordStr 0 0 {W} {h} 0 #{tx}\n\t {W} 0 {W + 1} {h} 0\n")
def same(f):
    """Linia bez tekstu: kilka śmieci obok siebie na papierze tej linii."""
    rr = random.Random("same1" + os.path.basename(f)); g = np.random.default_rng(rr.randrange(1 << 30))
    if rr.random() >= SAME: return 0
    a = np.asarray(Image.open(f).convert("L")); h, t = a.shape[0], tlo(a); L = []
    for _ in range(rr.choice([1, 1, 2, 3, 4])): L += [papier(int(h * rr.uniform(.1, 2)), h, t, rr, g), smiec(h, t, rr, g, not os.environ.get("BEZ_POLOWEK"))]
    zapisz(np.concatenate(L + [papier(int(h * rr.uniform(.1, 1)), h, t, rr, g)], 1), f[:-4] + "zj", ZNAK); return 1
def jeden(f):
    rr = random.Random("smieci1" + os.path.basename(f)); g = np.random.default_rng(rr.randrange(1 << 30))
    if rr.random() >= UD: return 0
    a = np.asarray(Image.open(f).convert("L")).astype(np.float32); h, w = a.shape; t = tlo(a); L = [a]; s = rr.choice(["l", "p", "p", "lp"])
    odst = lambda: papier(int(h * rr.uniform(.2, 1.5)), h, t, rr, g)
    if "l" in s: L = [smiec(h, t, rr, g), odst()] + L
    if "p" in s: L = L + [odst(), smiec(h, t, rr, g)]
    a = np.concatenate(L, 1); tx = open(f[:-4] + ".gt.txt", encoding="utf-8").read().strip()
    if ZNAK: tx = (ZNAK + " ") * ("l" in s) + tx + (" " + ZNAK) * ("p" in s)
    zapisz(a, f[:-4] + "zs", tx); return 1
if __name__ == "__main__":
    with ProcessPoolExecutor(os.cpu_count()) as ex: n = sum(ex.map(jeden, F, chunksize=64))
    print(f"linie ze śmieciami: {n} z {len(F)}")
    if SAME:
        if not ZNAK: sys.exit("SMIECI_SAME wymaga SMIECI_ZNAK")
        with ProcessPoolExecutor(os.cpu_count()) as ex: print("linie z samych śmieci:", sum(ex.map(same, [f for f in F if not f[:-4].endswith("zw")], chunksize=64)))
    if len(sys.argv) > 3:
        L = sorted(glob.glob(D + "/*z[sj].jpg")); random.Random(1).shuffle(L); A = Image.new("L", (1500, 60 * 24), 255)
        for i, f in enumerate(L[:24]): im = Image.open(f); r = min(54 / im.height, 1490 / im.width); A.paste(im.resize((int(im.width * r), int(im.height * r))), (4, 60 * i + 2))
        A.save(sys.argv[3])
