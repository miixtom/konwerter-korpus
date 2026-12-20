"""Opis geometrii bez eksportu, tekstu ani nadawania etykiet. Tylko publiczny dev."""
from collections import defaultdict
from csv import DictReader
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET
from zrodla_o5 import pobierz


def geometria(pdf, count):
    xml = subprocess.run(["pdftotext", "-bbox-layout", "-", "-"], input=pdf,
                         timeout=90, check=True, capture_output=True).stdout
    # Poppler może zwrócić znaki sterujące PDF niedozwolone w XML 1.0.
    # Pomijamy je tylko w roboczej geometrii, źródło pozostaje niezmienione.
    xml = re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", xml)
    pages = ET.fromstring(xml).findall(".//{*}page")
    assert len(pages) == count
    liczby = defaultdict(set)
    napisy = defaultdict(set)
    for p, page in enumerate(pages, 1):
        h, w = float(page.get("height")), float(page.get("width"))
        for line in page.findall(".//{*}line"):
            y = (float(line.get("yMin"))+float(line.get("yMax")))/(2*h)
            if .12 < y < .88:
                continue
            pas = "G" if y < .5 else "D"
            words = line.findall("{*}word")
            for word in words:
                if not re.fullmatch("[0-9]{1,4}", word.text or ""):
                    continue
                x = (float(word.get("xMin"))+float(word.get("xMax")))/(2*w)
                side = "L" if x < .33 else "P" if x > .67 else "S"
                liczby[pas, int(word.text)-p, side, p%2].add(p)
            t = " ".join(w.text or "" for w in words if not (w.text or "").isdigit())
            if len(t) >= 5:
                napisy[pas, t].add(p)
    grupy = sorted(((k, sorted(v)) for k,v in liczby.items() if len(v)>=4),
                   key=lambda kv: -len(kv[1]))
    num = set().union(*(set(v) for k,v in grupy))
    powt = set().union(*(v for v in napisy.values() if len(v)>=4))
    return dict(pages=count, seria=len(num), napis=len(powt), oba=len(num & powt),
                grupy=[[*k,len(v),v[0],v[-1]] for k,v in grupy[:8]],
                do_kontroli=[sorted(s)[:4] for s in (num & powt,num-powt,powt-num)])


if __name__ == "__main__":
    def rows(name):
        return {r['id']:r for r in DictReader(Path('dane/k5',name).read_text().splitlines(), delimiter='\t')}
    refs = rows('paginy-dev.tsv')
    with open('dane/k5/bn.tsv') as f:
        banned = {r['oai'] for r in DictReader(f, delimiter='\t')}
    assert len(banned)==80 and not banned.intersection(r['oai'] for r in refs.values())
    for name,r in rows('paginy-zrodla.tsv').items():
        if r['licencja_oai'] != 'by/4.0' or r['url_licencji_w_10_stronach'] != 'by/4.0':
            continue
        i = refs[name]['oai'].split(':')[-1]
        assert i.isdigit()
        pdf = pobierz('https://bibliotekanauki.pl/books/' + i + '.pdf')
        assert sha256(pdf).hexdigest()==r['sha256']
        print('O5GEO', name, json.dumps(geometria(pdf,int(r['strony']))), flush=True)
