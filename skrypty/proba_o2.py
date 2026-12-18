"""Próbka niezgodności. Dane cech nie zawierają OCR. Odtwarzamy krótki wiersz z publicznego PDF.
Dopasowanie jest przybliżone. Wymaga jednego kandydata o zgodnej geometrii i długości.
"""
import json
import random
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

import requests


def pobierz(url, pdf):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in {"bibliotekanauki.pl", "wolnelektury.pl"}:
        return False
    with requests.get(url, stream=True, timeout=30, allow_redirects=False) as r:
        if r.status_code != 200:
            return False
        with pdf.open("wb") as out:
            for chunk in r.iter_content(65536):
                if out.tell() + len(chunk) > 80000000:
                    return False
                out.write(chunk)
    with pdf.open("rb") as f:
        return f.read(5) == b"%PDF-"


def linie(pdf, p):
    xml = subprocess.check_output(["pdftotext", "-f", str(p), "-l", str(p), "-bbox-layout",
                                   pdf, "-"], timeout=15, stderr=subprocess.DEVNULL)
    page = ET.fromstring(xml).find(".//{*}page")
    if page is None:
        return
    w, h = float(page.get("width")), float(page.get("height"))
    for line in page.iterfind(".//{*}line"):
        txt = " ".join(x.text or "" for x in line.iterfind("{*}word")).strip()
        if 3 <= len(txt) <= 120:
            yield txt, [float(line.get(k)) / n for k, n in zip(
                ("yMin", "yMax", "xMin", "xMax"), (h, h, w, w))]


def dopasuj(f, rows):
    matches = []
    for text, box in rows:
        dy0, dy1, dx0, dx1 = [abs(f[k] - v) for k, v in zip(("y0", "y1", "x0", "x1"), box)]
        if (max(dy0, dy1) <= .012 and max(dx0, dx1) <= .025 and
                abs(len(text) - f["chars"]) <= max(1, .08 * len(text))):
            matches.append(text)
    return matches[0] if len(matches) == 1 else None


def main(source, output):
    rng = random.Random(20261218)
    docs = defaultdict(list)
    for line in Path(source).read_text().splitlines():
        r = json.loads(line)
        if r["pdf"] and r["p"] > 0 and r["f"]["chars"] <= 122:
            docs[r["pdf"]].append(r)
    urls = sorted(docs)
    rng.shuffle(urls)
    samples = {"FP": [], "FN": []}
    seen = set()
    with tempfile.TemporaryDirectory() as tmp:
        pdf = Path(tmp) / "d.pdf"
        for url in urls:
            if min(map(len, samples.values())) >= 100:
                break
            try:
                if not pobierz(url, pdf):
                    continue
            except requests.RequestException:
                continue
            pages = {}
            rng.shuffle(docs[url])
            for row in docs[url]:
                p = row["p"]
                if p not in pages:
                    try:
                        pages[p] = list(linie(pdf, p))
                    except (subprocess.SubprocessError, ET.ParseError):
                        pages[p] = []
                text = dopasuj(row["f"], pages[p])
                if text and (url, p, text) not in seen:
                    seen.add((url, p, text))
                    samples[row["typ"]].append(dict(row, tekst_pdf=text))
    chosen = []
    for rows in samples.values():
        rng.shuffle(rows)
        chosen.extend(rows[:100])
    chosen.extend((samples["FP"][100:] + samples["FN"][100:])[:200-len(chosen)])
    print("Zgodne z geometrią i długością", {k: len(v) for k, v in samples.items()}, "próba", len(chosen))
    with open(output, "w") as out:
        for row in chosen:
            print(json.dumps(row, ensure_ascii=False), file=out)
    if len(chosen) != 200:
        raise SystemExit("Za mało dopasowań")


if __name__ == "__main__":
    main(*sys.argv[1:])
