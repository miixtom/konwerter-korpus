#!/usr/bin/env python3
"""Cyfrowy PDF → PDF „jak skan” (same obrazy stron, bez warstwy tekstu i zakładek), do pomiaru toru skanu
z dokładnym wzorcem z oryginału. Geometria stron bez zmian (ten sam rozmiar, 300 dpi, szarość, JPEG q85).
  python3 jako_skan.py <wej.pdf> <wyj.pdf> [dpi]"""
import sys, os, subprocess, tempfile, glob, img2pdf
src, dst = sys.argv[1], sys.argv[2]; dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 300
with tempfile.TemporaryDirectory() as td:
    subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-jpeg", "-jpegopt", "quality=85", src, f"{td}/p"], check=True)
    pages = sorted(glob.glob(f"{td}/p-*.jpg"), key=lambda f: int(f.rsplit("-", 1)[1][:-4]))
    with open(dst, "wb") as f:
        f.write(img2pdf.convert(pages, layout_fun=img2pdf.get_fixed_dpi_layout_fun((dpi, dpi))))
print(dst, len(pages), "stron")
