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


def dash_audit(id):
    import unicodedata
    from collections import Counter
    ref=json.loads(Path('wz',id+'.json').read_text())['strony_wiersze']
    dirs=[Path('run',v,id) for v in ('base','candidate')]
    blocks=[ocena.epub_blocks(str(d/'wynik.epub'))[0] for d in dirs]
    def key(t):
        return ' '.join(ocena.norm(ocena.LEAD.sub('',t)).split()[:5])
    def compact(t):
        return re.sub(r'\s+','',unicodedata.normalize('NFKC',t)).lower()
    def letters(t):
        return ''.join(c for c in t if c.isalnum())
    streams={}
    diff={}
    for ext in ['epub','docx']:
        a,b=[compact(' '.join(tokens(d,ext))) for d in dirs]
        streams[ext]=b
        x,y=letters(a),letters(b)
        diff[ext]=[x==y,sum((Counter(x)-Counter(y)).values()),sum((Counter(y)-Counter(x)).values()),
                   [b.count(c)-a.count(c) for c in '-–—']]
        if x!=y:
            # Czy to tylko przeniesienie ciągu bez zmiany liter/cyfr?
            from rapidfuzz.distance import Levenshtein
            prefix=0
            while prefix<min(len(x),len(y)) and x[prefix]==y[prefix]: prefix+=1
            tail=0
            while tail<min(len(x),len(y))-prefix and x[-1-tail]==y[-1-tail]:tail+=1
            xx=x[prefix:len(x)-tail]
            yy=y[prefix:len(y)-tail]
            if max(len(xx),len(yy))<=25000:
                edits=Levenshtein.opcodes(xx,yy)
                diff[ext].append([[tag,prefix+i,j-i,prefix+k,l-k] for tag,i,j,k,l in edits if tag!='equal'][:12])
            else:diff[ext].append(['span',prefix,len(xx),len(yy)])
    rows=[]
    for p,pg in enumerate(ref,1):
        for i,l in enumerate(pg,1):
            t=l['t'].strip()
            if l['role']!='lista' or not t or t[0] not in '-–—−\uf02d':continue
            k=key(t)
            if not k: continue
            def matches(b):
                s=key(b['t'])
                return s and (s.startswith(k) or k.startswith(s) and len(s)>=8)
            hits=[[b for b in bs if abs(b['p']-p)<=1 and b['k']=='li' and matches(b)] for bs in blocks]
            near=[b for b in blocks[1] if abs(b['p']-p)<=1]
            head=compact(t)[:21]
            loc=next((b['k']+('0' if compact(b['t']).startswith(head) else '+') for b in near if head in compact(b['t'])),'-')
            rows.append([p,i,sha256(ocena.norm(t).encode()).hexdigest()[:16],int(bool(hits[0])),int(bool(hits[1])),loc,
                         int(head in streams['epub']),int(head in streams['docx'])])
    print('DASH88',id,json.dumps([rows,diff],separators=(',',':')),flush=True)
    return dict(rows=rows,checks=diff)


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
    out["audit"]=dash_audit(id)
    return out


if __name__ == "__main__":
    id, v = sys.argv[1:]
    data = roznice(id) if v == "diff" else pomiar(id,v)
    row = json.dumps(data,ensure_ascii=False)
    Path("wynik", id+"."+v+".json").write_text(row)
    print("PARA",id,v,row,flush=True)
