#!/usr/bin/env python3
"""Baza tabel: z dokumentów K5-podobnych (digital.pdf + skan <ID>.pdf z przekosem i zniszczeniem) wycina tabele
ze SKANU i zapisuje ich strukturę z warstwy tekstu PDF (pymupdf find_tables): ramki wierszy, kolumn i komórek
(w pikselach wycinka) oraz tekst komórek. Do treningu i oceny modelu struktury tabeli.

Użycie: tabele_wyciag.py <katalog docs> <katalog wyjścia>
Wynik: <wyj>/<ID>_s<strona>_t<nr>.jpg + .json:
  {"doc","page","dpi","kat","w","h","rows":[[y0,y1],...],"cols":[[x0,x1],...],
   "cells":[{"r","c","rs","cs","box":[x0,y0,x1,y1],"text"}], "podzial"}
Filtr: ≥ 2 wiersze i ≥ 2 kolumny, tekst w ≥ 30% komórek, bez spisów (kropki prowadzące), wycinek ≥ 60 px.
"""
import os, sys, json, re
import fitz
from PIL import Image

LEADER = re.compile(r"(\.\s?){4,}|…{2,}")


def page_image(scan, pno, dpi, kat):
    pg = scan[pno]
    # skan to PDF ze stroną-obrazem: obraz w rozdzielczości skanu
    pix = pg.get_pixmap(dpi=dpi)
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("L")
    if kat:   # skan był obrócony o kat (PIL, przeciwnie do zegara, bez powiększenia) — obrót z powrotem
        im = im.rotate(-kat, resample=Image.BICUBIC, expand=False, fillcolor=255)
    return im


def main(src, out):
    os.makedirs(out, exist_ok=True)
    n_tab = 0; n_doc = 0
    for ID in sorted(os.listdir(src)):
        D = f"{src}/{ID}"
        mp = f"{D}/meta.json"
        if not (os.path.exists(mp) and os.path.exists(f"{D}/digital.pdf") and os.path.exists(f"{D}/{ID}.pdf")): continue
        meta = json.load(open(mp, encoding="utf-8"))
        if not meta.get("tabele"): continue
        dpi = int(meta.get("dpi", 300)); zn = meta.get("zniszczenie") or {}
        def kat_of(pno):   # zniszczenie: słownik albo lista — po jednym na stronę
            z = zn[pno] if isinstance(zn, list) and pno < len(zn) else (zn if isinstance(zn, dict) else {})
            return float((z or {}).get("kat", 0) or 0)
        try:
            dig = fitz.open(f"{D}/digital.pdf"); scan = fitz.open(f"{D}/{ID}.pdf")
        except Exception:
            continue
        n_doc += 1
        for pno in range(min(len(dig), len(scan))):
            try:
                tabs = dig[pno].find_tables().tables
            except Exception:
                continue
            if not tabs: continue
            s = dpi / 72.0; kat = kat_of(pno)
            im = None
            for ti, t in enumerate(tabs):
                try:
                    data = t.extract()
                except Exception:
                    continue
                nr, nc = t.row_count, t.col_count
                if nr < 2 or nc < 2: continue
                flat = [c for r in data for c in r if c is not None]
                filled = [c for c in flat if str(c).strip()]
                if len(filled) < 0.3 * max(1, nr * nc): continue
                if sum(1 for c in filled if LEADER.search(str(c))) >= 0.3 * len(filled): continue   # spis treści
                x0, y0, x1, y1 = t.bbox
                pad = 6
                bx = [max(0, int(x0 * s) - pad), max(0, int(y0 * s) - pad), int(x1 * s) + pad, int(y1 * s) + pad]
                if im is None: im = page_image(scan, pno, dpi, kat)
                bx[2] = min(bx[2], im.width); bx[3] = min(bx[3], im.height)
                if bx[2] - bx[0] < 60 or bx[3] - bx[1] < 60: continue
                crop = im.crop(tuple(bx))
                def P(v, o): return round(v * s - o, 1)
                rows = [[P(r.bbox[1], bx[1]), P(r.bbox[3], bx[1])] for r in t.rows]
                # kolumny: granice z komórek pierwszego wiersza bez scaleń, inaczej z wszystkich komórek
                colx = {}
                for r in t.rows:
                    for ci, cb in enumerate(r.cells):
                        if cb is None: continue
                        colx.setdefault(ci, []).append((cb[0], cb[2]))
                cols = [[P(min(a for a, _ in colx[ci]), bx[0]), P(max(b for _, b in colx[ci]), bx[0])] if ci in colx else None for ci in range(nc)]
                cells = []
                for ri, r in enumerate(t.rows):
                    for ci, cb in enumerate(r.cells):
                        if cb is None: continue
                        # rozpiętość: ile kolejnych pól w wierszu/kolumnie to None (scalone)
                        cs = 1
                        while ci + cs < nc and r.cells[ci + cs] is None: cs += 1
                        rs = 1
                        while ri + rs < nr and ci < len(t.rows[ri + rs].cells) and t.rows[ri + rs].cells[ci] is None: rs += 1
                        txt = data[ri][ci] if ri < len(data) and ci < len(data[ri]) else None
                        cells.append(dict(r=ri, c=ci, rs=rs, cs=cs, box=[P(cb[0], bx[0]), P(cb[1], bx[1]), P(cb[2], bx[0]), P(cb[3], bx[1])],
                                          text=(txt or "").strip()))
                name = f"{ID}_s{pno + 1}_t{ti + 1}"
                if max(crop.size) > 1800:   # bardzo duże wycinki zmniejszone; ramki w tej samej skali
                    k = 1800 / max(crop.size)
                    crop = crop.resize((int(crop.width * k), int(crop.height * k)), Image.LANCZOS)
                    def sc(v): return round(v * k, 1)
                    rows = [[sc(a), sc(b)] for a, b in rows]
                    cols = [[sc(c[0]), sc(c[1])] if c else None for c in cols]
                    for c in cells: c["box"] = [sc(v) for v in c["box"]]
                crop.save(f"{out}/{name}.jpg", quality=85)
                json.dump(dict(doc=ID, page=pno + 1, dpi=dpi, kat=kat, w=crop.width, h=crop.height, rows=rows, cols=cols,
                               cells=cells, podzial=meta.get("podzial"), jezyk=meta.get("jezyk")),
                          open(f"{out}/{name}.json", "w", encoding="utf-8"), ensure_ascii=False)
                n_tab += 1
    print(f"tabele: {n_tab} z {n_doc} dokumentów z tabelami")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
