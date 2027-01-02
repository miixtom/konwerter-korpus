#!/usr/bin/env python3
"""Obraz do obejrzenia odzyskanych wierszy: podglad_trudne.py <katalog linii> <wynik.png>. Po 22 losowe linie każdego rodzaju (śmieć na brzegu, trudny tekst, sam śmieć) z wzorcem pod spodem."""
import glob, random, sys
from PIL import Image, ImageDraw, ImageFont
F = glob.glob(sys.argv[1] + "/**/WS-*t[tlpbj].jpg", recursive=True); rr = random.Random(5); W = []
for r in ("lpb", "t", "j"): L = sorted(f for f in F if f[-5] in r); rr.shuffle(L); W += L[:22]
A = Image.new("L", (1500, 62 * len(W)), 255); d = ImageDraw.Draw(A)
try: cz = ImageFont.truetype("DejaVuSans.ttf", 15)
except OSError: cz = ImageFont.load_default()
for i, f in enumerate(W):
    im = Image.open(f).convert("L"); s = min(38 / im.height, 1440 / im.width); A.paste(im.resize((max(1, int(im.width * s)), max(1, int(im.height * s)))), (50, 62 * i + 2)); d.text((4, 62 * i + 10), f[-6:-4], font=cz, fill=0); d.text((50, 62 * i + 41), open(f[:-4] + ".gt.txt", encoding="utf-8").read().strip()[:170], font=cz, fill=90)
A.save(sys.argv[2])
