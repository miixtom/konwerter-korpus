#!/usr/bin/env python3
"""G2b (KonwerterPDF PLAN-przelom.md): kandydaci na pary PDF + EPUB tej samej książki z otwartych źródeł — METADANE,
bez plików (pliki pobiera zbior_p.py w zadaniu treningu albo oceny).
  ZRODLA=wl,oapen,loc N_WL=.. N_OAPEN=.. N_LOC=.. CZAS=<min> python3 zbierz.py <wyjście.jsonl> [raport.md]
Źródła:
  wl    — Wolne Lektury (polskie; PDF i EPUB składane z tego samego źródła — najdokładniejsze pary; domena publiczna
          albo CC BY-SA),
  oapen — OAPEN Library (DSpace REST; książki naukowe CC, głównie angielskie, część polskich),
  loc   — Biblioteka Kongresu, kolekcja „open access books” (loc.gov JSON API; PDF i/lub EPUB).
Zasady (strażnik na końcu raportu):
  - licencja na liście dozwolonych (domena publiczna, CC0, CC BY, BY-SA, BY-NC, BY-NC-SA); ND i nieznana → odrzut,
  - rozłączność: bez książek puli akceptacyjnej A2 (dane/pula.jsonl) i zestawu oceny BN,
  - rola stała (md5 ID): co piąta para „ocena” (miarka struktury, nigdy w treningu), reszta „trening”,
  - kultura sieciowa: ≤ 1 zapytanie/s do jednego serwisu (OAPEN zgłaszał przeciążenie przez boty), ponowienia z odstępem.
Wpis: {"id","zrodlo","jezyk","licencja","pdf","epub","tytul","rola","rodzaj"}."""
import os, sys, re, json, time, hashlib, collections
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
ZRODLA = os.environ.get("ZRODLA", "wl,oapen,loc").split(",")
LIM = {z: int(os.environ.get(f"N_{z.upper()}", "100000")) for z in ("wl", "oapen", "loc", "pressbooks", "se", "gutenberg")}
LIM["oapen"] = LIM["oapen"]
T_END = time.time() + 60 * float(os.environ.get("CZAS", "60"))
S = requests.Session()
S.headers["User-Agent"] = "konwerter-korpus/1.0 (research corpus of open-access PDF+EPUB pairs; github.com/miixtom/konwerter-korpus)"
LOG = []
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

_last = collections.defaultdict(float)
def get(url, host_gap=1.0, **kw):
    host = re.sub(r"^https?://([^/]+).*", r"\1", url)
    for a in range(4):
        w = _last[host] + host_gap - time.time()
        if w > 0: time.sleep(w)
        _last[host] = time.time()
        try:
            r = S.get(url, timeout=90, **kw)
            if r.status_code == 200: return r
            if r.status_code in (429, 500, 502, 503, 504): time.sleep(15 * (a + 1)); continue
            log("HTTP", r.status_code, url[:140], "|", re.sub(r"\s+", " ", r.text[:160])); return None
        except Exception as e:
            log("wyjątek", type(e).__name__, str(e)[:100], url[:120]); time.sleep(10 * (a + 1))
    return None

# ---- licencje
LIC_OK = {"pd", "cc0", "cc-by", "cc-by-sa", "cc-by-nc", "cc-by-nc-sa"}
def licencja(txt):
    """Rozpoznaj licencję z dowolnego tekstu metadanych → kod albo None."""
    t = (txt or "").lower()
    if re.search(r"publicdomain/(mark|zero)|public domain|domena publiczna|no known copyright", t):
        return "cc0" if "zero" in t else "pd"
    m = re.search(r"creativecommons\.org/licenses/([a-z-]+)", t)
    if m: return "cc-" + m.group(1).strip("-")
    m = re.search(r"\bcc[ -]?(by(?:[ -](?:nc|sa|nd)){0,2})\b", t)
    if m: return "cc-" + re.sub(r"[ ]", "-", m.group(1))
    if "attribution" in t and "creative commons" in t:
        return "cc-by" + ("-nc" if "noncommercial" in t.replace("-", "") else "") + ("-nd" if "noderiv" in t.replace(" ", "") else "") + \
               ("-sa" if "sharealike" in t.replace(" ", "").replace("-", "") else "")
    return None

def rola(ID):
    return "ocena" if int(hashlib.md5(ID.encode()).hexdigest(), 16) % 5 == 0 else "trening"

# ---- wykluczenia: pula A2 (zestaw akceptacyjny) i ocena BN
WYKL = set()
pf = os.path.join(ROOT, "dane", "pula.jsonl")
if os.path.exists(pf):
    for l in open(pf):
        if l.strip():
            d = json.loads(l); WYKL.add(d["id"]); WYKL.add(d.get("url", "")); WYKL.add(d.get("wzorzec_epub", ""))
ef = os.path.join(ROOT, "dane", "ocena_bn.txt")
if os.path.exists(ef): WYKL |= {l.split()[0] for l in open(ef) if l.strip()}
WYKL.discard("")

out = []; odrz = collections.Counter(); seen = set()
def dodaj(w):
    if w["id"] in seen: return False
    if w["id"] in WYKL or w["pdf"] in WYKL or w["epub"] in WYKL: odrz["pula/ocena"] += 1; return False
    if w["licencja"] not in LIC_OK: odrz[f"licencja {w['licencja']}"] += 1; return False
    seen.add(w["id"]); w["rola"] = rola(w["id"]); out.append(w); return True


def wl():
    r = get("https://wolnelektury.pl/api/books/")
    if r is None: log("WL: brak listy"); return
    books = r.json(); log("WL: książek w katalogu", len(books))
    # kolejność stała (md5), bez zbiorów-rodziców bez własnego tekstu nie da się odróżnić po liście — sprawdza zbior_p.py
    books.sort(key=lambda b: hashlib.md5(b["slug"].encode()).hexdigest())
    n = 0
    for b in books:
        if n >= LIM["wl"]: break
        s = b["slug"]
        w = dict(id="WL-" + s[:60], zrodlo="wl", jezyk="pl", licencja="cc-by-sa",   # domena publiczna albo CC BY-SA — warunek ostrzejszy
                 pdf=f"https://wolnelektury.pl/media/book/pdf/{s}.pdf", epub=f"https://wolnelektury.pl/media/book/epub/{s}.epub",
                 tytul=(b.get("title") or "")[:160], rodzaj=(b.get("kind") or "").lower())
        n += dodaj(w)
    log("WL: kandydatów", n)


def oapen_sonda():
    """17.12 p1: /rest/search → 403 z runnera GitHub. Które adresy OAPEN odpowiadają (kod, typ, początek treści)?"""
    for u in ("https://library.oapen.org/rest/search?query=language:pol&limit=1",
              "https://library.oapen.org/rest/items?limit=1&expand=metadata,bitstreams",
              "https://library.oapen.org/oai/request?verb=Identify",
              "https://library.oapen.org/oai/request?verb=ListRecords&metadataPrefix=oai_dc&set=col_20.500.12657_6",
              "https://library.oapen.org/discover?query=language:pol",
              "https://www.oapen.org/", "https://directory.doabooks.org/rest/search?query=language:pol&limit=1",
              "https://directory.doabooks.org/oai/request?verb=Identify"):
        try:
            r = S.get(u, timeout=60, headers={"Accept": "application/json"} if "/rest/" in u else {})
            log("OAPEN sonda", r.status_code, r.headers.get("content-type", "")[:40], r.headers.get("server", "")[:20], u[8:90], "|", re.sub(r"\s+", " ", r.text[:100]))
        except Exception as e: log("OAPEN sonda wyjątek", type(e).__name__, u[8:90])
        time.sleep(2)


def oapen():
    """DSpace REST: /rest/search z expand=metadata,bitstreams; para = bitstream PDF i EPUB w pakiecie ORIGINAL."""
    n = 0; per_lang = collections.Counter()
    for q in ("language:pol", "language:Polish", "*"):
        off = 0
        while n < LIM["oapen"] and time.time() < T_END:
            r = get("https://library.oapen.org/rest/search", params={"query": q, "expand": "metadata,bitstreams", "limit": 100, "offset": off},
                    headers={"Accept": "application/json"}, host_gap=1.5)
            if r is None:
                log("OAPEN: brak odpowiedzi", q, off)
                if not getattr(oapen, "sonda", False): oapen.sonda = True; oapen_sonda()
                break
            try: items = r.json()
            except Exception: log("OAPEN: nie JSON", r.text[:120]); break
            if isinstance(items, dict): items = items.get("items") or items.get("results") or []
            if not items: break
            for it in items:
                md = {}
                for m in it.get("metadata") or []: md.setdefault(m.get("key"), []).append(m.get("value") or "")
                bits = [b for b in it.get("bitstreams") or [] if (b.get("bundleName") or "ORIGINAL") == "ORIGINAL"]
                def link(b): return "https://library.oapen.org" + (b.get("retrieveLink") or f"/rest/bitstreams/{b.get('uuid')}/retrieve")
                pdf = next((link(b) for b in bits if "pdf" in ((b.get("mimeType") or "") + (b.get("format") or "") + (b.get("name") or "")).lower()), None)
                epub = next((link(b) for b in bits if "epub" in ((b.get("mimeType") or "") + (b.get("format") or "") + (b.get("name") or "")).lower()), None)
                if not pdf or not epub: odrz["oapen bez pary"] += 1; continue
                lang = " ".join(md.get("dc.language", [])).lower()
                jez = "pl" if re.search(r"\bpol", lang) else "en" if re.search(r"\beng", lang) else (lang[:12] or "?")
                lic = licencja(" ".join(v for k, vs in md.items() if k and ("rights" in k or "license" in k) for v in vs))
                h = it.get("handle") or it.get("uuid")
                w = dict(id="OA-" + re.sub(r"\W", "-", str(h))[-40:], zrodlo="oapen", jezyk=jez, licencja=lic, pdf=pdf, epub=epub,
                         tytul=(it.get("name") or "")[:160], rodzaj="ksiazka")
                if dodaj(w): n += 1; per_lang[jez] += 1
            off += 100
            if q != "*" and off > 3000: break
        if q != "*" and per_lang.get("pl", 0) == 0: log("OAPEN: zapytanie", q, "bez polskich wyników")
    log("OAPEN: kandydatów", n, dict(per_lang))


# ---- 17.12 p5: OAI-PMH (REST /rest/* i /discover zwracają 403 dla runnerów; /oai/request odpowiada 200)
import xml.etree.ElementTree as ET
OAI_NS = "{http://www.openarchives.org/OAI/2.0/}"
def _xoai_pola(rec):
    """Płaskie pola rekordu xoai DSpace: [(ścieżka nazw elementów, nazwa pola, wartość)]."""
    out = []
    def rek(el, path):
        for ch in el:
            tag = ch.tag.split("}")[-1]
            if tag == "element": rek(ch, path + [ch.get("name") or ""])
            elif tag == "field": out.append((path, ch.get("name") or "", (ch.text or "").strip()))
            else: rek(ch, path)
    rek(rec, []); return out

def _bitstreamy(rec):
    """Bitstreamy z pakietu ORIGINAL: [{name, format, url}]."""
    bs = []
    for el in rec.iter():
        if el.tag.split("}")[-1] == "element" and el.get("name") == "bundle":
            nazwa = next((f.text for f in el if f.tag.endswith("field") and f.get("name") == "name"), "")
            if (nazwa or "ORIGINAL").upper() != "ORIGINAL": continue
            for b in el.iter():
                if b.tag.split("}")[-1] == "element" and b.get("name") == "bitstream":
                    d = {f.get("name"): (f.text or "").strip() for f in b if f.tag.endswith("field")}
                    bs.append(d)
    return bs

def oai(nazwa, baza, prefiks_id, host_gap=1.5, zestaw=None):
    """ListRecords metadataPrefix=xoai z resumptionToken; para = PDF i EPUB w ORIGINAL; język en/pl (inne odrzucone)."""
    n = 0; per_lang = collections.Counter(); bez = collections.Counter()
    r = get(baza + "?verb=ListMetadataFormats", host_gap=host_gap)
    if r is not None: log(nazwa, "formaty OAI:", ",".join(re.findall(r"<metadataPrefix>([^<]+)<", r.text)))
    params = {"verb": "ListRecords", "metadataPrefix": "xoai"}
    if zestaw: params["set"] = zestaw
    strony = 0; proba = []
    while n < LIM.get(nazwa, 100000) and time.time() < T_END:
        r = get(baza, params=params, host_gap=host_gap)
        if r is None: log(nazwa, "OAI: brak odpowiedzi po", strony, "stronach"); break
        strony += 1
        try: root = ET.fromstring(r.content)
        except Exception as e: log(nazwa, "OAI: zły XML", str(e)[:80], r.text[:120]); break
        err = root.find(f"{OAI_NS}error")
        if err is not None: log(nazwa, "OAI błąd", err.get("code"), (err.text or "")[:100]); break
        for rec in root.iter(f"{OAI_NS}record"):
            hdr = rec.find(f"{OAI_NS}header")
            if hdr is None or hdr.get("status") == "deleted": continue
            ident = (hdr.findtext(f"{OAI_NS}identifier") or "").split(":")[-1]
            md = rec.find(f"{OAI_NS}metadata")
            if md is None: continue
            pola = _xoai_pola(md); bits = _bitstreamy(md)
            def jest(b, typ): return typ in ((b.get("format") or "") + " " + (b.get("name") or "")).lower()
            pdf = next((b.get("url") for b in bits if jest(b, "pdf") and b.get("url")), None)
            epub = next((b.get("url") for b in bits if jest(b, "epub") and b.get("url")), None)
            if not pdf or not epub: bez["bez pary"] += 1; continue
            lang = " ".join(v for p, f, v in pola if "language" in p).lower()
            jez = "pl" if re.search(r"\bpo[lr]", lang) else "en" if re.search(r"\ben", lang) else (lang[:12] or "?")
            if jez not in ("en", "pl"): bez[f"język {jez[:8]}"] += 1; continue
            lic = licencja(" ".join(v for p, f, v in pola if any(k in " ".join(p).lower() for k in ("rights", "license", "licence"))))
            tytul = next((v for p, f, v in pola if p[:2] == ["dc", "title"]), "")
            w = dict(id=prefiks_id + re.sub(r"\W", "-", ident)[-40:], zrodlo=nazwa, jezyk=jez, licencja=lic, pdf=pdf, epub=epub,
                     tytul=tytul[:160], rodzaj="ksiazka")
            if dodaj(w):
                n += 1; per_lang[jez] += 1
                if len(proba) < 3: proba.append(w)
        tok = root.find(f".//{OAI_NS}resumptionToken")
        if tok is None or not (tok.text or "").strip(): break
        params = {"verb": "ListRecords", "resumptionToken": tok.text.strip()}
        if strony % 20 == 0: log(nazwa, f"OAI: stron {strony}, kandydatów {n}", dict(per_lang), dict(bez.most_common(4)))
    log(nazwa, f"OAI: stron {strony}, kandydatów {n}", dict(per_lang), "odrzucone:", dict(bez.most_common(8)))
    # czy pliki dają się pobrać z runnera (ochrona przed botami)?
    for w in proba[:2]:
        for u in (w["pdf"], w["epub"]):
            try:
                rr = S.get(u, timeout=60, stream=True); head = next(rr.iter_content(8), b""); rr.close()
                log(nazwa, "pobranie próbne", rr.status_code, rr.headers.get("content-type", "")[:30], head[:5], u[8:110])
            except Exception as e: log(nazwa, "pobranie próbne wyjątek", type(e).__name__, u[8:110])
            time.sleep(2)

def oapen_oai(): oai("oapen", "https://library.oapen.org/oai/request", "OA-")


# ---- 17.12 p5: Pressbooks — otwarte podręczniki (głównie CC BY, angielskie); PDF i EPUB z jednego źródła (jak WL)
PB_SIECI = os.environ.get("PB_SIECI", "opentextbc.ca,ecampusontario.pressbooks.pub,open.lib.umn.edu,pressbooks.bccampus.ca,"
                          "uta.pressbooks.pub,open.library.okstate.edu,pressbooks.lib.vt.edu,iu.pressbooks.pub,"
                          "openpress.usask.ca,pressbooks.library.torontomu.ca,kpu.pressbooks.pub,psu.pb.unizin.org").split(",")
def pressbooks():
    n = 0; per = collections.Counter(); bez = collections.Counter(); proba = []
    for siec in PB_SIECI:
        strona = 1
        while n < LIM.get("pressbooks", 100000) and time.time() < T_END:
            r = None
            for pp in (getattr(pressbooks, "pp", None) or (100, 50, 20, 10)):
                r = get(f"https://{siec}/wp-json/pressbooks/v2/books", params={"per_page": pp, "page": strona}, host_gap=1.5)
                if r is not None: pressbooks.pp = (pp,); break
            if r is None: bez[f"sieć bez API {siec}"] += strona == 1; break
            try: ks = r.json()
            except Exception: bez["nie JSON"] += 1; break
            if not isinstance(ks, list) or not ks: break
            for k in ks:
                md = k.get("metadata") or {}; link = (k.get("link") or md.get("url") or "").rstrip("/")
                if not link: continue
                lic = md.get("license"); lic = lic.get("url") if isinstance(lic, dict) else lic
                lic = licencja(str(lic or "")) or licencja(json.dumps(md.get("license"), ensure_ascii=False))
                lang = str(md.get("inLanguage") or "en").lower()
                jez = "pl" if lang.startswith("pl") else "en" if lang.startswith("en") else lang[:5]
                if jez not in ("en", "pl"): bez[f"język {jez}"] += 1; continue
                w = dict(id="PB-" + re.sub(r"\W", "-", link.split("//")[-1])[-40:], zrodlo="pressbooks", jezyk=jez, licencja=lic,
                         pdf=link + "/open/download?type=pdf", epub=link + "/open/download?type=epub",
                         tytul=(md.get("name") or "")[:160], rodzaj="podrecznik")
                if dodaj(w):
                    n += 1; per[siec] += 1
                    if len(proba) < 2: proba.append(w)
            strona += 1
    log("PB: kandydatów", n, dict(per), "odrzucone:", dict(bez.most_common(8)))
    for w in proba:
        for u in (w["pdf"], w["epub"]):
            try:
                rr = S.get(u, timeout=90, stream=True); head = next(rr.iter_content(8), b""); rr.close()
                log("PB pobranie próbne", rr.status_code, rr.headers.get("content-type", "")[:30], head[:5], u[8:110])
            except Exception as e: log("PB pobranie próbne wyjątek", type(e).__name__, u[8:110])
            time.sleep(2)


# ---- 17.12 p5: Standard Ebooks (CC0, angielskie; staranne znaczniki EPUB) — PDF składany w CI z EPUB (renderuj.py)
def se():
    n = 0; strona = 1; puste = 0
    while n < LIM.get("se", 100000) and time.time() < T_END:
        r = get("https://standardebooks.org/ebooks", params={"page": strona, "per-page": 48}, host_gap=2.0)
        if r is None: break
        sciezki = sorted(set(re.findall(r'href="(/ebooks/[a-z0-9-]+/[a-z0-9-]+(?:/[a-z0-9_-]+)?)"', r.text)))
        sciezki = [x for x in sciezki if not re.search(r"/(downloads|text|images)\b", x)]
        nowe = 0
        for x in sciezki:
            w = dict(id="SE-" + re.sub(r"\W", "-", x[8:])[-40:], zrodlo="se", jezyk="en", licencja="cc0",
                     pdf="render:weasyprint", epub="https://standardebooks.org" + x, tytul=x.split("/")[3].replace("-", " ")[:160],
                     rodzaj="ksiazka")
            if dodaj(w): n += 1; nowe += 1
        if strona == 1: log("SE: pierwsza strona listy — ścieżek", len(sciezki), sciezki[:3])
        puste = puste + 1 if nowe == 0 else 0
        if puste >= 2 or not sciezki: break
        strona += 1
    log("SE: kandydatów", n, "stron listy", strona)


def se_sonda():
    """17.12: pobranie EPUB z Standard Ebooks daje nie-ZIP — co zwraca serwer (kod, typ, przekierowania, początek)?"""
    for strona in ("https://standardebooks.org/ebooks/jane-austen/pride-and-prejudice",):
        r = S.get(strona, timeout=60); log("SE sonda strona", r.status_code, len(r.text))
        linki = sorted(set(re.findall(r'href="([^"]*?\.epub[^"]*)"', r.text))); log("SE sonda linki", linki[:8])
        for l in linki[:4]:
            u = l if l.startswith("http") else "https://standardebooks.org" + l
            for h in ({}, {"Accept": "application/epub+zip"}):
                rr = S.get(u, timeout=60, headers=h, allow_redirects=True)
                log("SE sonda", rr.status_code, rr.headers.get("content-type", "")[:40], [x.status_code for x in rr.history], rr.url[8:120], "|",
                    re.sub(r"\s+", " ", rr.text[:300]) if not rr.content.startswith(b"PK") else "ZIP")
                time.sleep(2)
            if 'text/html' in rr.headers.get("content-type", ""):
                log("SE sonda linki w odpowiedzi", sorted(set(re.findall(r'(?:href|content)="([^"]*?\.epub[^"]*)"', rr.text)))[:6])


# ---- 18.12: Project Gutenberg (domena publiczna, EN) — oficjalny katalog CSV; PDF składany w CI z EPUB (renderuj.py).
# Standard Ebooks odpada: plik EPUB zastąpiony stroną „Your Download Has Started!” (zachęta dla ludzi, nie dla masowego pobierania).
def gutenberg():
    import csv, io as _io
    r = get("https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv", host_gap=2.0)
    if r is None: log("GUT: brak katalogu"); return
    wiersze = list(csv.DictReader(_io.StringIO(r.content.decode("utf8", "replace"))))
    log("GUT: pozycji w katalogu", len(wiersze))
    wiersze = [w for w in wiersze if w.get("Type") == "Text" and (w.get("Language") or "").strip() in ("en", "pl")]
    wiersze.sort(key=lambda w: hashlib.md5(w["Text#"].encode()).hexdigest())
    n = 0; per = collections.Counter()
    for w in wiersze:
        if n >= LIM.get("gutenberg", 100000): break
        N = w["Text#"].strip(); jez = w["Language"].strip()
        k = dict(id=f"PG-{N}", zrodlo="gutenberg", jezyk=jez, licencja="pd", pdf="render:weasyprint",
                 epub=f"https://www.gutenberg.org/cache/epub/{N}/pg{N}-images-3.epub", tytul=(w.get("Title") or "")[:160],
                 rodzaj="ksiazka")
        if dodaj(k): n += 1; per[jez] += 1
    log("GUT: kandydatów", n, dict(per))


def _walk(o):
    if isinstance(o, dict):
        for v in o.values(): yield from _walk(v)
        yield o
    elif isinstance(o, list):
        for v in o: yield from _walk(v)


def loc():
    n = 0; per_lang = collections.Counter(); sp = 1
    while n < LIM["loc"] and time.time() < T_END:
        r = get("https://www.loc.gov/collections/open-access-books/", params={"fo": "json", "c": 100, "sp": sp}, host_gap=3.0)
        if r is None: break
        d = r.json(); res = d.get("results") or []
        if not res: break
        for it in res:
            fmt = " ".join(it.get("online_format") or []).lower()
            if fmt and not ("pdf" in fmt and "epub" in fmt): odrz["loc bez pary (lista)"] += 1; continue
            url = it.get("id") or it.get("url")
            if not url: continue
            j = get(url.rstrip("/") + "/", params={"fo": "json"}, host_gap=3.0)
            if j is None: continue
            jd = j.json(); pdf = epub = None
            for o in _walk(jd.get("resources") or jd):
                u = o.get("url") if isinstance(o.get("url"), str) else None
                mt = (o.get("mimetype") or "").lower()
                if not u: continue
                if (mt == "application/pdf" or u.lower().endswith(".pdf")) and not pdf: pdf = u
                if ("epub" in mt or u.lower().endswith(".epub")) and not epub: epub = u
            if not pdf or not epub: odrz["loc bez pary"] += 1; continue
            item = jd.get("item") or {}
            lic = licencja(json.dumps({k: item.get(k) for k in ("rights", "rights_information", "rights_advisory", "notes", "access_restricted")}, ensure_ascii=False))
            lang = " ".join(item.get("language") or it.get("language") or []).lower()
            jez = "pl" if "polish" in lang else "en" if "english" in lang else (lang[:12] or "?")
            w = dict(id="LOC-" + re.sub(r"\W", "-", url.rstrip("/").split("/")[-1])[-40:], zrodlo="loc", jezyk=jez, licencja=lic,
                     pdf=pdf if pdf.startswith("http") else "https:" + pdf, epub=epub if epub.startswith("http") else "https:" + epub,
                     tytul=(it.get("title") or "")[:160], rodzaj="ksiazka")
            if dodaj(w): n += 1; per_lang[jez] += 1
        nxt = (d.get("pagination") or {}).get("next")
        if not nxt: break
        sp += 1
    log("LOC: kandydatów", n, dict(per_lang))


if __name__ == "__main__":
    OUT = sys.argv[1]; RAP = sys.argv[2] if len(sys.argv) > 2 else None
    t0 = time.time()
    for z in ZRODLA:
        if time.time() > T_END: log("koniec czasu przed", z); break
        try: globals()[z]()
        except Exception as e: log(f"{z}: BŁĄD {type(e).__name__}: {e}")
    if os.environ.get("SCAL") == "1" and os.path.exists(OUT):
        zrodla_teraz = {w["zrodlo"] for w in out} | {z.replace("_oai", "") for z in ZRODLA}
        stare = [json.loads(l) for l in open(OUT) if l.strip()]
        zost = [w for w in stare if w["zrodlo"] not in zrodla_teraz and w["id"] not in seen]
        log(f"scalanie: zostaje {len(zost)} wpisów innych źródeł ({collections.Counter(w['zrodlo'] for w in zost)})")
        out[:0] = zost
    with open(OUT, "w") as f:
        for w in out: f.write(json.dumps(w, ensure_ascii=False) + "\n")
    c = collections.Counter((w["zrodlo"], w["jezyk"], w["rola"]) for w in out)
    lic = collections.Counter(w["licencja"] for w in out)
    lines = ["## Pary PDF+EPUB — kandydaci", "", f"razem {len(out)} (czas {int(time.time() - t0)} s)", "",
             "| źródło | język | rola | liczba |", "|---|---|---|---|"]
    lines += [f"| {z} | {j} | {r} | {k} |" for (z, j, r), k in sorted(c.items())]
    lines += ["", f"licencje: {dict(lic)}", f"odrzucone: {dict(odrz)}", "", "<details><summary>dziennik</summary>", "", "```"] + LOG[-80:] + ["```", "</details>"]
    if RAP: open(RAP, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:20]))
