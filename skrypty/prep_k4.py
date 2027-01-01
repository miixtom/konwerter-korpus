#!/usr/bin/env python3
"""K4: rozpakowane części z GitHub Actions (k4/docs/<ID>/pNNN.jpg + strony.json + meta.json) → docs/<ID>/<ID>.pdf,
gt.txt (tekst główny, bez przypisów i pagin), meta.json (przypisy, tabele, nagłówki, podział strojenie/kontrola 2:1).
python3 prep_k4.py <katalog_z_k4/docs> ..."""
import os, sys, json, re, hashlib, shutil, img2pdf
DOCS = os.environ.get("K4DOCS", "/home/claude/korpus/k4/docs"); PODZ = int(os.environ.get("PODZIAL", "3"))

def clean(t):
    """Poprawki wzorca: ſ rozdzielone spacjami przez szablon (Engli ſ h), surowe wiersze tabel wiki (|- |225||1940||The)."""
    t = re.sub(r"(?<=\w) ?ſ ?(?=\w)", "ſ", t)
    t = re.sub(r"(?<=\w) ſ\b", "ſ", t)
    if "||" in t or t.startswith("|-") or "|style=" in t:
        t = re.sub(r'\|?\s*style="[^"]*"\s*\|', "|", t)
        t = re.sub(r"\|-", " ", t); t = re.sub(r"\|\|?", " ", t); t = re.sub(r"\s+", " ", t).strip()
    return t

def join_pages(pages):
    out = []; n0 = None
    for p in pages:
        obok = n0 is None or p.get("n") is None or p["n"] == n0 + 1; n0 = p.get("n")      # wyraz przenosi się tylko na następną stronę, nie na odległą
        paras = [clean(x) for x in p["paras"] if x.strip()]
        if obok and out and paras and re.search(r"\w[-‐­]$", out[-1]) and re.match(r"[a-ząćęłńóśźż]", paras[0]):
            out[-1] = out[-1][:-1] + paras[0]; paras = paras[1:]
        out += paras
    return out

def main():
    os.makedirs(DOCS, exist_ok=True); n = 0
    for src in sys.argv[1:]:
        for ID in sorted(os.listdir(src)):
            S = f"{src}/{ID}"
            if not os.path.exists(f"{S}/strony.json"): continue
            pages0 = json.load(open(f"{S}/strony.json", encoding="utf-8")); meta0 = json.load(open(f"{S}/meta.json", encoding="utf-8"))
            imgs0 = sorted(f for f in os.listdir(S) if f.endswith(".jpg"))
            if len(imgs0) != len(pages0): continue
            # próbka = 2 pary kolejnych stron z różnych miejsc książki → 2 dokumenty (bez sztucznego łączenia stron 2 i 3)
            parts = [("a", 0, 2), ("b", 2, 4)] if meta0["rodzaj"] == "probka" and len(pages0) == 4 else [("", 0, len(pages0))]
            for suf, i0, i1 in parts:
              ID2 = ID + suf; D = f"{DOCS}/{ID2}"
              if os.path.exists(f"{D}/gt.txt") and not os.environ.get("TYLKO_GT"): continue
              pages = pages0[i0:i1]; imgs = imgs0[i0:i1]; meta = dict(meta0); meta["id"] = ID2; meta["strony"] = len(pages)
              os.makedirs(D, exist_ok=True)
              with open(f"{D}/{ID2}.pdf", "wb") as f:
                  f.write(img2pdf.convert([f"{S}/{i}" for i in imgs], layout_fun=img2pdf.get_fixed_dpi_layout_fun((300, 300))))
              gt = join_pages(pages)
              open(f"{D}/gt.txt", "w", encoding="utf-8").write("\n\n".join(gt))
              h = int(hashlib.md5(meta["indeks"].encode()).hexdigest(), 16)
              meta.update(podzial="kontrola" if h % PODZ == 0 else "strojenie",
                          przypisy_txt=[f for p in pages for f in p["fns"]], tabele_kom=[p["tabs"] for p in pages],
                          naglowki=[x for p in pages for x in p["heads"]], jakosc=[p["quality"] for p in pages],
                          tytuly=[p["title"] for p in pages], szer=[p.get("szer") for p in pages])
              json.dump(meta, open(f"{D}/meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
              json.dump(pages, open(f"{D}/strony.json", "w", encoding="utf-8"), ensure_ascii=False)
              n += 1
    print("dokumentów:", n, "razem:", len(os.listdir(DOCS)))

if __name__ == "__main__": main()
