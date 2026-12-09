#!/usr/bin/env python3
"""Sonda DocLayNet v1.2 (plan D, 09.12): czy ramki klas (bboxes) dają się przenieść na wiersze pdfminera z wbudowanego
jednostronicowego PDF-u (tak jak wzorzec.py dla etykiety.py). Sprawdza warianty układu współrzędnych (xywh / xyxy,
skala coco→punkty, wyrównanie do kwadratu 1025) i wybiera ten, który pokrywa najwięcej wierszy.
  python3 dln_sonda.py <plik.parquet> <wyjście.txt> [stron]"""
import sys, io, os, json, re, statistics, tempfile
from collections import Counter, defaultdict
import pyarrow.parquet as pq
os.environ["WZ_FIGURY"] = "1"
sys.path.insert(0, os.path.dirname(__file__)); import wzorzec as WZ

KL = {1: "Caption", 2: "Footnote", 3: "Formula", 4: "List-item", 5: "Page-footer", 6: "Page-header", 7: "Picture",
      8: "Section-header", 9: "Table", 10: "Text", 11: "Title"}
src, dst = sys.argv[1], sys.argv[2]; NMAX = int(sys.argv[3]) if len(sys.argv) > 3 else 300
out = open(dst, "w")
def P(*a): print(*a, file=out); out.flush()

def warianty(bb, md, W, H):
    cw, ch = md["coco_width"], md["coco_height"]
    ow, oh = md["original_width"], md["original_height"]
    res = {}
    for fmt in ("xywh", "xyxy"):
        b = [(x, y, x + w, y + h) if fmt == "xywh" else (x, y, w, h) for x, y, w, h in bb]
        # a) skala osobno w osiach coco→strona pdfminera
        res[fmt + "_rozciag"] = [(x0 * W / cw, y0 * H / ch, x1 * W / cw, y1 * H / ch) for x0, y0, x1, y1 in b]
        # b) wspólna skala (dłuższy bok = 1025) i wyśrodkowanie
        s = max(W, H) / max(cw, ch); px = (cw - W / s) / 2; py = (ch - H / s) / 2
        res[fmt + "_kwadrat"] = [((x0 - px) * s, (y0 - py) * s, (x1 - px) * s, (y1 - py) * s) for x0, y0, x1, y1 in b]
        # c) skala z original_* (gdy pdfminer ma inny MediaBox)
        res[fmt + "_orig"] = [(x0 * ow / cw, y0 * oh / ch, x1 * ow / cw, y1 * oh / ch) for x0, y0, x1, y1 in b]
    return res

def pokrycie(lines, boxes):
    hit = 0; cat = []
    for l in lines:
        cx = (l["x0"] + l["x1"]) / 2; cy = (l["top"] + l["bot"]) / 2
        k = [i for i, (x0, y0, x1, y1) in enumerate(boxes) if x0 - 2 <= cx <= x1 + 2 and y0 - 2 <= cy <= y1 + 2]
        if k:
            hit += 1
            # najmniejsza ramka (zagnieżdżone: Caption w Picture itp.)
            cat.append(min(k, key=lambda i: (boxes[i][2] - boxes[i][0]) * (boxes[i][3] - boxes[i][1])))
        else: cat.append(None)
    return hit, cat

pf = pq.ParquetFile(src)
P("schemat:", pf.schema_arrow.names, "grup wierszy:", pf.num_row_groups, "wierszy:", pf.metadata.num_rows)
cols = ["bboxes", "category_id", "pdf_cells", "metadata", "pdf"]
st = Counter(); kat = Counter(); dokcat = Counter(); per_doc = Counter(); role = Counter(); jez = Counter(); fonty = Counter()
best = Counter(); stron = 0; pokr = []; kl_wiersza = Counter(); przyk = 0
for rg in range(pf.num_row_groups):
    if stron >= NMAX: break
    t = pf.read_row_group(rg, columns=cols).to_pylist()
    for r in t:
        if stron >= NMAX: break
        stron += 1; md = r["metadata"]; dokcat[md["doc_category"]] += 1; per_doc[md["original_filename"]] += 1
        for c in r["category_id"]: kat[KL.get(c, c)] += 1
        txt = " ".join(c["text"] for cl in r["pdf_cells"] for c in cl)
        jez["pl" if re.search("[ąęłńśźż]", txt) else "de" if re.search("[äöüß]", txt) else "inne"] += 1
        fonty["z_fontem" if any(c.get("font") and c["font"].get("name") for cl in r["pdf_cells"] for c in cl) else "bez"] += 1
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f: f.write(r["pdf"] or b""); fn = f.name
        try: pg = WZ.lines_of(fn)
        except Exception as e: st["pdf_blad"] += 1; P("pdf błąd", md["page_hash"][:12], str(e)[:100]); continue
        finally: os.unlink(fn)
        if len(pg) != 1: st[f"stron_pdf_{len(pg)}"] += 1
        if not pg or not pg[0]["lines"]: st["bez_wierszy"] += 1; continue
        p0 = pg[0]; L = p0["lines"]
        V = warianty(r["bboxes"], md, p0["w"], p0["h"])
        sc = {k: pokrycie(L, b)[0] for k, b in V.items()}
        k = max(sc, key=sc.get); best[k] += 1; pokr.append(sc[k] / len(L))
        _, cat = pokrycie(L, V[k])
        for c in cat: kl_wiersza[KL.get(r["category_id"][c]) if c is not None else "brak_ramki"] += 1
        if przyk < 4:
            przyk += 1
            P(f"\n--- przykład {przyk}: md={json.dumps({x: md[x] for x in md if x != 'original_filename'})}")
            P("  strona pdfminer w,h:", round(p0["w"], 1), round(p0["h"], 1), "| ramki:", [(KL[c], [round(v) for v in b]) for c, b in list(zip(r["category_id"], r["bboxes"]))[:4]])
            P("  komórki:", [(c["text"][:30], [round(v) for v in c["bbox"]], (c.get("font") or {}).get("size")) for cl in r["pdf_cells"][:2] for c in cl[:2]])
            P("  wiersze:", [(l["t"][:30], l["x0"], l["top"], l["x1"], l["bot"]) for l in L[:4]])
            P("  pokrycie wariantów:", {k2: f"{v}/{len(L)}" for k2, v in sc.items()})
P(f"\nstron: {stron}, statusy: {dict(st)}")
P("najlepszy wariant:", dict(best))
if pokr: P(f"pokrycie wierszy ramkami: mediana {statistics.median(pokr):.3f}, p10 {sorted(pokr)[len(pokr)//10]:.3f}, < 0.8: {sum(x < 0.8 for x in pokr)}")
P("klasy ramek:", dict(kat.most_common()))
P("klasy wierszy:", dict(kl_wiersza.most_common()))
P("kategorie dok.:", dict(dokcat)); P("język (znaki):", dict(jez)); P("fonty w komórkach:", dict(fonty))
d = Counter(per_doc.values()); P("stron na dokument (w próbce):", dict(sorted(d.items())), "dokumentów:", len(per_doc))
