#!/usr/bin/env python3
"""Arkusz losowych linii do ręcznego obejrzenia: podglad_linii.py <katalog> <ile> <wynik.png> [ziarno] — obraz, pod nim wzorzec."""
import glob, os, random, sys
from PIL import Image, ImageDraw, ImageFont
L = sorted(glob.glob(sys.argv[1] + "/**/*.jpg", recursive=True)); random.Random(int((sys.argv + ["5"])[4])).shuffle(L); L = L[:int(sys.argv[2])]
F = ImageFont.truetype(next(f for f in glob.glob("/usr/share/fonts/**/*.ttf", recursive=True) if f.endswith(("DejaVuSans.ttf", "LiberationSans-Regular.ttf"))), 15)
A = Image.new("RGB", (1500, 58 * len(L)), "white"); D = ImageDraw.Draw(A)
for i, f in enumerate(L):
    im = Image.open(f).convert("RGB"); k = min(34 / im.height, 1480 / im.width); A.paste(im.resize((int(im.width * k), int(im.height * k))), (4, 58 * i + 2))
    D.text((4, 58 * i + 37), f"{i + 1}. " + open(f[:-4] + ".gt.txt", encoding="utf-8").read().strip(), font=F, fill=(180, 0, 0) if i % 2 else (0, 0, 180))
A.save(sys.argv[3])
