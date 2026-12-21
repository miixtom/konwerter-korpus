"""Pomiar drukowanego spisu w plikach eksporterów. Pomija nawigację EPUB."""
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def odczyt(plik):
    """Zwróć tekst akapitów oraz cele linków spisu istniejące w dokumencie."""
    tekst, cele = [], []
    with ZipFile(plik) as z:
        if plik.suffix == ".epub":
            pliki = sorted(n for n in z.namelist() if re.fullmatch(r"OEBPS/text/c\d+\.xhtml", n))
            if not pliki:
                raise ValueError("Brak rozdziałów EPUB")
            kotwice = set()
            for n in pliki:
                root = ET.fromstring(z.read(n))
                kotwice.update(n.split("/")[-1] + "#" + e.get("id") for e in root.iter() if e.get("id"))
                tekst.extend(root.find("{*}body").itertext())
                for p in root.findall(".//{*}p"):
                    if "toc" in p.get("class", "").split():
                        a = p.find("{*}a")
                        if a is not None and "".join(a.itertext()).strip():
                            cele.append((a.get("href"), "".join(a.itertext())))
            return tekst, [t for c, t in cele if c in kotwice]

        root = ET.fromstring(z.read("word/document.xml"))
        kotwice = {e.get(W+"name") for e in root.iter(W+"bookmarkStart")}
        for p in root.iter(W+"p"):
            tekst.append(" ".join(t.text or "" for t in p.iter(W+"t")))
            # tocPara ma tabulator po prawej. Pomijamy m.in. zwykłe odsyłacze.
            if p.find(f"{W}pPr/{W}tabs/{W}tab[@{W}val='right']") is None:
                continue
            a = p.find(W+"hyperlink")
            if a is not None and a.get(W+"anchor") in kotwice and "".join(a.itertext()).strip():
                cele.append("".join(t.text or "" for r in a.iter(W+"r") if r.find(W+"tab") is None
                                    for t in r.iter(W+"t")))
        return tekst, cele


def policz(folder, tytuly, podobienstwo, redakcja=None):
    """Dopasowanie 1:1 jak dla druk_link. Każdy format ma ten sam wzorzec."""
    miary = {"pozycje": len(tytuly)}
    wynik = {"spis_skan": miary}
    for ext in ("epub", "docx"):
        tekst, linki = odczyt(folder / ("wynik." + ext))
        miary[ext] = 0
        for t in tytuly:
            if not linki:
                break
            score, i = max((podobienstwo(t, label), i) for i, label in enumerate(linki))
            if score >= 85:
                miary[ext] += 1
                linki.pop(i)
        if redakcja:
            tokens = re.findall(r"\w+", " ".join(tekst))
            wzor = re.findall(r"\w+", " ".join(redakcja))
            wynik["redakcja_"+ext] = (sum(tokens[i:i+len(wzor)] == wzor for i in range(len(tokens))) == 1
                                       and tokens.count("ISBN") == 1)
    return wynik


if __name__ == "__main__":
    import json
    from pathlib import Path
    from probka_spisu import WARIANTY, TYTULY

    blad = False
    for i in Path("ids").read_text().splitlines():
        if not (i.startswith("scan-") or i in WARIANTY):
            continue
        a, b = [json.loads(Path("wynik", f"{i}.{v}.json").read_text()) for v in ("base", "candidate")]
        x, y = a["spis_skan"], b["spis_skan"]
        n = x["pozycje"]
        if a["pdf"] != b["pdf"] or n != y["pozycje"]:
            raise ValueError("Inny skan lub wzorzec")
        for ext in ("epub", "docx"):
            ok = y[ext] >= x[ext]
            if i in WARIANTY:
                ok &= y[ext] == len(TYTULY) and b["redakcja_"+ext]
            print(i, ext, f"{x[ext]}/{n} → {y[ext]}/{n}", "OK" if ok else "BŁĄD")
            blad |= not ok
    raise SystemExit(int(blad))
