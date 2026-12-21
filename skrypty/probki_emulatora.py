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
    from probka_spisu import generuj
    generuj(katalog)
    cyfrowy(katalog / "cyfrowy.pdf", [(55, WIERSZE * 2)])
    skan(katalog / "skan.pdf")
    cyfrowy(katalog / "kolumny.pdf", [(48, WIERSZE * 2), (322, tuple(reversed(WIERSZE)) * 2)])
    (katalog / "uszkodzony.pdf").write_bytes(b"%PDF-1.7\nUszkodzony syntetyczny dokument.\n")

    # Audyt 1.49.4, wyłącznie autorska próbka. Brak numeru 84 jest zamierzony.
    pdf = canvas.Canvas(str(katalog / "rozklad.pdf"), pagesize=(960, 640))
    obraz = Image.new("RGB", (2400, 1600), "white")
    draw = ImageDraw.Draw(obraz)
    font = ImageFont.truetype("DejaVuSans.ttf", 33)
    for i, rzecz in enumerate(("most", "obraz", "zegar", "stolik", "fotel", "wagon", "rower", "garnek",
                               "kubek", "pociag", "telefon", "notes", "komin", "parasol", "wazon", "talerz")):
        x, y = 90 + 1200 * (i // 8), 90 + 180 * (i % 8)
        numer = "" if i == 12 else f"{72+i}. "
        draw.text((x, y), numer + f"Czy {rzecz} ma kolor zielony?", font=font, fill="black")
        draw.text((x + 45, y + 54), "A. Tak, po lewej stronie.   B. Nie, po prawej.", font=font, fill="black")
    pdf.drawImage(ImageReader(obraz), 0, 0, 960, 640)
    pdf.save()
    for nazwa, obraz2 in [("prawa", obraz.crop((1200,0,2400,1600))),
                          ("zmiana", obraz.copy())]:
        if nazwa=="zmiana":
            d = ImageDraw.Draw(obraz2)
            for i, tekst in enumerate(("Co znajduje sie na stole?", "Czy otwarto juz okno?",
                                       "Jak daleko jest do parku?", "Czy pociag jedzie na polnoc?",
                                       "Czy komin jest czysty?", "Kto znalazl klucz?",
                                       "Gdzie lezy ksiazka?", "Ile drzew rosnie w lesie?")):
                y=90+180*i
                d.rectangle((1200,y,2399,y+50),fill="white")
                d.text((1290,y),("" if i==4 else f"{80+i}. ")+tekst,font=font,fill="black")
        w=obraz2.width/2.5
        p=canvas.Canvas(str(katalog / (nazwa+".pdf")), pagesize=(w,640))
        p.drawImage(ImageReader(obraz2),0,0,w,640)
        p.save()
