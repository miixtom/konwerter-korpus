#!/usr/bin/env python3
"""Arkusz miniatur: środkowa strona każdego dokumentu z podpisem ID. podglad_dok.py <katalog docs> <wynik.jpg>"""
import glob, io, os, sys
import fitz
from PIL import Image, ImageDraw
D = sorted(glob.glob(sys.argv[1] + "/*/")); K = 10; A = Image.new("L", (K * 200, -(-len(D) // K) * 290), 255); R = ImageDraw.Draw(A)
for i, d in enumerate(D):
    n = os.path.basename(d.rstrip("/")); p = fitz.open(f"{d}/{n}.pdf"); x = p[p.page_count // 2].get_pixmap(dpi=60, colorspace=fitz.csGRAY); im = Image.frombytes("L", (x.w, x.h), x.samples); im.thumbnail((192, 268)); q = (i % K * 200, i // K * 290); A.paste(im, (q[0] + 4, q[1] + 16)); R.text((q[0] + 4, q[1] + 2), n.replace("WS-en-", ""), fill=0)
A.save(sys.argv[2], quality=80)
