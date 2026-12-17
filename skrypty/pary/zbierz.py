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
LIM = {z: int(os.environ.get(f"N_{z.upper()}", "100000")) for z in ("wl", "oapen", "loc")}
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
            log("HTTP", r.status_code, url[:140]); return None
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


def _walk(o):
    if isinstance(o, dict):
        for v in o.values(): yield from _walk(v)
        yield o
    elif isinstance(o, list):
        for v in o: yield from _walk(v)


def loc():
    n = 0; per_lang = collections.Counter(); sp = 1
    while n < LIM["loc"] and time.time() < T_END:
        r = get("https://www.loc.gov/search/", params={"fa": "partof:open access books", "fo": "json", "c": 100, "sp": sp}, host_gap=3.0)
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
