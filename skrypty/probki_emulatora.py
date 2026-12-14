#!/usr/bin/env python3
"""Tworzy własne pliki testowe: cyfrowy, skan, dwie kolumny oraz uszkodzony PDF."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


WIERSZE = (
    "Czytamy dokument w trybie offline.",
    "Na stronie jest kilka wierszy tekstu.",
    "Wynik zapisuje sie na tym urzadzeniu.",
    "Program tworzy dwa formaty wyjsciowe.",
    "Kazdy plik moze byc otwarty osobno.",
    "Ten tekst sluzy do sprawdzenia konwersji.",
)


def cyfrowy(sciezka, kolumny):
    pdf = canvas.Canvas(str(sciezka), pagesize=(595, 842))
    pdf.setFont("Helvetica", 11)
    for x, wiersze in kolumny:
        for i, tekst in enumerate(wiersze):
            pdf.drawString(x, 790 - i * 19, tekst)
    pdf.save()


def skan(sciezka):
    obraz = Image.new("RGB", (960, 1280), "white")
    rysunek = ImageDraw.Draw(obraz)
    font = ImageFont.load_default(size=31)
    for i, tekst in enumerate(WIERSZE * 2):
        rysunek.text((80, 120 + 54 * i), tekst, font=font, fill="black")
    pdf = canvas.Canvas(str(sciezka), pagesize=(480, 640))
    pdf.drawImage(ImageReader(obraz), 0, 0, 480, 640)
    pdf.save()


if __name__ == "__main__":
    katalog = Path(sys.argv[1])
    katalog.mkdir(parents=True, exist_ok=True)
    cyfrowy(katalog / "cyfrowy.pdf", [(55, WIERSZE * 2)])
    skan(katalog / "skan.pdf")
    cyfrowy(katalog / "kolumny.pdf", [(48, WIERSZE * 2), (322, tuple(reversed(WIERSZE)) * 2)])
    (katalog / "uszkodzony.pdf").write_bytes(b"%PDF-1.7\nUszkodzony syntetyczny dokument.\n")
