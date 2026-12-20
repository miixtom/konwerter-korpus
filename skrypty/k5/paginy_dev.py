"""Autorskie syntetyczne publikacje dev. Liczby i nazwy są fikcyjne. Tylko ocena.

Wzorzec powstaje przed eksportem. Na stronach otwarcia jest tylko tytuł,
na pozostałych tylko pagina. Nie mylimy kopii tytułu z nagłówkiem w spisie.
"""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

TYTULY = ["Pomiary nad rzeką", "Obserwacje w lesie", "Praca nad jeziorem"]
OSOBY = ["Ewa", "Leon", "Julia", "Filip", "Anna", "Jan", "Irena", "Piotr",
         "Marta", "Adam", "Olga", "Tomasz"]
SZER, WYS = 410, 550


def wzorzec(uklad):
    if uklad not in range(3):
        raise ValueError("Nieznany układ")
    for p, imie in enumerate(OSOBY, 1):
        t = TYTULY[(p-1)//4]
        otwarcie = p % 4 == 1
        pagina = t if uklad != 1 or p%2 else "Dziennik terenowy"
        yield dict(p=p, tytul=t if otwarcie else "", pagina="" if otwarcie else pagina,
                   numer=p+2, tekst=f"{imie} nie przekracza granicy {120+p} km.")


def zbuduj(uklad, plik):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for styl in ("DejaVuSerif","DejaVuSerif-Bold"):
        pdfmetrics.registerFont(TTFont(styl, "/usr/share/fonts/truetype/dejavu/"+styl+".ttf"))
    pdf = Canvas(str(plik), pagesize=(SZER,WYS), invariant=1)
    for r in wzorzec(uklad):
        if r["tytul"]:
            pdf.setFont("DejaVuSerif-Bold",19)
            pdf.drawString(34, 456, r["tytul"])
        else:
            pdf.setFont("DejaVuSerif",10)
            y = 24 if uklad == 2 else 518
            pdf.drawCentredString(SZER/2,y,r["pagina"])
            if uklad != 0:
                x = 26 if r["p"]%2 == 0 else SZER-42
                pdf.drawString(x,y,str(r["numer"]))
        pdf.setFont("DejaVuSerif",12)
        for i, t in enumerate([r["tekst"],"O świcie grupa wyrusza na szlak. Podczas drogi",
            "uczestnicy zaznaczają na mapie miejsca poboru",
            "próbek. W południe wracają do bazy i porównują",
            "swoje notatki z zapiskami drugiej grupy.",
            "Pogoda zmienia się z godziny na godzinę. Dlatego",
            "zespół zapisuje też czas każdej obserwacji.",
            "Pod wieczór rozpoczyna się analiza wyników.",
            "Do jej zakończenia potrzebna jest dokładna mapa."]):
            pdf.drawString(34,414-20*i-(18 if i>=5 else 0),t)
        pdf.showPage()
    pdf.save()


def probki(uklad):
    from reportlab.pdfgen.canvas import Canvas
    nazwy = [f"paginy-{uklad}-{k}" for k in ("pdf","skan")]
    pliki = [Path("bn/docs", n, n+".pdf") for n in nazwy]
    for f in pliki:
        f.parent.mkdir(parents=True,exist_ok=True)
    zbuduj(uklad, pliki[0])
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm","-r","180","-gray","-png",str(pliki[0]),tmp+"/s"],check=True)
        strony = sorted(Path(tmp).glob("s-*.png"))
        if len(strony) != len(OSOBY):
            raise RuntimeError("Niepełny raster")
        pdf = Canvas(str(pliki[1]), pagesize=(SZER,WYS), invariant=1)
        for obraz in strony:
            pdf.drawImage(str(obraz),0,0,SZER,WYS)
            pdf.showPage()
        pdf.save()
    Path("ids").write_text("\n".join(nazwy)+"\n")
    Path("wzor.json").write_text(json.dumps(list(wzorzec(uklad)),ensure_ascii=False))


def ocen(bloki, wzor):
    from ocena_struktury import norm
    from collections import Counter
    licz = Counter()
    for r in wzor:
        wiersze = [b for b in bloki if b["p"] == r["p"]]
        tekst = " ".join(b["t"] for b in wiersze)
        licz["kontrola_w4"] += int(tekst.count(r["tekst"]) == 1)
        if r["tytul"]:
            licz["tytuly"] += int(norm(r["tytul"]) in norm(tekst))
            licz["naglowki"] += int(any(b["k"]=="h" and norm(b["t"])==norm(r["tytul"]) for b in wiersze))
        else:
            licz["paginy"] += int(norm(r["pagina"]) in norm(tekst))
            licz["numery"] += int(str(r["numer"]) in norm(tekst).split())
    return dict(licz)


if __name__ == "__main__":
    probki(int(sys.argv[1]))
