"""Kontrola autorskich próbek z probki_emulatora.py po konwersji w Androidzie.

Uruchom w katalogu roboczym CI: python3 skrypty/sprawdz_rozklad.py KATALOG_WYNIKOW.
Nie uruchamiaj na plikach spoza wygenerowanego zestawu.
"""
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def policz(path):
    with ZipFile(path) as z:
        files = (["word/document.xml"] if path.suffix == ".docx" else
                 [n for n in z.namelist() if n.endswith(".xhtml") and "nav" not in n.lower()])
        tekst = " ".join(" ".join(ET.fromstring(z.read(x)).itertext()) for x in files).lower()
    return tekst.count("?"), tekst.count("komin"), len(re.findall(r"\b84\b", tekst))


if __name__ == "__main__":
    bledy = 0
    for name in ("rozklad", "prawa", "zmiana"):
        for ext in (".epub", ".docx"):
            wynik = policz(Path(sys.argv[1]) / (name + ext))
            cel = (8 if name == "prawa" else 16, 1, 0)
            print(name, ext, wynik, cel)
            bledy += wynik != cel
    sys.exit(int(bledy > 0))
