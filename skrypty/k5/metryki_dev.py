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
        import subprocess, zlib, base64, io
        from PIL import Image
        for hit in r["hits5"]:
            pn=str(hit["page"])
            print("HIT78",id,json.dumps(hit),flush=True)
            try:
                # Mapa gęstości tuszu w siatce 96 × 128, cztery poziomy, bez tekstu.
                raw=subprocess.check_output(["pdftoppm","-f",pn,"-l",pn,"-singlefile","-gray","-scale-to","512",str(pdf)],stderr=subprocess.DEVNULL)
                im=Image.open(io.BytesIO(raw)).resize((96,128),Image.Resampling.BOX)
                ink=bytes(min(3,(255-x+6)//14) for x in im.tobytes())
                print("MAP78",id,pn,base64.b64encode(zlib.compress(ink,9)).decode(),flush=True)
            except Exception:
                print("MAP-ERROR",id,pn)
        out.update({k: r.get(k) for k in (
            "stron","nag_F1","poziom","nav_link","druk_link","druk_link_v3","druk_wzorzec_v3",
            "paginy2","paginy","paginy_wyj","listy_F1","listy_F1_v3","listy_stan","listy_wzorzec","listy_wyj",
            "bow_F1","typ5","pw2","diag5","typ6","typ4d_v3")})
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
    return out


if __name__ == "__main__":
    id, v = sys.argv[1:]
    data = roznice(id) if v == "diff" else pomiar(id,v)
    row = json.dumps(data,ensure_ascii=False)
    Path("wynik", id+"."+v+".json").write_text(row)
    print("PARA",id,v,row,flush=True)
