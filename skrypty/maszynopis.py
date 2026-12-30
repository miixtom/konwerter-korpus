#!/usr/bin/env python3
"""Czy stratę całych wyrazów w odczycie wiersza usuwa przygotowanie obrazu: maszynopis.py <katalog dokumentów> <katalog modeli> <dokument ...>.
Sam Tesseract na całej stronie (--psm 4), bez aplikacji. Wypisuje same liczby: zgodność wyrazów (BOW) i liczbę wyrazów odczytu do wzorca."""
import collections, concurrent.futures as cf, glob, os, re, subprocess, sys, tempfile
import numpy as np, cv2
DOK, MOD, ID = sys.argv[1], sys.argv[2], sys.argv[3:]; T = lambda s: re.findall(r"\w+", s.lower())
def tlo(g): b = cv2.medianBlur(cv2.resize(g, None, fx=.25, fy=.25), 41); b = cv2.resize(b, g.shape[::-1]); return np.clip(g.astype(float) / np.maximum(b, 1) * 255, 0, 255).astype("uint8")
def rozc(g): a, b = np.percentile(g, (1, 60)); return np.clip((g - a) / max(1, b - a) * 255, 0, 255).astype("uint8")
OBR = {"bez zmian": lambda g: g, "wyrównane tło": tlo, "tło + kontrast": lambda g: rozc(tlo(g)), "czarno-białe": lambda g: cv2.threshold(tlo(g), 0, 255, cv2.THRESH_OTSU)[1],
       "pomniejszone 0,7": lambda g: cv2.resize(g, None, fx=.7, fy=.7, interpolation=cv2.INTER_AREA), "rozmyte": lambda g: cv2.GaussianBlur(g, (0, 0), 1.5)}
W = tempfile.mkdtemp(); Z = []
for d in ID:
    k = glob.glob(f"{DOK}/{d}")[0]; subprocess.run(["pdftoppm", "-cropbox", "-r", "300", "-gray", f"{k}/{d}.pdf", f"{W}/{d}"], check=True)
    for o, f in OBR.items():
        for s in sorted(glob.glob(f"{W}/{d}-*.pgm")): cv2.imwrite(f"{W}/{o}~{os.path.basename(s)[:-4]}.png", f(cv2.imread(s, 0)))
    for m in sorted(os.listdir(MOD)): Z += [(d, m, o) for o in (OBR if m in ("obecny", "K", "PBo") else ["bez zmian"])]
def licz(z):
    d, m, o = z; t = ""
    strony = sorted(glob.glob(f"{W}/{o}~{glob.escape(d)}-*.png"))
    if not strony: sys.exit(f"::error::brak stron: {d}, {o}")
    for s in strony:
        r = subprocess.run(["tesseract", s, "-", "--tessdata-dir", f"{MOD}/{m}", "-l", "eng", "--psm", "4", "--dpi", "300"], capture_output=True, text=True, env=dict(os.environ, OMP_THREAD_LIMIT="1"))
        if r.returncode: sys.exit(f"::error::Tesseract, kod {r.returncode}: {d}, {m}, {o}: {r.stderr.strip()[-500:]}")   # awaria to nie utrata tekstu przez model
        t += r.stdout + "\n"
    g = collections.Counter(T(open(f"{glob.glob(f'{DOK}/{d}')[0]}/gt.txt", encoding="utf-8").read())); w = collections.Counter(T(t)); n = sum((g & w).values()); return d, m, o, 200 * n / max(1, sum(g.values()) + sum(w.values())), sum(w.values()), sum(g.values())
with cf.ThreadPoolExecutor(4) as ex:
    for d, m, o, b, n, g in ex.map(licz, Z): print(f"{d} | {m} | {o} | {b:.1f} | {n}/{g}")
