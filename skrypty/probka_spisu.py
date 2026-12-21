"""Autorska rozkładówka do swobodnego użycia (CC0). PDF rastrowy i wiersze po OCR."""
from pathlib import Path
import sys

REDAKCJA = ["Redakcja Atlasu", "Wydawnictwo Zielony Most", "ul. Pogodna 17",
            "00-123 Warszawa", "ISBN 978-83-000-1234-5"]
TEMATY = ["POMIARY TEMPERATURY", "OBSERWACJE PTAKÓW", "ROZPOZNAWANIE DRZEW",
          "BADANIE GLEBY", "OCHRONA ŹRÓDEŁ", "KARTOWANIE SZLAKÓW", "OPISY DOLIN RZECZNYCH"]
TYTULY = [f"{i}. {temat} W CZASIE WYPRAWY" for i, temat in enumerate(TEMATY, 1)]
DRUGI = "NA TERENIE PARKU"
WARIANTY = ("spis-lewy", "spis-prawy")


def generuj(folder):
    from PIL import Image, ImageDraw, ImageFont
    folder.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype("DejaVuSans.ttf", 40)
    titles = [f"{t} {DRUGI}" for t in TYTULY]
    (folder / "tytuly.txt").write_text("\n".join(titles))
    for strona, nazwa in enumerate(WARIANTY):
        obraz = Image.new("L", (3000, 1600), 255)
        draw = ImageDraw.Draw(obraz)
        rows = []

        def wiersz(x, y, tekst, numer=None):
            draw.text((x, y), tekst, font=font, fill=0, anchor="lt")
            end = x + round(draw.textlength(tekst, font=font))
            if numer:
                end = 1500 * strona + 1350
                draw.text((end, y), str(numer), font=font, fill=0, anchor="rt")
                tekst += f" {numer}"
            rows.append((x, y, end, tekst))

        x = strona * 1500 + 100
        wiersz(x + 350, 100, "SPIS TREŚCI")
        for i, t in enumerate(TYTULY):
            wiersz(x, 220 + 160*i, t)
            wiersz(x + 100, 275 + 160*i, DRUGI, i + 2)
        for i, t in enumerate(REDAKCJA):
            wiersz((1-strona)*1500 + 120, 400 + 80*i, t)
        rows.sort(key=lambda r: (r[0] // 1500, r[1]))
        (folder / f"{nazwa}.tsv").write_text("".join("%d\t%d\t%d\t%s\n" % r for r in rows))
        strony = []
        for t in titles:
            p = Image.new("L", obraz.size, 255)
            ImageDraw.Draw(p).text((100, 100), t, font=font, fill=0)
            strony.append(p)
        obraz.save(folder / f"{nazwa}.pdf", save_all=True, append_images=strony, resolution=200)


if __name__ == "__main__":
    generuj(Path(sys.argv[1]))
