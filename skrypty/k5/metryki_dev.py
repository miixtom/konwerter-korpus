"""Publiczne pary. Zapisujemy tylko liczniki, miary i skróty, bez tekstu wyników."""
from pathlib import Path
from hashlib import sha256
import json
import re
import sys
import os
import ocena_struktury as ocena
from porownaj_tresc import compare, tokens
from sprawdz_rozklad import policz


def pomiar(id, v):
    d = Path("run", v, id)
    if json.loads((d/"status.json").read_text())["rc"] != 0:
        raise RuntimeError("konwersja")
    pdf = Path("bn/docs", id, id+".pdf")
    ref = Path("wz", id+".json")
    t, peak = Path(v+".time").read_text().split()
    check = json.loads(Path(v+".check.json").read_text())
    out = dict(seconds=float(t), rss_kib=int(peak), pdf=sha256(pdf.read_bytes()).hexdigest(),
               epubcheck=check["exit"] == 0, diagnostyka=check)
    raport = (d/"raport.txt").read_text()
    if "ROLE: BŁĄD" in raport:
        raise RuntimeError("Błąd klasyfikatora")
    rola = re.search(r"^ROLE: .*wierszy (\d+);",raport,re.M)
    out["role"] = int(rola[1]) if rola else 0
    scan = d/"work/scan"
    raw = list(scan.glob("*.raw"))
    if any(not f.with_suffix(".lines").exists() for f in raw):
        raise RuntimeError("Brak geometrii OCR")
    if any(f.read_text().strip() for f in raw) and not rola:
        raise RuntimeError("Brak oceny wierszy")
    if (id.startswith("scan-") or id.endswith("-skan") or id in ("rozklad","zmiana","prawa")) and not out["role"]:
        raise RuntimeError("Brak danych dla modelu ról")
    if ref.exists():
        out["ref"] = sha256(ref.read_bytes()).hexdigest()
        tsv = ref.with_suffix(".tsv")
        if id.startswith("scan-") and not id.startswith("scan-B") and not tsv.exists():
            raise RuntimeError("Brak hierarchii D2")
        if tsv.exists():
            out["tsv"] = sha256(tsv.read_bytes()).hexdigest()
        r = ocena.main(str(d/"wynik.epub"), str(ref), str(tsv) if tsv.exists() else None)
        out.update({k: r.get(k) for k in (
            "stron","nag_F1","poziom","nav_link","druk_link","druk_link_v3","druk_wzorzec_v3",
            "paginy2","paginy","paginy_wyj","listy_F1","listy_F1_v3","listy_stan","listy_wzorzec","listy_wyj",
            "bow_F1","typ5","diag5","typ6","typ4d_v3")})
    elif id.startswith("paginy-"):
        from paginy_dev import ocen
        ref = Path("wzor.json")
        out["ref"] = sha256(ref.read_bytes()).hexdigest()
        wzor = json.loads(ref.read_text())
        bloki, _ = ocena.epub_blocks(str(d/"wynik.epub"))
        out["sonda"] = ocen(bloki, wzor)
        if raw:
            for sufiks in ("raw","lines"):
                dane = [{"k":"p", "p":int(f.stem[1:]),"t":f.read_text()} for f in scan.glob("*."+sufiks)]
                out["sonda"][sufiks] = ocen(dane,wzor)["tytuly"]
        docx = " ".join(tokens(d, "docx"))
        out["sonda"]["kontrola_w4_docx"] = sum(docx.count(r["tekst"]) == 1 for r in wzor)
    elif id in ("rozklad","zmiana","prawa"):
        for ext in ("epub","docx"):
            f = d/("wynik."+ext)
            words = tokens(d, ext)
            out[ext] = [*policz(f),words.count("Nie,")]
            expected = [n for n in range(80 if id=="prawa" else 72,88) if n!=84]
            out["num_"+ext] = [int(n) for n in re.findall(r"\b\d+\b"," ".join(words))] == expected
            out["pairs_"+ext] = re.findall(r"\?|\bNie,", " ".join(words)) == ["?", "Nie,"]*(len(expected)+1)
    if os.environ.get("SPIS_DEV") == "1":
        from linki_spisu import policz as policz_spis
        from probka_spisu import WARIANTY, REDAKCJA, TYTULY, DRUGI
        if id in WARIANTY:
            if not out["role"]:
                raise RuntimeError("Brak danych OCR dla rozkładówki")
            out.update(policz_spis(d, [f"{t} {DRUGI}" for t in TYTULY], ocena.sim, REDAKCJA))
        elif id.startswith("scan-"):
            tytuly = [r["t"] for r in json.loads(ref.read_text())["spis"]]
            out.update(policz_spis(d, tytuly, ocena.sim))
    log = "\n".join(f.read_text(errors="ignore") for f in d.glob("*.log"))
    stages = {k:int(n)/1e9 for k,n in re.findall(r"^ETAP (\w+) (\d+)",log,re.M)}
    stages["render"] += sum(map(float,re.findall(r"^RENDER ([0-9.]+)",log,re.M)))
    stages.update({k:int(n)/1000 for k,n in re.findall(r"^CZAS (.+?): (\d+) ms",log,re.M)})
    out["stages"] = stages
    return out


def audit(id, ext):
    from collections import Counter
    from zipfile import ZipFile
    from lxml import etree
    from difflib import SequenceMatcher
    protected = {'B002_pl': [[24, '46aeeffe187efccd'], [61, '46aeeffe187efccd'], [84, '46aeeffe187efccd'], [99, '46aeeffe187efccd'], [109, '46aeeffe187efccd'], [132, '46aeeffe187efccd'], [146, '46aeeffe187efccd'], [160, '46aeeffe187efccd']], 'B107_pl': [[50, 'f9ef2a4aa4722236'], [57, 'f9ef2a4aa4722236'], [58, 'f9ef2a4aa4722236'], [76, '38d406d19d94df35'], [85, '38d406d19d94df35'], [86, '38d406d19d94df35'], [93, '38d406d19d94df35']], 'B308_pl': [[36, '85290ce1069017d8'], [94, '85290ce1069017d8'], [130, '85290ce1069017d8'], [148, '85290ce1069017d8']], 'B508_pl': [[47, '73878af6475563ef'], [48, '27564bd2ccd2034a'], [51, '7d6a58767cfe5cf4'], [64, '38572a2a43d624d0'], [67, '1284b0016aa8f724'], [68, '8b328800e7b20d95'], [75, '4db0f9e5d148e417'], [77, 'de102c26da3e173d'], [78, '8461afe436665778'], [84, 'c053b0cb8e7f49f9'], [87, '50aa07d309e64013'], [92, '1d70ca6e1fb3aa81'], [94, '72c6e0dd60712752'], [99, '3607132e4fd0adad'], [101, '6c48d9e2aa0a6b2a'], [104, 'ffdfa3381e4b33ca'], [110, '13bed9f312da8a44'], [111, '0b1f7dc57bf9f6df'], [113, '6669aad01f29554e'], [116, '2875c8aedcbe7360'], [117, '2d40c13303e94410'], [118, '4528456d17348d0d'], [120, 'd90629d00fbd28fd'], [121, 'de1bb0ad44af53b3'], [130, '4528456d17348d0d'], [131, 'd1a6bdcb454725c7'], [138, 'bc956b69239ff4f7'], [141, '4528456d17348d0d'], [143, 'a6956b0bd0403661'], [146, 'bbc70f3c3101a61d'], [148, '3ddb7852a5eb360d'], [154, '8f7a0f22718e2479'], [156, '4528456d17348d0d'], [158, 'a749ec2a63cbc02f']], 'B510_pl': [[34, '4c76d952f575ede1'], [132, '4c76d952f575ede1'], [138, '4c76d952f575ede1'], [150, '4c76d952f575ede1']], 'B606_pl': [[29, '62e795954a95cd1b']]}
    def digest(t):
        return sha256(t.encode()).hexdigest()[:16]
    def digits(d):
        if ext == 'epub':
            cells = [b['t'] for b in ocena.epub_blocks(str(d/'wynik.epub'))[0] if b['k']=='tab']
        else:
            with ZipFile(d/'wynik.docx') as z:
                doc = etree.fromstring(z.read('word/document.xml'))
                cells = [''.join(t.text or '' for t in c.iter('{*}t')) for c in doc.iter('{*}tc')]
        return Counter(re.findall(r'\d+', ' '.join(cells)))
    dirs = [Path('run', v, id) for v in ('base','candidate')]
    a,b = [tokens(d,ext) for d in dirs]
    x,y = [digits(d) for d in dirs]
    pages = json.loads(Path('wz',id+'.json').read_text())['strony_wiersze']
    texts = [' '+ocena.norm(' '.join(t))+' ' for t in (a,b)]
    checks = []
    local = []
    if ext == 'epub' and id in protected:
        for d in dirs:
            blocks = ocena.epub_blocks(str(d/'wynik.epub'))[0]
            local.append({p:' '+ocena.norm(' '.join(b['t'] for b in blocks if b['p']==p))+' ' for p,h in protected[id]})
    for p,h in protected.get(id,[]):
        line = next((s for s in (ocena.norm(l['t']) for l in pages[p-1]) if digest(s)==h),None)
        checks.append([p,h,*[s.count(' '+line+' ') if line else -1 for s in texts],*[s[p].count(" "+line+" ") if line else -1 for s in local]])
    delta = []
    if a!=b:
        for tag,i,j,k,l in SequenceMatcher(None,a,b).get_opcodes():
            if tag!='equal':
                delta.append([i,j-i,digest(' '.join(a[i:j])),k,l-k,digest(' '.join(b[k:l]))])
    return dict(checks=checks, table_minus=x-y, table_plus=y-x, fragments=delta)


def roznice(id):
    def targets(v):
        from zipfile import ZipFile
        from lxml import etree
        with ZipFile(Path("run", v, id, "wynik.epub")) as z:
            xml = etree.fromstring(z.read(next(n for n in z.namelist() if n.endswith("nav.xhtml"))))
            return [("".join(a.itertext()), a.attrib["href"]) for a in xml.iter("{*}a")]
    a, b = targets("base"), targets("candidate")
    out = dict(nav_targets=sorted(a)==sorted(b), nav_order_changed=a!=b)
    for ext in ("epub","docx"):
        result = compare(*(tokens(Path("run", v, id),ext) for v in ("base","candidate")))
        out[ext] = {k:result[k] for k in ("identical","removed_n","added_n")}
        out[ext].update(audit(id,ext))
    return out


if __name__ == "__main__":
    id, v = sys.argv[1:]
    data = roznice(id) if v == "diff" else pomiar(id,v)
    row = json.dumps(data,ensure_ascii=False)
    Path("wynik", id+"."+v+".json").write_text(row)
    print("PARA",id,v,row,flush=True)
