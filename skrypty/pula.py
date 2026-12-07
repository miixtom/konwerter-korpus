#!/usr/bin/env python3
"""Pula zestawu akceptacyjnego (A2): METADANE dokumentów z otwartych źródeł (bez plików — te pobiera przegląd), z cechami
zmierzonymi na samym PDF, do losowania warstwowego po kategoriach. Rozłączna z treningiem B (OAI z wydania struktura-b,
lista ZEBRANE) i z oceną (dane/ocena_bn.txt) — inaczej mierzylibyśmy na danych, na których model się uczył.
  ZRODLO=bn|wl|ia SHARD=s NSHARD=n N=<docelowo dokumentów> CZAS=<min> ZEBRANE=zebrane.txt python3 pula.py wyj.jsonl
Źródła:
  bn — Biblioteka Nauki (OAI-PMH; książki i artykuły; PDF z warstwą tekstu = wzorzec słów i ról, skan robi skan_b.py)
  wl — Wolne Lektury (API; PDF + EPUB tego samego wydania = wzorzec struktury: nagłówki, spis, akapity)
  ia — Internet Archive (prawdziwe skany polskich książek z nakładką OCR — miara jak autoaudyt aplikacji)
Cechy (próbka ≤ 8 stron, pdfplumber): tekst (znaków/str.), skan (obraz ≥ 80% strony), kolumny (przerwa w środku
szerokości), wzory (znaki/kroje matematyczne), ilustracje (obrazy nie na całą stronę, krzywe wektorowe), tabele (linie
poziome), rozkładówka (strona pozioma). Kategoria główna — pierwsza pasująca wg KOLEJNOSC (losowanie warstwowe)."""
import os, sys, io, re, json, time, hashlib, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k5_pobierz as K
import pdfplumber

ZR = os.environ.get("ZRODLO", "bn"); SHARD = int(os.environ.get("SHARD", "0")); NSH = int(os.environ.get("NSHARD", "1"))
N = int(os.environ.get("N", "100")); T_END = time.time() + 60 * float(os.environ.get("CZAS", "80"))
MAXMB = float(os.environ.get("MAXMB", "60")); MAXSTR = int(os.environ.get("MAXSTR", "400"))
HERE = os.path.dirname(os.path.abspath(__file__))
EVAL = set(l.split()[0] for l in open(os.path.join(HERE, "..", "dane", "ocena_bn.txt")) if l.strip())
zf = os.environ.get("ZEBRANE")
TRENING = set(l.strip() for l in open(zf) if l.strip()) if zf and os.path.exists(zf) else set()
KOLEJNOSC = ["skan_rzeczywisty", "rozkladowka", "wzory", "dwie_kolumny", "ilustracje", "tabele", "literatura",
             "ksiazka", "artykul"]
MATH = set("∑∫√±×÷≤≥≈≠∞∂∇αβγδεθλμπρσφωΩΔΣΠ")


def cechy(content):
    """Cechy PDF z próbki stron; None, gdy plik nieczytelny."""
    try:
        pdf = pdfplumber.open(io.BytesIO(content))
    except Exception:
        return None
    with pdf:
        n = len(pdf.pages)
        if n == 0: return None
        idx = sorted(random.Random(n).sample(range(n), min(8, n)))
        zn = skan = dwu = poziom = ilu = tab = 0; mat = tot = 0; kroje = set()
        for i in idx:
            try:
                p = pdf.pages[i]; W, H = float(p.width), float(p.height)
                chars = p.chars; zn += len(chars) >= 400
                tot += len(chars); mat += sum(c["text"] in MATH for c in chars)
                kroje |= {c.get("fontname", "") for c in chars[:400]}
                if W > H * 1.2: poziom += 1
                big = [im for im in p.images if (im["x1"] - im["x0"]) * (im["bottom"] - im["top"]) >= 0.8 * W * H]
                if big: skan += 1
                small = [im for im in p.images if 0.02 * W * H <= (im["x1"] - im["x0"]) * (im["bottom"] - im["top"]) < 0.8 * W * H]
                if small or len(p.curves) > 40: ilu += 1
                hl = [l for l in p.lines if abs(l["y0"] - l["y1"]) < 1 and (l["x1"] - l["x0"]) > W * 0.2]
                if len(hl) >= 5 or len(p.rects) >= 12: tab += 1
                ws = p.extract_words()
                if len(ws) >= 150:
                    xs = [(w["x0"] + w["x1"]) / 2 / W for w in ws]
                    mid = sum(0.47 <= x <= 0.53 for x in xs); L = sum(x < 0.45 for x in xs); R = sum(x > 0.55 for x in xs)
                    # słowa przechodzące przez środek strony — w składzie dwułamowym prawie ich nie ma
                    cross = sum(w["x0"] / W < 0.49 and w["x1"] / W > 0.51 for w in ws)
                    if mid < 0.02 * len(ws) and cross < 0.01 * len(ws) and L > 0.3 * len(ws) and R > 0.3 * len(ws): dwu += 1
            except Exception:
                continue
        k = len(idx)
        kmat = any(re.search(r"CMMI|CMSY|Math|Symbol|STIX|Cambria Math", f or "", re.I) for f in kroje)
        return dict(stron=n, tekst=round(zn / k, 2), skan=round(skan / k, 2), dwie_kolumny=round(dwu / k, 2),
                    rozkladowka=round(poziom / k, 2), ilustracje=round(ilu / k, 2), tabele=round(tab / k, 2),
                    wzory=round(mat / max(1, tot), 4), kroje_mat=kmat)


def kategoria(c, zrodlo, rodzaj):
    """Kategoria główna (losowanie warstwowe) + wszystkie pasujące."""
    pas = []
    if c["skan"] >= 0.6: pas.append("skan_rzeczywisty")
    if c["rozkladowka"] >= 0.5: pas.append("rozkladowka")
    if c["wzory"] >= 0.003 or c["kroje_mat"]: pas.append("wzory")
    if c["dwie_kolumny"] >= 0.4: pas.append("dwie_kolumny")
    if c["ilustracje"] >= 0.3: pas.append("ilustracje")
    if c["tabele"] >= 0.25: pas.append("tabele")
    if zrodlo == "wl": pas.append("literatura")
    pas.append("ksiazka" if rodzaj == "books" or c["stron"] >= 40 else "artykul")
    return next(k for k in KOLEJNOSC if k in pas), pas


def jezyk(content):
    try:
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            t = " ".join((pdf.pages[i].extract_text() or "") for i in range(min(4, len(pdf.pages)))).lower()
    except Exception:
        return "?"
    if len(t) < 200: return "?"
    return "pl" if len(re.findall(r"[ąęłńśźżó]", t)) > 0.008 * len(t) else "en"


def wpis(zrodlo, ident, url, content, meta):
    c = cechy(content)
    if c is None or c["stron"] > MAXSTR: return None
    if zrodlo != "ia" and c["tekst"] < 0.6: return None          # wzorzec słów z warstwy tekstu — musi być
    if zrodlo == "ia" and c["skan"] < 0.6: return None            # z IA tylko prawdziwe skany
    kat, pas = kategoria(c, zrodlo, meta.get("rodzaj", ""))
    return dict(id=ident, zrodlo=zrodlo, url=url, sha1=hashlib.sha1(content).hexdigest(), mb=round(len(content) / 1e6, 1),
                jezyk=jezyk(content), kategoria=kat, kategorie=pas, cechy=c, **meta)


def bn(out):
    K.SHARD, K.NSH = SHARD, NSH; K.SKIP = EVAL | TRENING
    # przeglądanie OAI ≤ 40% czasu (harvest kończy się min(1800, 24·CZAS) s przed K.T_END), reszta na pobieranie
    cz = float(os.environ.get("CZAS", "80")); K.T_END = time.time() + 0.4 * 60 * cz + min(1800, 24 * cz)
    for kind, n_want, lo, hi in (("articles", N * 2 // 3, 4, 60), ("books", N - N * 2 // 3, 30, MAXSTR)):
        cands = K.harvest(kind, n_want * 8)
        cands.sort(key=lambda c: hashlib.md5(c["id"].encode()).hexdigest())
        made = 0; per_src = {}
        for c in cands:
            if made >= n_want or time.time() > T_END: break
            s = c["src"] or c["id"]
            if per_src.get(s, 0) >= 2: continue                    # różnorodność: ≤ 2 z czasopisma/wydawcy na przebieg
            url = next((u for u in c["urls"] if ".pdf" in u.lower()), c["urls"][0])
            r = K.get(url)
            if r is None or not r.content.startswith(b"%PDF") or len(r.content) > MAXMB * 1e6: continue
            w = wpis("bn", "BN-" + hashlib.md5(c["id"].encode()).hexdigest()[:10], url, r.content,
                     dict(oai=c["id"], rodzaj=kind, tytul=c["title"][:160], licencja=c["lic"][:120], wydawca=s[:80]))
            if not w or not lo <= w["cechy"]["stron"] <= hi: continue
            out.append(w); made += 1; per_src[s] = per_src.get(s, 0) + 1
            K.log(ZR, SHARD, made, w["kategoria"], w["cechy"]["stron"], "str.", w["tytul"][:60])


def wl(out):
    r = K.get("https://wolnelektury.pl/api/books/")
    if r is None: K.log("WL: brak listy"); return
    books = [b for b in r.json() if int(hashlib.md5(b["slug"].encode()).hexdigest(), 16) % NSH == SHARD]
    books.sort(key=lambda b: hashlib.md5(b["slug"].encode()).hexdigest())
    made = 0
    for b in books:
        if made >= N or time.time() > T_END: break
        d = K.get(f"https://wolnelektury.pl/api/books/{b['slug']}/")
        if d is None: continue
        d = d.json(); pdf, epub = d.get("pdf"), d.get("epub")
        if not pdf or not epub: continue
        p = K.get(pdf)
        if p is None or not p.content.startswith(b"%PDF") or len(p.content) > MAXMB * 1e6: continue
        w = wpis("wl", "WL-" + b["slug"][:60], pdf, p.content,
                 dict(wzorzec_epub=epub, rodzaj=(b.get("kind") or "").lower(), tytul=(b.get("title") or "")[:160],
                      autor=(b.get("author") or "")[:80], licencja="domena publiczna / CC BY-SA (Wolne Lektury)"))
        if not w or w["cechy"]["stron"] < 4: continue
        out.append(w); made += 1
        K.log(ZR, SHARD, made, w["kategoria"], w["cechy"]["stron"], "str.", w["tytul"][:60])


def ia(out):
    # 07.12 (przebieg 2): sortowanie po identyfikatorze dawało skupiska jednego tytułu (4× „Abraham Lincoln”), a znacznik
    # języka IA bywa błędny (angielskie czasopismo, białoruski, łacina) → strony wyników w losowej (stałej) kolejności,
    # tytuł raz, język mierzony na tekście (jezyk() == "pl")
    pages = sorted(range(1, 200), key=lambda p: hashlib.md5(f"ia{p}".encode()).hexdigest())[SHARD::NSH]
    made = 0; tytuly = set()
    for page in pages:
        if made >= N or time.time() > T_END: break
        q = "language:(pol OR polish) AND mediatype:texts AND date:[1800 TO 1940]"
        r = K.get("https://archive.org/advancedsearch.php", params={"q": q, "fl[]": ["identifier", "title"], "rows": 50,
                                                                    "page": page, "output": "json", "sort[]": "identifier asc"})
        if r is None: continue
        docs = r.json().get("response", {}).get("docs", [])
        if not docs: continue
        for dct in docs:
            if made >= N or time.time() > T_END: break
            ident = dct["identifier"]
            tk = re.sub(r"\W+", " ", (dct.get("title") or ident).lower())[:24]
            if tk in tytuly: continue
            m = K.get(f"https://archive.org/metadata/{ident}")
            if m is None: continue
            fs = [f for f in m.json().get("files", []) if f.get("format") == "Text PDF" and float(f.get("size", 0) or 0) <= MAXMB * 1e6]
            if not fs: continue
            url = f"https://archive.org/download/{ident}/{fs[0]['name']}"
            p = K.get(url)
            if p is None or not p.content.startswith(b"%PDF"): continue
            w = wpis("ia", "IA-" + ident[:60], url, p.content, dict(rodzaj="books", tytul=(dct.get("title") or "")[:160],
                     licencja="Internet Archive — domena publiczna (wydanie 1800–1940)"))
            if not w or w["cechy"]["stron"] < 8 or w["jezyk"] != "pl": continue
            out.append(w); made += 1; tytuly.add(tk)
            K.log(ZR, SHARD, made, w["kategoria"], w["cechy"]["stron"], "str.", w["tytul"][:60])


if __name__ == "__main__":
    out = []
    try:
        {"bn": bn, "wl": wl, "ia": ia}[ZR](out)
    finally:
        with open(sys.argv[1], "w") as f:
            for w in out: f.write(json.dumps(w, ensure_ascii=False) + "\n")
        K.log("zapisano", len(out), "→", sys.argv[1])
