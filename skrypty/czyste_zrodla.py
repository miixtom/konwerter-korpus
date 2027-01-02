#!/usr/bin/env python3
"""Czyste źródła do nowego treningu: liczenie i lista dokumentów (same metadane; treści nie zapisujemy).
  python3 czyste_zrodla.py bn|oapen|gutenberg|wl|wikizrodla <wyj>     → <wyj>/<źródło>.stat.json, <źródło>.kand.jsonl
  python3 czyste_zrodla.py wikizrodla2 <wyj> <ile>    → wikizrodla2.kand.jsonl: angielskie indeksy w całości skorygowane, spoza pierwszej listy
  python3 czyste_zrodla.py filtruj <katalog>      → po zmianie zestawu oceny albo kontroli W6: usuwa pokrywające się wpisy z *.jsonl, poprawia *.stat.json
  python3 czyste_zrodla.py sumy <katalog> <przerwa s>   → lista.jsonl: brakujące SHA-1 z ponownie pobranego pliku (SHA-256 musi się zgadzać)
  python3 czyste_zrodla.py sprawdz <wyj> <kand.jsonl> <ile> <przerwa s> <język>   → sprawdzone PDF: suma, strony, linie, licencja w pliku
Warunki serwisów (odczyt 29.12.2026): docs/LICENCJE.md w repo aplikacji. OAPEN: Crawl-delay 10 s, bez /browse i /discover."""
import collections as C, csv, datetime, gzip, hashlib, io, json, os, random, re, sys, tarfile, time
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as ET
import requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import licencje as L, rozlacznosc as W6
S = requests.Session(); S.headers["User-Agent"] = "open-access-survey/1.0"
PODPIS = f"konwerter-korpus/1.0 (https://github.com/miixtom/konwerter-korpus) python-requests/{requests.__version__}"      # tylko Wikimedia, jak w pobierz_k4.UA
STARE = 1950            # wydanie do 1950 = „stare”
OCENA = None


def get(u, **k):
    for a in range(4):
        try:
            h = {"User-Agent": PODPIS} if re.match(r"https://[\w.-]+\.(?:wikisource|wikimedia)\.org/", u) else {}
            r = S.get(u, timeout=180, headers=h, **k)
            if r.status_code == 200: return r
            if r.status_code not in (429, 500, 502, 503): return None
            time.sleep(int(r.headers.get("Retry-After") or 0) or 15 * (a + 1))
        except requests.RequestException: time.sleep(5 * (a + 1))
    return None


def zapisz(wyj, nazwa, stat, kand):
    global OCENA
    OCENA = OCENA or W6.ocena(); odrz = C.Counter(); n = 0; ma = set()
    with open(f"{wyj}/{nazwa}.kand.jsonl", "w", encoding="utf-8") as f:
        for d in kand:
            k = W6.kolizja(d, OCENA)
            if k: odrz["zestaw oceny: " + k] += 1; continue
            if d["adres"] in ma: continue
            ma.add(d["adres"]); f.write(json.dumps(d, ensure_ascii=False) + "\n"); n += 1
    stat["kandydatow"] = n; stat["odrzucone_W6"] = dict(odrz)
    json.dump(stat, open(f"{wyj}/{nazwa}.stat.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(stat, ensure_ascii=False)[:6000])


# ---------------- Biblioteka Nauki: pełna liczba z mapy strony, licencje z losowych paczek po 20 rekordów
def bn_rekordy(kind, start):
    import base64
    e = lambda d: base64.urlsafe_b64encode(json.dumps(d, separators=(",", ":")).encode()).decode().rstrip("=")
    tok = e({"typ": "JWT", "alg": "none"}) + "." + e({"metadataPrefix": "oai_dc", "startingId": int(start)}) + "."
    r = get(f"https://bibliotekanauki.pl/api/oai/{kind}", params={"verb": "ListRecords", "resumptionToken": tok})
    if r is None: return [], None
    out = []; ns = "{http://purl.org/dc/elements/1.1/}"
    for rec in ET.fromstring(r.content).iter("{http://www.openarchives.org/OAI/2.0/}record"):
        t = lambda n: [x.text.strip() for x in rec.iter(ns + n) if x.text and x.text.strip()]
        num = rec.findtext(".//{http://www.openarchives.org/OAI/2.0/}identifier").split(":")[-1]
        rok = next((int(m[0]) for x in t("date") for m in [re.search(r"\b(1[5-9]|20)\d\d\b", x)] if m), None)
        out.append(dict(id="BN-" + num, zrodlo="Biblioteka Nauki", rodzaj=kind, adres=next((x for x in t("relation") if x.endswith(".pdf")), ""), licencja=" ".join(t("rights")),
                        autor="; ".join(t("creator")), tytul=(t("title") or [""])[0], jezyk={"pol": "pl", "eng": "en"}.get((t("language") or ["?"])[0], "inny"), rok=rok,
                        tom=(t("source") or [""])[0].split(";")[0][:100], wydawca=(t("publisher") or [""])[0][:120]))
    m = re.search(rb"<resumptionToken>[^<.]*\.([^<.]+)\.", r.content)
    nast = json.loads(base64.urlsafe_b64decode(m[1] + b"=" * (-len(m[1]) % 4)))["startingId"] if m else None
    return out, nast


def _gz(b):                                                  # biblioteka HTTP bywa, że rozpakowuje sama
    return (gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b).decode()


def bn(wyj):
    mapy = re.findall(r"<loc>([^<]+)", get("https://bibliotekanauki.pl/sitemap_index.xml").text); ids = C.defaultdict(set)
    for u in mapy:
        for k, n in re.findall(r"bibliotekanauki\.pl/(articles|books|chapters)/(\d+)<", _gz(get(u).content)): ids[k].add(int(n))
    R = random.Random(2912); klucz = lambda d: (d["jezyk"], "stare" if d["rok"] and d["rok"] <= STARE else "wspolczesne", (L.ocen(d["licencja"])[0] or L.ocen(d["licencja"])[1]))
    st = dict(razem={k: len(v) for k, v in ids.items()}, uwaga="articles: próba losowa; books: wszystkie"); kand = []
    n = int(os.environ.get("PACZEK", "1000")); paczki = []
    with ThreadPoolExecutor(3) as ex:
        for rs, _ in ex.map(lambda s: bn_rekordy("articles", s), R.sample(sorted(ids["articles"]), n)):
            if rs: paczki.append(rs)
    c = C.Counter(klucz(d) for p in paczki for d in p); N = sum(c.values())
    def blad(kl):                                            # błąd próby paczkowej (dokumenty obok siebie są podobne)
        x = [sum(klucz(d) == kl for d in p) / len(p) for p in paczki]; m = sum(x) / len(x)
        return (sum((a - m) ** 2 for a in x) / (len(x) - 1) / len(x)) ** .5
    st["artykuly_proba"] = dict(paczek=len(paczki), rekordow=N, szacunek=[[*k, v, round(v / N * len(ids["articles"])), round(1.96 * blad(k) * len(ids["articles"]))] for k, v in c.most_common()])
    kand += [d for p in paczki for d in p]
    ks = []; s = 0
    for _ in range(400):
        rs, s = bn_rekordy("books", s); ks += rs
        if not s or not rs: break
    st["ksiazki"] = [[*k, v] for k, v in C.Counter(klucz(d) for d in ks).most_common()]; kand += ks
    R.shuffle(kand); per = C.Counter(); dobre = []
    for d in kand:                                           # różnorodność: najwyżej 4 dokumenty z czasopisma
        if L.ocen(d["licencja"])[0] and d["adres"] and d["autor"] and d["tytul"] and d["jezyk"] != "inny":
            t = d["tom"] or d["wydawca"]; per[t, d["jezyk"]] += 1
            if per[t, d["jezyk"]] <= 4: dobre.append(d)
    st["czasopism_i_serii"] = len(per); zapisz(wyj, "bn", st, dobre)


def oapen(wyj):
    csv.field_size_limit(10 ** 9)
    r = get("https://library.oapen.org/download-export?format=csv"); rows = csv.DictReader(io.StringIO(r.content.decode("utf-8-sig")))
    st = C.Counter(); str_ = C.Counter(); kand = []; wszystkie = 0; war = C.Counter()
    kol = [k for k in rows.fieldnames if re.search(r"publish.*name|publisher$|isPublishedBy", k, re.I)]; print("kolumny wydawcy:", kol)
    for d in rows:
        wszystkie += 1; lic = " ".join(x for x in {d.get("BITSTREAM License") or "", d.get("dc.rights.uri") or ""} if x)
        kod, p = L.ocen(lic); jez = d.get("dc.language") or ""; jz = "pl" if jez.startswith("Polish") else "en" if jez.startswith("English") and "||" not in jez else "inny"
        rok = int(m[0]) if (m := re.search(r"\b(1[5-9]|20)\d\d\b", d.get("dc.date.issued") or "")) else None
        st[jz, "stare" if rok and rok <= STARE else "wspolczesne", d.get("dc.type") or "?", kod or p] += 1
        if kod is None and p.startswith("nierozp"): war[lic[:80]] += 1
        s = int(m[0]) if (m := re.search(r"\d+", d.get("oapen.pages") or "")) else 0
        if kod and jz != "inny":
            str_[jz, d.get("dc.type") or "?", kod] += s
            a = "; ".join(x.split("::")[0] for k in ("dc.contributor.author", "dc.contributor.editor") for x in (d.get(k) or "").split("||") if x)
            url = next((u for u in (d.get("BITSTREAM Download URL") or "").split("||") if ".pdf" in u.lower()), "")
            if url and a and d.get("dc.title"):
                kand.append(dict(id="OAPEN-" + "-".join(re.findall(r"20\.500\.12657/(\d+)", url)[:1]), zrodlo="OAPEN", rodzaj=d.get("dc.type"), adres=url, licencja=lic, autor=a[:400], tytul=d["dc.title"][:300],
                                 jezyk=jz, rok=rok, stron_katalog=s, wydawca=next((d[k] for k in kol if d.get(k)), "")[:120]))
    random.Random(2912).shuffle(kand); per = C.Counter(); dobre = []
    for d in kand:
        per[d["wydawca"]] += 1
        if d["jezyk"] == "pl" or per[d["wydawca"]] <= 40: dobre.append(d)
    zapisz(wyj, "oapen", dict(pozycji=wszystkie, liczba=[[*k, v] for k, v in st.most_common() if k[0] != "inny"], stron_wg_katalogu=[[*k, v] for k, v in str_.most_common()],
                              nierozpoznane=war.most_common(8), wydawcow=len(per)), dobre)


# ---------------- Project Gutenberg: oficjalny katalog RDF; prawo UE wymaga śmierci wszystkich twórców ≥ 70 lat temu
def gutenberg(wyj):
    granica = datetime.date.today().year - 71; ns = {"dc": "http://purl.org/dc/terms/", "pg": "http://www.gutenberg.org/2009/pgterms/", "r": "http://www.w3.org/1999/02/22-rdf-syntax-ns#", "m": "http://id.loc.gov/vocabulary/relators/"}
    st = C.Counter(); kand = []
    r = S.get("https://www.gutenberg.org/cache/epub/feeds/rdf-files.tar.bz2", stream=True, timeout=300); r.raise_for_status()
    open("/tmp/rdf.tbz", "wb").write(r.content)
    with tarfile.open("/tmp/rdf.tbz", "r|bz2") as t:
        for m in t:
            if not m.name.endswith(".rdf"): continue
            b = t.extractfile(m).read()
            if b">en<" not in b and b">pl<" not in b: continue
            e = ET.fromstring(b).find("pg:ebook", ns)
            if e is None or e.findtext("dc:type/r:Description/r:value", "", ns) != "Text": continue
            jz = [x.text for x in e.findall("dc:language/r:Description/r:value", ns)]
            if jz not in (["en"], ["pl"]): continue
            praw = e.findtext("dc:rights", "", ns); ag = e.findall(".//pg:agent", ns)
            sm = [int(a.findtext("pg:deathdate", "0", ns) or 0) for a in ag]; n = re.findall(r"\d+", m.name)[-1]
            stan = "chronione w USA" if "public domain" not in praw.lower() else "bez autora lub daty śmierci" if not sm or 0 in sm else "chronione w UE" if max(sm) > granica else "wolne w USA i UE"
            st[jz[0], stan] += 1
            if stan.startswith("wolne"):
                kand.append(dict(id="PG-" + n, zrodlo="Project Gutenberg", rodzaj="tekst", adres=f"https://www.gutenberg.org/ebooks/{n}", licencja="domena publiczna", podstawa=f"PG: {praw} ostatni twórca zm. {max(sm)}",
                                 autor="; ".join(a.findtext("pg:name", "", ns) for a in ag)[:300], tytul=(e.findtext("dc:title", "", ns) or "")[:300], jezyk=jz[0], rok=None))
    random.Random(2912).shuffle(kand); zapisz(wyj, "gutenberg", dict(granica_smierci=granica, liczba=[[*k, v] for k, v in st.most_common()]), [d for d in kand if d["jezyk"] == "pl"] + [d for d in kand if d["jezyk"] == "en"][:3000])


def wl(wyj):
    K = get("https://wolnelektury.pl/api/books/").json(); R = random.Random(2912); proba = R.sample(K, min(500, len(K))); c = C.Counter(); kand = []; pr = None
    def jedna(b):
        time.sleep(.5); d = get(f"https://wolnelektury.pl/api/books/{b['slug']}/"); d = d and d.json()
        x = get(d["xml"]) if d and d.get("xml") else None
        return b, d, x.content.decode("utf-8", "replace") if x is not None else ""
    with ThreadPoolExecutor(2) as ex:
        for b, d, x in ex.map(jedna, proba):
            if not d: c["brak danych"] += 1; continue
            g = lambda n: "; ".join(re.findall(rf"<dc:{n}[^>]*>([^<]+)", x))
            lic = g("rights.license") or g("rights"); praw = g("rights")
            pd = bool(re.search(r"domena publiczna", praw, re.I)) and not g("rights.license"); dep = "przekład" if g("contributor.translator") else "oryginał"
            kod = "PD" if pd else (L.ocen(lic)[0] or "ODRZ " + L.ocen(lic)[1]); c[b.get("epoch") or "?", dep, kod] += 1; pr = pr or praw[:200]
            if kod in L.WOLNE and g("language") in ("pol", "pl"):
                kand.append(dict(id="WL-" + b["slug"], zrodlo="Wolne Lektury", rodzaj="tekst", adres=d.get("url") or b["url"], licencja="domena publiczna" if pd else lic, podstawa=praw[:160], autor=g("creator") or b.get("author") or "",
                                 tytul=b["title"], jezyk="pl", rok=None))
    zapisz(wyj, "wl", dict(ksiazek=len(K), proba=len(proba), wynik_proby=[[k if isinstance(k, str) else " / ".join(k), v] for k, v in c.most_common(25)], przyklad_praw=pr), kand)


def wikizrodla(wyj):
    st = {}; kand = []; R = random.Random(2912)
    for lg, kat in (("pl", ("Uwierzytelniona", "Skorygowana")), ("en", ("Validated", "Proofread"))):
        api = lambda **p: get(f"https://{lg}.wikisource.org/w/api.php", params=dict(p, format="json", formatversion=2, maxlag=5)).json()
        ns = api(action="query", meta="siteinfo", siprop="namespaces")["query"]["namespaces"]; pre = {v.get("canonical"): (int(k), v["name"]) for k, v in ns.items()}
        kn = pre["Category"][1]; q = api(action="query", prop="categoryinfo", titles="|".join(f"{kn}:{k}" for k in kat))["query"]["pages"]
        st[lg] = dict(stron={p["title"]: p.get("categoryinfo", {}).get("pages", 0) for p in q}); idx = []; co = {}
        while True:
            j = api(action="query", list="allpages", apnamespace=pre["Index"][0], aplimit=500, **co); idx += [p["title"] for p in j["query"]["allpages"]]
            if "continue" not in j: break
            co = dict(apcontinue=j["continue"]["apcontinue"])
        st[lg]["indeksow"] = len(idx); pr = [t for t in idx if t.endswith((".djvu", ".pdf"))]; st[lg]["indeksow_djvu_pdf"] = len(pr); pr = R.sample(pr, min(2000, len(pr))); c = C.Counter()
        for i in range(0, len(pr), 50):
            pl = {("File:" + t.split(":", 1)[1]).replace("_", " "): t for t in pr[i:i + 50]}
            j = api(action="query", prop="imageinfo", iiprop="extmetadata|sha1", titles="|".join(pl)); nm = {n["to"]: n["from"] for n in j["query"].get("normalized", [])}
            for p in j["query"]["pages"]:
                t = pl.get(nm.get(p["title"], p["title"])); ii = (p.get("imageinfo") or [{}])[0]; em = ii.get("extmetadata", {}); v = lambda k: re.sub(r"<[^>]+>", " ", str(em.get(k, {}).get("value", "")))
                lic = v("LicenseShortName"); kod, po = L.ocen(lic); c[kod or "ODRZ " + (po if po != "nierozpoznany dopisek" else lic[:40])] += 1
                if kod and t:
                    kand.append(dict(id="WS-" + lg + "-" + hashlib.md5(t.encode()).hexdigest()[:10], indeks=t, zrodlo="Wikiźródła", rodzaj="skan+korekta", adres=f"https://{lg}.wikisource.org/wiki/{t.replace(' ', '_')}", licencja=lic,
                                     autor=re.sub(r"\s+", " ", v("Artist")).strip()[:200] or "nieznany", tytul=t.split(":", 1)[1].rsplit(".", 1)[0], jezyk=lg, rok=None, sha1=ii.get("sha1")))
        st[lg]["licencje_plikow_proba"] = c.most_common(14)
    zapisz(wyj, "wikizrodla", st, kand)


KROTKIE = re.compile(r"(?<!,) vs?\.? (?=[^\W\d])|Public Law|Statutes at Large|Executive Order|\bAct,? \d{4}|\bBill\b|Slip Opinion", re.I)      # kilkustronicowe wyroki i ustawy, zwykle współczesny druk
def wikizrodla2(wyj, ile="3000", lg="en"):
    """Druga lista Wikiźródeł: tylko indeksy, które serwis sam oznaczył jako skorygowane w całości (pierwsza lista to próba 2000 ze wszystkich, 4 na 5 odpadały z braku korekty)."""
    def api(**p):
        r = get(f"https://{lg}.wikisource.org/w/api.php", params=dict(p, format="json", formatversion=2, maxlag=5))
        if r is None or "query" not in r.json(): sys.exit("Wikiźródła: brak odpowiedzi na " + str(p.get("list") or p.get("prop")))
        return r.json()
    ns = api(action="query", meta="siteinfo", siprop="namespaces")["query"]["namespaces"]; ni = next(int(k) for k, v in ns.items() if v.get("canonical") == "Index")
    kat = {"en": ("Category:Index Validated", "Category:Index Proofread")}[lg]; st = {}; idx = []
    for k in kat:
        co = {}; n0 = len(idx)
        while True:
            j = api(action="query", list="categorymembers", cmtitle=k, cmnamespace=ni, cmlimit=500, **co); idx += [p["title"] for p in j["query"]["categorymembers"]]
            if "continue" not in j: break
            co = dict(cmcontinue=j["continue"]["cmcontinue"])
        st[k] = len(idx) - n0
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dane", "czyste", "wikizrodla.kand.jsonl"), encoding="utf-8") as f: byly = {json.loads(l)["indeks"] for l in f}
    pr = sorted({t for t in idx if t.endswith((".djvu", ".pdf")) and not KROTKIE.search(t)} - byly); st["nowych_djvu_pdf"] = len(pr)
    if len(pr) < 500: sys.exit(f"za mało indeksów: {st}")
    random.Random(101).shuffle(pr); pr = pr[:int(ile)]; kand = []; c = C.Counter()
    for i in range(0, len(pr), 50):
        pl = {("File:" + t.split(":", 1)[1]).replace("_", " "): t for t in pr[i:i + 50]}
        j = api(action="query", prop="imageinfo", iiprop="extmetadata|sha1", titles="|".join(pl)); nm = {n["to"]: n["from"] for n in j["query"].get("normalized", [])}
        for p in j["query"]["pages"]:
            t = pl.get(nm.get(p["title"], p["title"])); ii = (p.get("imageinfo") or [{}])[0]; em = ii.get("extmetadata", {}); v = lambda k: re.sub(r"<[^>]+>", " ", str(em.get(k, {}).get("value", "")))
            lic = v("LicenseShortName"); kod, po = L.ocen(lic); c[kod or "ODRZ " + (po if po != "nierozpoznany dopisek" else lic[:40])] += 1
            if kod and t and ii.get("sha1"):
                kand.append(dict(id="WS-" + lg + "-" + hashlib.md5(t.encode()).hexdigest()[:10], indeks=t, zrodlo="Wikiźródła", rodzaj="skan+korekta", adres=f"https://{lg}.wikisource.org/wiki/{t.replace(' ', '_')}", licencja=lic,
                                 autor=re.sub(r"\s+", " ", v("Artist")).strip()[:200] or "nieznany", tytul=t.split(":", 1)[1].rsplit(".", 1)[0], jezyk=lg, rok=None, sha1=ii["sha1"]))
    st["licencje"] = c.most_common(14); zapisz(wyj, "wikizrodla2", st, kand)


# ---------------- prawdziwe skany druków z lat 1930–1995: sprawdzian, którego nie postarza nasz generator
# cyfrowe przedruki ustaw i wyroków, dokumenty bez własnego druku i rękopisy nie są skanem książki ani raportu
NIE_XX = re.compile(r"(?<!,) vs?\.? (?=[^\W\d])|\b(?:FCA|HCA|HCASJ|QSC|UKSC|EWCA|SCC|Cap)\b|\bCap\. ?\d|Ordinance|\bAct\b|\bBill\b|Proclamation|Executive Order|Constitution|Gazette|Resolution|Public Law|Statutes at Large|Slip Opinion|\bRules\b|handwritten|manuscript|diary|score|low resolution", re.I)
def rok_xx(t):
    y = [int(x) for x in re.findall(r"(?<!\d)(1[6-9]\d\d|20\d\d)(?!\d)", t)]; return max(y) if y else None
def seria(t):
    """Klucz serii: dwa pierwsze wyrazy tytułu bez liczb („CAB Accident”). Jedna seria trafia cała do jednej części."""
    return " ".join(re.sub(r"[\W\d_]+", " ", t).lower().split()[:2])


def skany_xx(wyj, na_serie="4", lg="en"):
    """Lista skany_xx.kand.jsonl: indeksy z rokiem 1930–1995 w nazwie, spoza dzieł użytych do linii. czesc: „dobor” (wybór przepisu) albo „rozstrz” (odłożone, nie oglądać)."""
    import czyste_linie as CL
    api = lambda **p: get(f"https://{lg}.wikisource.org/w/api.php", params=dict(p, format="json", formatversion=2, maxlag=5))
    def zap(**p):
        r = api(**p)
        if r is None or "query" not in r.json(): sys.exit("Wikiźródła: brak odpowiedzi na " + str(p.get("list") or p.get("prop") or p.get("meta")))
        return r.json()
    ns = zap(action="query", meta="siteinfo", siprop="namespaces")["query"]["namespaces"]; ni = next(int(k) for k, v in ns.items() if v.get("canonical") == "Index"); idx = []; co = {}
    while True:
        j = zap(action="query", list="allpages", apnamespace=ni, aplimit=500, apfilterredir="nonredirects", **co); idx += [p["title"] for p in j["query"]["allpages"]]
        if "continue" not in j: break
        co = dict(apcontinue=j["continue"]["apcontinue"]); time.sleep(0.5)
    st = {"indeksow": len(idx)}; pr = [t for t in idx if t.endswith((".djvu", ".pdf")) and 1930 <= (rok_xx(t) or 0) <= 1995 and not NIE_XX.search(t)]; st["rok_1930_1995"] = len(pr)
    uz = {CL.grupa(json.loads(l)) for f in ("linie/zrodla", "linie2/zrodla", "dobor_stare2") for l in open(f"{CL.CZ}/{f}.jsonl", encoding="utf-8")}; ile = C.Counter(); wyb = []
    random.Random(202).shuffle(pr)
    for t in pr:
        k = seria(t.split(":", 1)[1])
        if ile[k] < int(na_serie): ile[k] += 1; wyb.append(t)
    st["po_limicie_serii"] = len(wyb); kand = []; c = C.Counter()
    for i in range(0, len(wyb), 50):
        pl = {("File:" + t.split(":", 1)[1]).replace("_", " "): t for t in wyb[i:i + 50]}; time.sleep(0.5)
        j = zap(action="query", prop="imageinfo", iiprop="extmetadata|sha1", titles="|".join(pl)); nm = {n["to"]: n["from"] for n in j["query"].get("normalized", [])}
        for p in j["query"]["pages"]:
            t = pl.get(nm.get(p["title"], p["title"])); ii = (p.get("imageinfo") or [{}])[0]; em = ii.get("extmetadata", {}); v = lambda k: re.sub(r"<[^>]+>", " ", str(em.get(k, {}).get("value", "")))
            lic = v("LicenseShortName"); kod, po = L.ocen(lic)
            if not (kod and t and ii.get("sha1")): c["ODRZ " + str(po or "brak pliku")] += 1; continue
            ty = t.split(":", 1)[1].rsplit(".", 1)[0]; d = dict(id="WS-" + lg + "-" + hashlib.md5(t.encode()).hexdigest()[:10], indeks=t, zrodlo="Wikiźródła", rodzaj="skan+korekta", adres=f"https://{lg}.wikisource.org/wiki/{t.replace(' ', '_')}", licencja=lic,
                autor=re.sub(r"\s+", " ", v("Artist")).strip()[:200] or "nieznany", tytul=ty, jezyk=lg, rok=rok_xx(t), sha1=ii["sha1"])
            if CL.grupa(d) in uz: c["ODRZ użyte przy liniach"] += 1; continue
            d["czesc"] = "dobor" if int(hashlib.md5(("xx1:" + seria(ty)).encode()).hexdigest(), 16) % 100 < 45 else "rozstrz"; c[kod + " " + d["czesc"]] += 1; kand.append(d)
    st["licencje"] = c.most_common(14); st["lata"] = sorted(C.Counter(d["rok"] // 10 * 10 for d in kand).items()); print(st); zapisz(wyj, "skany_xx", st, kand)


# ---------------- sprawdzenie plików: pobrany PDF ma tekst, język i nie przeczy licencji z katalogu
SPRZECZNE = re.compile(r"creativecommons\.org/licenses/by-(?:nc|nd|sa)|\bCC[ -]?BY[ -](?:NC|ND|SA)\b|non-?commercial|no ?deriv|share-?alike|all rights reserved|wszelkie prawa zastrzeżone|wszystkie prawa zastrzeżone|niekomercyjn|na tych samych warunkach", re.I)
def sprawdz(wyj, plik, ile, przerwa, jezyk):
    import fitz
    O = W6.ocena(); O = (O[0], O[1] | W6.prywatne(), O[2]); ile = int(ile); odrz = C.Counter(); n = 0; T = time.time() + 60 * float(os.environ.get("CZAS", "95")); naz = os.path.basename(plik).split(".")[0] + "." + jezyk
    f = open(f"{wyj}/{naz}.ok.jsonl", "w", encoding="utf-8")
    for d in map(json.loads, open(plik, encoding="utf-8")):
        if n >= ile or time.time() > T: break
        if d["jezyk"] != jezyk or (d.get("rok") and d["rok"] <= STARE): continue
        time.sleep(float(przerwa)); r = get(d["adres"])
        if r is None or not r.content.startswith(b"%PDF"): odrz["nie pobrano PDF"] += 1; continue
        d.update(L.sumy(r.content))
        if W6.kolizja(d, O): odrz["W6"] += 1; continue
        if L.wpis(d["adres"], d["licencja"], d["autor"], d["tytul"], d["sha256"], d["sha1"])[0] is None: odrz["licencja"] += 1; continue
        try: p = fitz.open(stream=r.content, filetype="pdf"); t = [x.get_text() for x in p]
        except Exception: odrz["PDF uszkodzony"] += 1; continue
        ls = [sum(len(l.strip()) >= 3 for l in x.split("\n")) for x in t]; dobre = sum(len(x) >= 600 for x in t)
        if len(t) < 3 or dobre < .6 * len(t): odrz["skan albo mało tekstu"] += 1; continue
        m = SPRZECZNE.search(re.sub(r"\s+", " ", " ".join(t[:8] + t[-3:])))
        if m: odrz["w pliku inna licencja lub zastrzeżenie praw"] += 1; continue
        cz = re.search(r"creativecommons\.org/licenses/by/|\bCC[ -]?BY\b|Creative Commons Attribution|Uznanie autorstwa", " ".join(t[:8] + t[-3:])); al = " ".join(t[len(t) // 3:len(t) // 3 + 4]).lower()
        ln = "pl" if len(re.findall("[ąęłńśźżó]", al)) > .008 * len(al) else "en" if len(re.findall(r"\b(?:the|of|and|in)\b", al)) > .05 * len(al.split()) else "inny"
        if ln != jezyk: odrz["inny język w pliku"] += 1; continue
        d.update(stron=len(t), stron_z_tekstem=dobre, linii=sum(min(30, x) for x, y in zip(ls, t) if len(y) >= 600), licencja_w_pliku=bool(cz)); f.write(json.dumps(d, ensure_ascii=False) + "\n"); f.flush(); n += 1
    s = dict(przyjete=n, odrzucone=dict(odrz)); json.dump(s, open(f"{wyj}/{naz}.spr.json", "w"), ensure_ascii=False); print(naz, s)


def _nadpisz(p, wiersze):
    with open(p + ".tmp", "w", encoding="utf-8") as f: f.writelines(json.dumps(d, ensure_ascii=False) + "\n" for d in wiersze)
    os.replace(p + ".tmp", p)


def filtruj(kat):
    O = W6.ocena(); O = (O[0], O[1] | W6.prywatne(), O[2])
    for n in sorted(x for x in os.listdir(kat) if x.endswith(".jsonl")):
        with open(f"{kat}/{n}", encoding="utf-8") as f: D = [json.loads(l) for l in f]
        k = [W6.kolizja(d, O) for d in D]; c = C.Counter("zestaw oceny: " + x for x in k if x); print(n, len(D), "→", len(D) - sum(c.values()), dict(c))
        if not c: continue
        _nadpisz(f"{kat}/{n}", [d for d, x in zip(D, k) if not x]); s = f"{kat}/{n.split('.')[0]}.stat.json"
        if n.endswith(".kand.jsonl") and os.path.exists(s):
            with open(s, encoding="utf-8") as f: st = json.load(f)
            st["kandydatow"] = len(D) - sum(c.values()); st["odrzucone_W6"] = dict(C.Counter(st.get("odrzucone_W6", {})) + c)
            with open(s, "w", encoding="utf-8") as f: json.dump(st, f, ensure_ascii=False, indent=1)


def dopisz_sumy(kat, przerwa="1"):
    p = f"{kat}/lista.jsonl"; c = C.Counter()
    with open(p, encoding="utf-8") as f: D = [json.loads(l) for l in f]
    c["było"] = sum(bool(d.get("sha1")) for d in D)
    def jeden(d):
        time.sleep(float(przerwa)); r = get(d["adres"]); return d, r is not None and L.sumy(r.content)
    with ThreadPoolExecutor(3) as ex:                        # 3 naraz, jak przy liczeniu Biblioteki Nauki
        for i, (d, s) in enumerate(ex.map(jeden, [d for d in D if not d.get("sha1")]), 1):
            if not s: c["nie pobrano"] += 1
            elif s["sha256"] != d["sha256"]: c["inny plik niż sprawdzony"] += 1; print("inny plik", d["id"], flush=True)
            else: d["sha1"] = s["sha1"]; c["dopisano"] += 1
            if i % 50 == 0: _nadpisz(p, D); print(i, dict(c), flush=True)
    _nadpisz(p, D); print("sumy", dict(c)); sys.exit(c["było"] + c["dopisano"] != len(D))


def diagnoza(wyj, plik):
    """Dlaczego pliki się nie pobierają: kod odpowiedzi, nagłówki i początek treści trzech adresów."""
    for d in [json.loads(l) for l in open(plik, encoding="utf-8")][:3]:
        try:
            t = time.time(); r = S.get(d["adres"], timeout=60, stream=True); b = next(r.iter_content(300), b"")
            print(r.status_code, round(time.time() - t, 1), "s", r.url[:120], {k: v for k, v in r.headers.items() if k.lower() in ("content-type", "retry-after", "server", "content-length")}, b[:200])
        except requests.RequestException as e: print("wyjątek", str(e)[:200])
        time.sleep(10)


if __name__ == "__main__":
    {"diagnoza": diagnoza, "bn": bn, "oapen": oapen, "gutenberg": gutenberg, "wl": wl, "wikizrodla": wikizrodla, "wikizrodla2": wikizrodla2, "skany_xx": skany_xx, "sprawdz": sprawdz, "filtruj": filtruj, "sumy": dopisz_sumy}[sys.argv[1]](*sys.argv[2:])
