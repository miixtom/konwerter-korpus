#!/usr/bin/env python3
"""Korpus K5 — WSPÓŁCZESNE publikacje z dokładnym wzorcem (PDF „cyfrowe od urodzenia”).

Źródło: Biblioteka Nauki (ICM UW, otwarty dostęp), OAI-PMH: książki i artykuły. Z każdego PDF z warstwą tekstu:
  - wybrane strony (warstwowo: początek / środek-para / koniec) → dokumenty po 1–2 kolejne strony,
  - wzorzec z warstwy tekstu (PyMuPDF): tekst główny w kolejności czytania (kolumny), bez żywej paginy i numerów
    stron; przypisy osobno (mniejsza czcionka u dołu); tabele (find_tables) jako komórki,
  - SKAN: render 200–400 dpi + losowe zniszczenie (przekos, rozmycie, szum, JPEG, wyblaknięcie, cień grzbietu,
    nierówne światło, przebitka) → PDF ze stroną-obrazem; plus digital.pdf (oryginalne strony wektorowe).
Wynik: k5/docs/<ID>/{<ID>.pdf, digital.pdf, gt.txt, meta.json}. Zmienne: SHARD, NSHARD, N (PDF-ów), CZAS (min), ZRODLO.
"""
import os, re, io, sys, json, time, random, hashlib, subprocess, xml.etree.ElementTree as ET
try:
    import requests
except ImportError:
    requests = None
import numpy as np
from PIL import Image, ImageFilter
try:
    import fitz  # PyMuPDF (CI); lokalnie k5_lokalne.py używa tylko degrade/pick
except ImportError:
    fitz = None

import licencje, rozlacznosc

UA = {"User-Agent": "open-access-corpus/1.0"}
S = requests.Session() if requests else None
if S: S.headers.update(UA)
OUT = os.environ.get("OUT", "k5"); T_END = time.time() + 60 * float(os.environ.get("CZAS", "90"))
SHARD = int(os.environ.get("SHARD", "0")); NSH = int(os.environ.get("NSHARD", "1")); NPDF = int(os.environ.get("N", "60"))
ZR = os.environ.get("ZRODLO", "books,articles").split(",")
R = random.Random(5150 + SHARD + 1000 * int(os.environ.get("RUNDA", "0")))
SKIP = set(open(os.environ["POMIN"]).read().split()) if os.environ.get("POMIN") and os.path.exists(os.environ["POMIN"]) else set()
FROM = os.environ.get("OD", "")
LOG = None


def log(*a):
    print(*a, flush=True)
    if LOG: LOG.write(" ".join(map(str, a)) + "\n"); LOG.flush()


def get(url, **kw):
    for a in range(4):
        try:
            r = S.get(url, timeout=120, **kw)
            if r.status_code == 200: return r
            if r.status_code in (429, 503): time.sleep(10 * (a + 1)); continue
            log("HTTP", r.status_code, url[:120]); return None
        except Exception as e:
            log("wyjątek", str(e)[:100], url[:100]); time.sleep(5 * (a + 1))
    return None


HARVEST_INFO = []
# Dane treningowe: tylko licencje z licencje.py (domyślnie odrzuca). False ustawia wyłącznie pula.py — zestaw OCENY, nigdy trening.
FILTR_LICENCJI = True
ODRZUCONE_LICENCJE = {}   # powód → rekordów
HARVEST_SKIP = {}   # rodzaj → rekordów pominiętych przy przeglądaniu (wydawca zestawu oceny)


def make_token(prefix, starting_id):
    """token wznowienia OAI Biblioteki Nauki (JWT bez podpisu) zaczynający listę od identyfikatora starting_id"""
    import base64
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d, separators=(",", ":")).encode()).decode().rstrip("=")
    return enc({"typ": "JWT", "alg": "none"}) + "." + enc({"metadataPrefix": prefix, "startingId": int(starting_id)}) + "."


def harvest(kind, want, skip_pub=frozenset()):
    """OAI-PMH ListRecords → [(id, tytuł, język, licencja, [url pdf], źródło)]"""
    base = f"https://bibliotekanauki.pl/api/oai/{kind}"
    out = []; tok = None; shown = 0; pages = 0
    prefix = None
    r = get(base, params={"verb": "ListMetadataFormats"})
    if r is not None:
        fm = re.findall(r"<metadataPrefix>([^<]+)</metadataPrefix>", r.text); log(kind, "formaty:", fm)
        prefix = "oai_openaire" if "oai_openaire" in fm else ("oai_dc" if "oai_dc" in fm else (fm[0] if fm else None))
    if not prefix: return out
    # 08.12 (r18: 0 nowych dokumentów — okno ~15 min czytało zawsze początek listy, zebrany w r1–r17; `from` bezużyteczne,
    # wszystkie rekordy mają jeden datestamp): OAI_START=losowy — każdy przebieg zaczyna w innym miejscu listy przez token
    # wznowienia ze `startingId` (Biblioteka Nauki: niepodpisany JWT; nieudokumentowane → pusta odpowiedź/błąd = zwykły
    # start i wpis START w dzienniku i w HARVEST_INFO dla strażnika Z3). Własne okno przebiegu → filtr SHARD zbędny.
    own = os.environ.get("OAI_START") == "losowy"
    info = {"kind": kind, "start": "poczatek", "startingId": None, "proby": 0}
    if own:
        hi = int(os.environ.get("OAI_MAXID", "30000000"))
        rs = random.Random(hashlib.md5(f"{os.environ.get('RUNDA', '0')}/{SHARD}/{kind}".encode()).hexdigest())
        for k in range(6):
            sid = rs.randrange(0, hi); info["proby"] = k + 1
            t = make_token(prefix, sid)
            r = get(base, params={"verb": "ListIdentifiers", "resumptionToken": t})
            if r is not None and b"<header" in r.content and b"<error" not in r.content:
                tok = t; info.update(start="losowy", startingId=sid); break
            hi = max(100000, hi // 2)
        log(kind, "START OAI:", info)
        if tok is None: own = False
    HARVEST_INFO.append(info)
    while len(out) < want and time.time() < T_END - min(1800, 24 * float(os.environ.get("CZAS", "90"))) and pages < 400:
        p = {"verb": "ListRecords", "resumptionToken": tok} if tok else dict({"verb": "ListRecords", "metadataPrefix": prefix}, **({"from": FROM} if FROM else {}))
        r = get(base, params=p); pages += 1
        if r is None: break
        try: root = ET.fromstring(r.content)
        except Exception as e: log("XML", e); break
        for rec in root.iter():
            if not rec.tag.endswith("}record"): continue
            if shown < 2: log("REKORD", ET.tostring(rec, encoding="unicode")[:2500]); shown += 1
            ident = next((e.text for e in rec.iter() if e.tag.endswith("}identifier") and e.text and "oai:" in e.text), None)
            if not ident or ident in SKIP or (not own and int(hashlib.md5(ident.encode()).hexdigest(), 16) % NSH != SHARD): continue
            # 09.12 (r19: 0 książek w 20/20 przebiegach — ~50% okna to wydawca zestawu oceny, okno 90 kandydatów kończyło się na
            # pominięciach): wydawca z rekordu (dc:publisher) odsiewany tutaj, okno liczy tylko dopuszczalnych
            pub = next((e.text.strip().lower() for e in rec.iter() if e.tag.endswith("}publisher") and e.text), "")
            if pub and pub in skip_pub: HARVEST_SKIP[kind] = HARVEST_SKIP.get(kind, 0) + 1; continue
            title = next((e.text for e in rec.iter() if e.tag.endswith("}title") and e.text), "")
            langs = [e.text.strip().lower() for e in rec.iter() if e.tag.endswith("}language") and e.text]
            lic = " ".join((e.attrib.get("uri", "") + " " + (e.text or "")) for e in rec.iter()
                           if e.tag.endswith("}licenseCondition") or e.tag.endswith("}rights"))
            aut = [e.text.strip() for e in rec.iter() if e.tag.endswith(("}creatorName", "}creator")) and e.text and e.text.strip()]
            if FILTR_LICENCJI:
                kod, powod = licencje.ocen(lic)
                if kod == "CC-BY" and not aut: kod, powod = None, "CC BY bez autora"
                if kod is None: ODRZUCONE_LICENCJE[powod] = ODRZUCONE_LICENCJE.get(powod, 0) + 1; continue
            urls = []
            for e in rec.iter():
                for v in [e.text or ""] + list(e.attrib.values()):
                    v = v.strip()
                    if v.startswith("http") and (e.tag.endswith("}file") or ".pdf" in v.lower() or "/files/" in v or "download" in v.lower()):
                        urls.append(v)
            src = next((e.text for e in rec.iter() if (e.tag.endswith("}source") or e.tag.endswith("}citationTitle")) and e.text), "")
            if urls: out.append(dict(id=ident, title=title.strip()[:200], lang=langs, lic=lic.strip(), aut=aut[:50], urls=list(dict.fromkeys(urls)), src=(src or "")[:120], kind=kind, pub=pub))
        t = root.find(".//{http://www.openarchives.org/OAI/2.0/}resumptionToken")
        tok = t.text if t is not None and t.text else None
        if not tok: break
    info["pominieto_wydawca_oceny"] = HARVEST_SKIP.get(kind, 0); info["kandydatow"] = len(out)
    if FILTR_LICENCJI: info["odrzucone_licencje"] = dict(ODRZUCONE_LICENCJE); log(kind, "odrzucone licencje:", ODRZUCONE_LICENCJE)
    log(kind, "rekordów z plikami:", len(out), "stron OAI:", pages, "| pominięte (wydawca oceny):", HARVEST_SKIP.get(kind, 0))
    return out


# ---------------- wzorzec z warstwy tekstu ----------------
def page_gt(pg):
    d = pg.get_text("dict"); H = pg.rect.height; W = pg.rect.width
    lines = []
    for b in d["blocks"]:
        if b.get("type") != 0: continue
        for l in b["lines"]:
            sp = [s for s in l["spans"] if s["text"].strip()]
            if not sp: continue
            txt = "".join(s["text"] for s in l["spans"]).strip()
            size = max(s["size"] for s in sp); x0, y0, x1, y1 = l["bbox"]
            if abs(l.get("dir", (1, 0))[1]) > 0.2: continue          # tekst obrócony (marginesy, pionowe napisy)
            lines.append(dict(t=txt, s=size, x0=x0, y0=y0, x1=x1, y1=y1, n=len(txt), blk=id(b)))
    if not lines: return None
    from collections import Counter
    c = Counter(); [c.update({round(l["s"], 1): l["n"]}) for l in lines]
    body = c.most_common(1)[0][0]
    main, fns = [], []
    for l in lines:
        short = l["n"] <= 90
        if (l["y1"] < 0.075 * H or l["y0"] > 0.935 * H) and short: continue   # żywa pagina, numer strony
        if re.fullmatch(r"\d{1,4}", l["t"]): continue
        if l["y0"] > 0.55 * H and l["s"] < 0.9 * body: fns.append(l); continue
        main.append(l)
    # kolejność czytania: kolumny (luka w rzutach poziomych środków wierszy)
    xs = sorted((l["x0"] + l["x1"]) / 2 for l in main if l["n"] > 25)
    split = None
    if len(xs) > 12:
        left = [x for x in xs if x < W / 2]; right = [x for x in xs if x >= W / 2]
        if len(left) > 4 and len(right) > 4 and all(not (l["x0"] < W / 2 - 10 and l["x1"] > W / 2 + 10) for l in main if l["n"] > 25):
            split = W / 2
    def key(l):
        col = 0 if split is None or (l["x0"] + l["x1"]) / 2 < split or (l["x0"] < split - 10 and l["x1"] > split + 10) else 1
        full = split is not None and l["x0"] < split - 10 and l["x1"] > split + 10
        return (0 if full and l["y0"] < 0.3 * H else (2 if full else 1), col, l["y0"], l["x0"])
    main.sort(key=key)
    paras = []; prev = None
    for l in main:
        if prev and (l["y0"] - prev["y1"] > 0.8 * prev["s"] or l["y0"] < prev["y0"] - 2 or abs(l["s"] - prev["s"]) > 1.0):
            paras.append("\n")
        paras.append(l["t"]); prev = l
    txt = re.sub(r"-\n(?=\w)", "", "\n".join(paras)); txt = re.sub(r"\n\n\n+", "\n\n", txt)
    tabs = []
    try:
        for t in pg.find_tables().tables:
            rows = [[(c or "").replace("\n", " ").strip() for c in r] for r in t.extract()]
            if len(rows) >= 2 and max(len(r) for r in rows) >= 2: tabs.append(rows)
    except Exception: pass
    return dict(text=txt.strip(), fns=[l["t"] for l in sorted(fns, key=lambda l: l["y0"])], tabs=tabs, cols=2 if split else 1,
                imgs=len(pg.get_images()), chars=sum(l["n"] for l in lines))


# ---------------- zniszczenie skanu ----------------
def degrade(img, rr):
    p = {}
    a = np.asarray(img.convert("L") if rr.random() < 0.6 else img.convert("RGB")).astype(np.float32)
    h, w = a.shape[:2]
    if rr.random() < 0.5:                                   # wyblaknięcie / słaby kontrast
        lo = rr.uniform(0, 90); hi = rr.uniform(225, 255); a = lo + a * (hi - lo) / 255; p["kontrast"] = (round(lo), round(hi))
    if rr.random() < 0.5:                                   # nierówne światło
        g = np.linspace(rr.uniform(-35, 0), rr.uniform(0, 20), w)[None, :]; a = a + (g if a.ndim == 2 else g[..., None]); p["swiatlo"] = 1
    if rr.random() < 0.3:                                   # cień grzbietu
        sw = int(w * rr.uniform(0.03, 0.12)); side = rr.random() < 0.5
        prof = np.linspace(rr.uniform(60, 140), 0, sw)
        sh = np.zeros(w); sh[:sw] = prof
        if side: sh = sh[::-1]
        a = a - (sh[None, :] if a.ndim == 2 else sh[None, :, None]); p["grzbiet"] = sw
    if rr.random() < 0.25:                                  # przebitka (lustro strony, słabo)
        m = a[:, ::-1] if a.ndim == 2 else a[:, ::-1, :]
        k = rr.uniform(0.04, 0.12); a = a - k * (255 - m); p["przebitka"] = round(k, 2)
    a = np.clip(a + np.random.default_rng(rr.randrange(1 << 30)).normal(0, rr.uniform(1, 9), a.shape), 0, 255)
    im = Image.fromarray(a.astype(np.uint8))
    if rr.random() < 0.6:
        r = rr.uniform(0.2, 1.1); im = im.filter(ImageFilter.GaussianBlur(r)); p["rozmycie"] = round(r, 2)
    ang = rr.uniform(-1.4, 1.4); im = im.rotate(ang, resample=Image.BICUBIC, expand=False, fillcolor=255 if im.mode == "L" else (255, 255, 255)); p["kat"] = round(ang, 2)
    q = rr.randint(35, 85); b = io.BytesIO(); im.save(b, "JPEG", quality=q); p["jpeg"] = q
    return Image.open(io.BytesIO(b.getvalue())), p


def make_doc(src_doc, pnums, ID, meta0, rr):
    D = f"{OUT}/docs/{ID}"; os.makedirs(D, exist_ok=True)
    gts = []; fns = []; tabs = []; params = []; pages_img = []
    dpi = rr.choice([200, 240, 300, 300, 300, 400])
    for n in pnums:
        pg = src_doc[n]; g = page_gt(pg)
        if not g: return None
        gts.append(g["text"]); fns += g["fns"]; tabs.append(g["tabs"])
        pix = pg.get_pixmap(dpi=dpi); im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        dim, pp = degrade(im, rr); params.append(pp); pages_img.append(dim)
    w_pt, h_pt = src_doc[pnums[0]].rect.width, src_doc[pnums[0]].rect.height
    pages_img[0].save(f"{D}/{ID}.pdf", "PDF", resolution=dpi, save_all=True, append_images=pages_img[1:])
    dg = fitz.open(); [dg.insert_pdf(src_doc, from_page=n, to_page=n) for n in pnums]; dg.save(f"{D}/digital.pdf", garbage=3, deflate=True)
    open(f"{D}/gt.txt", "w", encoding="utf-8").write("\n\n".join(gts))
    meta = dict(meta0, id=ID, strony=len(pnums), strony_zrodla=[n + 1 for n in pnums], dpi=dpi, zniszczenie=params,
                przypisy=len(fns), przypisy_txt=fns, tabele=sum(len(t) for t in tabs), tabele_kom=tabs, podzial="strojenie" if rr.random() < 1 - float(os.environ.get("TEST_FRAC", "0.33")) else "kontrola")
    json.dump(meta, open(f"{D}/meta.json", "w", encoding="utf-8"), ensure_ascii=False)
    return meta


def pick(n_pages, rr, text_ok):
    """warstwowo: 1 strona z początku (≤15%), para kolejnych ze środka, 1 z końca (≥85%) — tylko strony z tekstem"""
    ok = [i for i in range(n_pages) if text_ok(i)]
    if len(ok) < 3: return []
    front = [i for i in ok if i < max(2, 0.15 * n_pages)]; back = [i for i in ok if i >= 0.85 * n_pages]
    mid = [i for i in ok if i not in front and i not in back and i + 1 in ok]
    sel = []
    if front: sel.append(("a", [rr.choice(front)]))
    if mid: m = rr.choice(mid); sel.append(("b", [m, m + 1]))
    if back and n_pages >= 8: sel.append(("c", [rr.choice(back)]))
    return sel


def main():
    global LOG
    os.makedirs(f"{OUT}/docs", exist_ok=True); LOG = open(f"{OUT}/log_{SHARD}.txt", "a")
    cands = []; ocena = rozlacznosc.ocena(); rej = licencje.Rejestr(f"{OUT}/zrodla.jsonl")
    JZ = os.environ.get("JEZYK", "")
    for kind in ZR: cands += harvest(kind, NPDF * (12 if JZ == "en" else 6))
    if JZ:                              # język z metadanych (gdy jest) — wstępne sito przed pobraniem PDF
        kod = {"pl": ("pl", "pol"), "en": ("en", "eng")}[JZ[:2]]
        cands = [c for c in cands if not c["lang"] or any(l.startswith(kod) for l in c["lang"])]
    n0 = len(cands); cands = [c for c in cands if not rozlacznosc.kolizja(dict(id=c["id"], adres=c["id"], tytul=c["title"]), ocena)]   # W6
    log("pominięte (zestaw oceny):", n0 - len(cands))
    R.shuffle(cands)
    seen_src = {}; made = 0; k = 0
    for c in cands:
        if made >= NPDF or time.time() > T_END: break
        s = c["src"] or c["id"]
        if seen_src.get(s, 0) >= 2: continue
        url = next((u for u in c["urls"] if ".pdf" in u.lower()), c["urls"][0])
        r = get(url)
        if r is None or not r.content.startswith(b"%PDF") or len(r.content) > 60_000_000:
            log("pomijam (nie PDF)", url[:100]); continue
        try: doc = fitz.open(stream=r.content, filetype="pdf")
        except Exception: continue
        if doc.page_count < 3: continue
        chars = [len(doc[i].get_text("text").strip()) for i in range(doc.page_count)]
        if sum(1 for x in chars if x >= 600) < 0.6 * doc.page_count: log("pomijam (skan/mało tekstu)", c["title"][:60]); continue
        t = " ".join(doc[i].get_text("text") for i in range(min(6, doc.page_count))).lower()   # język z treści (metadane bywają mylne)
        lang = "pl" if len(re.findall(r"[ąęłńśźżó]", t)) > 0.008 * max(1, len(t)) else "en"
        if JZ and lang != JZ[:2]: log("pomijam (język)", lang, c["title"][:50]); continue
        seen_src[s] = seen_src.get(s, 0) + 1; k += 1
        rr = random.Random(hash(c["id"]) & 0xffffff)
        sel = pick(doc.page_count, rr, lambda i: chars[i] >= 400)
        meta0 = dict(jezyk=lang, rodzaj=c["kind"], zrodlo=url, tytul=c["title"], licencja=c["lic"], autor="; ".join(c["aut"]), oai=c["id"], **licencje.sumy(r.content), stron_pdf=doc.page_count,
                     wydawca=c["src"], producent=(doc.metadata or {}).get("producer", ""))
        if rozlacznosc.kolizja(dict(id=c["id"], adres=url, **licencje.sumy(r.content)), ocena): log("pomijam (W6: plik z zestawu oceny)", c["id"]); continue
        if not rej.dodaj(url, c["lic"], c["aut"], c["title"], r.content, id=c["id"], dok=f"N{'k' if c['kind'] == 'books' else 'a'}{os.environ.get('RUNDA', '0')}{SHARD}{k:03d}_{lang}"):
            log("pomijam (rejestr licencji)", dict(rej.odrzucone)); continue
        got = 0
        for suf, pn in sel:
            ID = f"N{'k' if c['kind'] == 'books' else 'a'}{os.environ.get('RUNDA', '0')}{SHARD}{k:03d}_{lang}{suf}"
            try:
                if make_doc(doc, pn, ID, meta0, rr): got += 1
            except Exception as e: log("BŁĄD dok", ID, e)
        if got: made += 1; log(made, c["kind"], lang, doc.page_count, "str.", c["title"][:70], "→", got, "dok.")
    log("gotowe PDF:", made, "| licencje:", dict(rej.przyjete), "odrzucone:", dict(rej.odrzucone))


if __name__ == "__main__":
    main()
