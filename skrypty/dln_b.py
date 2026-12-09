#!/usr/bin/env python3
"""DocLayNet v1.2 jako źródło etapu B (plan D, 09.12; licencja CDLA-Permissive-1.0, docling-project/DocLayNet-v1.2).
Ręczne ramki 11 klas zamiast reguł wzorzec.py — role wierszy bez zgadywania z typografii (tabele, przypisy, wzory,
podpisy, listy w dokumentach finansowych, naukowych, prawnych, instrukcjach, patentach, przetargach).

  python3 dln_b.py pobierz <b> <shard> <stron>    — plik parquet (train-NNNNN, wybrany z RUNDA·NSHARD+shard),
        strony zgrupowane po dokumencie źródłowym (≤ DLN_MAXS stron na dokument) → b/docs/<ID>/<ID>.pdf, meta.json, dln.json
  python3 dln_b.py wzorzec <katalog dok.> <wzorzec.json> <katalog wzorzec.py>
        — wiersze pdfminera (wzorzec.lines_of, WZ_FIGURY=1: te same współrzędne co skan) + rola z ramki DocLayNet.

Sonda 2 (09.12, 300 stron): ramki = [x, y, w, h] w pikselach obrazu 1025×1025, skala osobno w osiach (szer./1025,
wys./1025) — pokrycie wierszy ramkami mediana 1,000 (p10 1,000). Odwzorowanie (spójne z wzorzec.py, żeby etykiety
DocLayNet i Biblioteki Nauki znaczyły to samo):
  Title → nag poz. 1; Section-header → nag, poziom z rangi stopnia w dokumencie (od 2, gdy dokument ma Title);
  Page-header/-footer → numer (sam numer) albo pagina; List-item → lista (pierwszy wiersz ramki, dalsze → tekst, jak
  wzorzec: znak wypunktowania tylko w pierwszym); Caption → podpis (pierwszy wiersz, dalsze tekst); Text → tekst;
  Picture → ilustracja (tekst w grafice); Table → tabela, Footnote → przypis, Formula → wzor (role spoza treningu C —
  trenuj_c.py pomija nieznane — zachowane na przyszłe klasy); wiersz bez ramki → poza (poza treningiem).
Drukowany spis (wzorzec.printed_toc) jak w B → etykiety.py nadaje rolę spis."""
import sys, os, re, io, json, hashlib, statistics, subprocess
from collections import Counter, defaultdict

KL = {1: "Caption", 2: "Footnote", 3: "Formula", 4: "List-item", 5: "Page-footer", 6: "Page-header", 7: "Picture",
      8: "Section-header", 9: "Table", 10: "Text", 11: "Title"}
HF = "https://huggingface.co/datasets/docling-project/DocLayNet-v1.2/resolve/main/data/train-{:05d}-of-00072.parquet"
MAXS = int(os.environ.get("DLN_MAXS", "40"))


def pobierz(B, shard, stron):
    import pyarrow.parquet as pq, pypdf
    runda = int(os.environ.get("RUNDA", "0")); nsh = int(os.environ.get("NSHARD", "20"))
    # pliki train są ułożone po kategorii dokumentu (r20: przebiegi 0–6 same ustawy, 7–17 instrukcje) — stała losowa
    # permutacja plików: każda runda ma przekrój kategorii; 72 pliki = ~3,6 rundy po 20 przebiegów bez powtórki
    perm = list(range(72)); __import__("random").Random(72).shuffle(perm)
    # 09.12 (r21 Z5: 6/20 przebiegów powtórzyło dokumenty r20 — permutacja trafiała w pliki już pobrane, a dokumenty
    # brane od początku pliku): najpierw pliki jeszcze nieużyte (wg zebrane.txt: dln:train-NNNNN:hash:c0), w kolejności
    # permutacji od miejsca rundy; dokumenty już zebrane (hash nazwy, w dowolnym pliku) pomijane
    seen_f, seen_h = set(), set()
    zf = os.environ.get("ZEBRANE", "zebrane.txt")
    if os.path.exists(zf):
        for l in open(zf):
            c = l.strip().split(":")
            if len(c) >= 3 and c[0] == "dln": seen_f.add(int(c[1].split("-")[1])); seen_h.add(c[2])
    st = (runda * nsh) % 72; rot = perm[st:] + perm[:st]
    order = [f for f in rot if f not in seen_f] + [f for f in rot if f in seen_f]
    nr = order[shard % 72]
    print(f"DocLayNet: zebrane wcześniej {len(seen_h)} dokumentów z {len(seen_f)} plików; plik train-{nr:05d}" + (" (już użyty)" if nr in seen_f else ""))
    src = f"/tmp/dln_{nr}.parquet"
    if not os.path.exists(src):
        subprocess.run(["curl", "-sSL", "--retry", "4", "--retry-delay", "20", "-o", src, HF.format(nr)], check=True)
    pf = pq.ParquetFile(src); docs = defaultdict(list); used = 0
    for rg in range(pf.num_row_groups):
        for r in pf.read_row_group(rg, columns=["bboxes", "category_id", "metadata", "pdf", "pdf_cells"]).to_pylist():
            # strona bez komórek tekstu PDF (r20 s18: patenty — tekst jako grafika, 0 wierszy pdfminera) nie da etykiet
            if not any(c.get("text", "").strip() for cl in (r["pdf_cells"] or []) for c in cl): continue
            r.pop("pdf_cells"); md = r["metadata"]; docs[md["original_filename"]].append(r)
    made = 0; info = []
    pomin = 0
    for fn, rows in docs.items():
        if hashlib.sha1(fn.encode()).hexdigest()[:6] in seen_h: pomin += 1; continue
        rows.sort(key=lambda r: r["metadata"]["page_no"])
        for c0 in range(0, len(rows), MAXS):
            part = rows[c0:c0 + MAXS]
            if used + len(part) > stron: part = part[:max(0, stron - used)]
            if not part: break
            w = pypdf.PdfWriter(); ok = []
            for r in part:
                try:
                    rd = pypdf.PdfReader(io.BytesIO(r["pdf"]))
                    if len(rd.pages) != 1: continue
                    w.add_page(rd.pages[0]); ok.append(r)
                except Exception: continue
            if not ok: continue
            md = ok[0]["metadata"]; h = hashlib.sha1(fn.encode()).hexdigest()[:6]
            ID = f"D{runda}{shard:02d}d{made:02d}_{h}"; d = f"{B}/docs/{ID}"; os.makedirs(d, exist_ok=True)
            with open(f"{d}/{ID}.pdf", "wb") as f: w.write(f)
            json.dump([{"bboxes": r["bboxes"], "category_id": r["category_id"], "page_no": r["metadata"]["page_no"]} for r in ok],
                      open(f"{d}/dln.json", "w"))
            meta = dict(id=ID, oai=f"dln:train-{nr:05d}:{h}:{c0}", rodzaj="doclaynet", jezyk="?", stron=len(ok), tytul=f"DocLayNet {md['doc_category']} ({md['collection']})",
                        licencja="CDLA-Permissive-1.0 (DocLayNet v1.2)", zrodlo=f"docling-project/DocLayNet-v1.2 train-{nr:05d}",
                        dln_kategoria=md["doc_category"], dln_stron_dok=md["num_pages"], dln_strony=[r["metadata"]["page_no"] for r in ok])
            json.dump(meta, open(f"{d}/meta.json", "w"), ensure_ascii=False)
            used += len(ok); made += 1; info.append((ID, md["doc_category"], len(ok)))
        if used >= stron: break
    os.remove(src)
    print(f"DocLayNet: plik train-{nr:05d}, dokumentów {made} (pominięte zebrane wcześniej: {pomin}), stron {used}/{stron}:", Counter(c for _, c, _ in info))


PAGENUM = re.compile(r"^[\[\(\-–—\s]*(\d{1,4}|[ivxlcdm]{1,6})[\]\)\-–—\s]*$", re.I)


def wzorzec(d, dst, sdir):
    os.environ["WZ_FIGURY"] = "1"; sys.path.insert(0, sdir); import wzorzec as WZ
    ID = os.path.basename(d.rstrip("/")); A = json.load(open(f"{d}/dln.json"))
    P = WZ.lines_of(f"{d}/{ID}.pdf")
    if len(P) != len(A): raise SystemExit(f"{ID}: stron PDF {len(P)} ≠ ramek {len(A)}")
    cs = Counter()
    for p in P:
        for l in p["lines"]: cs[l["sz"]] += l["n"]
    body = cs.most_common(1)[0][0] if cs else 10.0
    stat = Counter(); hit = tot = 0
    for p, a in zip(P, A):
        W_, H_ = p["w"], p["h"]
        boxes = [(x * W_ / 1025, y * H_ / 1025, (x + w) * W_ / 1025, (y + h) * H_ / 1025) for x, y, w, h in a["bboxes"]]
        first = set()
        for l in p["lines"]:
            cx = (l["x0"] + l["x1"]) / 2; cy = (l["top"] + l["bot"]) / 2
            k = [i for i, (x0, y0, x1, y1) in enumerate(boxes) if x0 - 2 <= cx <= x1 + 2 and y0 - 2 <= cy <= y1 + 2]
            tot += 1
            if not k: l["role"] = "poza"; l["dln"] = None; stat["poza"] += 1; continue
            hit += 1
            i = min(k, key=lambda i: (boxes[i][2] - boxes[i][0]) * (boxes[i][3] - boxes[i][1]))   # zagnieżdżone: najmniejsza
            c = KL.get(a["category_id"][i], "?"); l["dln"] = c; l["dbox"] = i; fst = i not in first; first.add(i)
            t = l["t"].strip()
            l["role"] = {"Title": "nag", "Section-header": "nag", "List-item": "lista" if fst else "tekst",
                         "Caption": "podpis" if fst else "tekst", "Text": "tekst", "Picture": "ilustracja", "Table": "tabela",
                         "Footnote": "przypis", "Formula": "wzor"}.get(c, "tekst")
            if c in ("Page-header", "Page-footer"): l["role"] = "numer" if PAGENUM.match(t) else "pagina"
            stat[l["role"]] += 1
        # nagłówek wielowierszowy: wiersze jednej ramki Title/Section-header → jeden (jak wzorzec.py)
        merged = []
        for l in p["lines"]:
            m = merged[-1] if merged else None
            if m and l["role"] == "nag" and m["role"] == "nag" and m.get("dbox") == l.get("dbox"):
                m["t"] += " " + l["t"]; m["bot"] = max(m["bot"], l["bot"]); m["top"] = min(m["top"], l["top"])
                m["x0"] = min(m["x0"], l["x0"]); m["x1"] = max(m["x1"], l["x1"]); continue
            merged.append(dict(l))
        p["lines"] = merged
    has_title = any(l.get("dln") == "Title" for p in P for l in p["lines"])
    hs = sorted({round(l["sz"]) for p in P for l in p["lines"] if l.get("dln") == "Section-header"}, reverse=True)
    for p in P:
        for l in p["lines"]:
            if l.get("dln") == "Title": l["lvl"] = 1
            elif l.get("dln") == "Section-header": l["lvl"] = min(3, hs.index(round(l["sz"])) + (2 if has_title else 1))
    ptext = [WZ.norm(" ".join(l["t"] for l in p["lines"])) for p in P]
    spis = WZ.printed_toc(P, ptext)
    json.dump({"pdf": f"{d}/{ID}.pdf", "strony": len(P), "body": body, "zakladki": [], "spis": spis, "zrodlo": "doclaynet",
               "dln_pokrycie": round(hit / max(1, tot), 4), "dln_wierszy": tot,
               "strony_wiersze": [[{k: l[k] for k in ("t", "role", "lvl", "sz", "b", "top", "bot", "x0", "x1") if k in l} for l in p["lines"]] for p in P],
               "strony_wym": [[round(p["w"], 1), round(p["h"], 1)] for p in P],
               "strony_grafika": [p.get("grafika", []) for p in P]}, open(dst, "w"), ensure_ascii=False)
    print(f"{dst}: DocLayNet stron {len(P)}, pokrycie ramkami {hit}/{tot}, spis {len(spis)}, role {dict(stat)}")


if __name__ == "__main__":
    if sys.argv[1] == "pobierz": pobierz(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif sys.argv[1] == "wzorzec": wzorzec(sys.argv[2], sys.argv[3], sys.argv[4])
