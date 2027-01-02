#!/usr/bin/env python3
"""Korpus K4 — prawdziwe skany książek z Wikiźródeł (pl + en) z wzorcem korekty.

Uruchamiane w GitHub Actions (sieć), wynik: k4.tar z katalogami dokumentów:
  docs/<ID>/pNNN.jpg  — strony skanu (miniatura Commons, szer. ≤ 2400 px)
  docs/<ID>/strony.json — dla każdej strony: tytuł, jakość korekty (3 = skorygowana, 4 = uwierzytelniona),
                          tekst wzorca (akapity), przypisy, czy jest tabela (komórki), nagłówki (h)
  docs/<ID>/meta.json — książka, język, rodzaj (probka = 2×2 strony, ciag = kolejne strony)
Tylko strony skorygowane albo uwierzytelnione; okładki i strony bez tekstu pomijane.

Zmienne: N_PL, N_EN (książek-próbek), C_PL, C_EN (książek-ciągów), CIAG (stron w ciągu), CZAS (minuty).
"""
import functools, os, re, sys, json, time, random, html
import requests
from bs4 import BeautifulSoup
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import licencje, rozlacznosc

# Podpis z kontaktem, jak wymagają zasady Wikimediów; zgoda właściciela 1.01.2027, tylko dla serwisów Wikimediów
UA = {"User-Agent": f"konwerter-korpus/1.0 (https://github.com/miixtom/konwerter-korpus) python-requests/{requests.__version__}"}
S = requests.Session(); S.headers.update(UA)
OUT = os.environ.get("OUT", "k4")
T_END = time.time() + 60 * float(os.environ.get("CZAS", "95"))
R = random.Random(int(os.environ.get("ZIARNO", "2711")))
POMIN = set(open(os.environ["POMIN"], encoding="utf-8").read().split("\n")) if os.environ.get("POMIN") else set()
SITES = {"pl": "https://pl.wikisource.org/w/api.php", "en": "https://en.wikisource.org/w/api.php"}
SKIP = re.compile(r"(?i)dziennik|gazeta|tygodnik|kurier|kurjer|przegląd|journal|magazine|gazette|review|newspaper|"
                  r"times|herald|monthly|weekly|kalendarz|almanach|encyklopedia|słownik|encyclop|dictionary|"
                  r"\.(jpg|png|tif)", re.I)


def api(lang, **p):
    p.setdefault("format", "json"); p.setdefault("formatversion", "2")
    for a in range(5):
        try:
            r = S.post(SITES[lang], data=p, timeout=60) if p.get("action") == "parse" else S.get(SITES[lang], params=p, timeout=60)
            if r.status_code == 429 or r.status_code >= 500: time.sleep(5 * (a + 1)); continue
            return r.json()
        except Exception as e:
            time.sleep(3 * (a + 1))
    return {}


def namespaces(lang):
    # wiele shardów startuje naraz — API bywa chwilowo odmowne (limit/maxlag): ponawianie do ~10 min
    for a in range(20):
        j = api(lang, action="query", meta="siteinfo", siprop="namespaces")
        if "query" in j: break
        time.sleep(min(60, 10 + 10 * a))
    ns = j["query"]["namespaces"]
    page = idx = None
    for k, v in ns.items():
        if v.get("canonical") == "Page": page = int(k)
        if v.get("canonical") == "Index": idx = int(k)
    return page, idx


def all_indexes(lang, ns_idx, limit=int(os.environ.get("LIMIT_IDX", "60000"))):
    out = []; cont = {}
    while len(out) < limit:
        j = api(lang, action="query", list="allpages", apnamespace=ns_idx, aplimit=500, **cont)
        out += [p["title"] for p in j.get("query", {}).get("allpages", [])]
        if "continue" not in j: break
        cont = {"apcontinue": j["continue"]["apcontinue"]}
    return out


def index_pages(lang, title):
    j = api(lang, action="query", list="proofreadpagesinindex", prppiititle=title, prppiiprop="ids|title")
    return [p["title"] for p in j.get("query", {}).get("proofreadpagesinindex", [])]


def qualities(lang, titles):
    q = {}
    for i in range(0, len(titles), 50):
        j = api(lang, action="query", prop="proofread", titles="|".join(titles[i:i + 50]))
        for p in j.get("query", {}).get("pages", []):
            if "proofread" in p: q[p["title"]] = p["proofread"]["quality"]
    return q


def contents(lang, titles):
    c = {}
    for i in range(0, len(titles), 50):
        j = api(lang, action="query", prop="revisions", rvprop="content", rvslots="main", titles="|".join(titles[i:i + 50]))
        for p in j.get("query", {}).get("pages", []):
            try: c[p["title"]] = p["revisions"][0]["slots"]["main"]["content"]
            except Exception: pass
    return c


NOINC = re.compile(r"<noinclude>.*?</noinclude>", re.S)


def render(lang, title, body):
    j = api(lang, action="parse", title=title, text=body + "\n<references/>", contentmodel="wikitext", prop="text",
            disablelimitreport=1, disableeditsection=1)
    return j.get("parse", {}).get("text", "")


def to_gt(h):
    """HTML strony → akapity, przypisy, tabele, nagłówki."""
    soup = BeautifulSoup(h, "html.parser")
    for t in soup(["style", "script"]): t.decompose()
    fns = []
    for ol in soup.select("ol.references, div.reflist, div.mw-references-wrap"):
        for li in ol.select("li"):
            for b in li.select("span.mw-cite-backlink, a[href^='#cite_ref']"): b.decompose()
            t = li.get_text(" ", strip=True)
            if t: fns.append(t)
        ol.decompose()
    for s in soup.select("sup.reference"): s.decompose()
    tabs = []
    for tb in soup.select("table"):
        rows = []
        for tr in tb.select("tr"):
            cells = [c.get_text(" ", strip=True) for c in tr.select("th, td")]
            if any(cells): rows.append(cells)
        # tabela układowa (jedna kolumna, wiersz) — nie tabela danych
        if len(rows) >= 2 and max(len(r) for r in rows) >= 2: tabs.append(rows)
    heads = [x.get_text(" ", strip=True) for x in soup.select("h1, h2, h3, h4")]
    for br in soup.select("br"): br.replace_with("\n")
    txt = soup.get_text("\n")
    paras = []
    for blk in re.split(r"\n\s*\n", txt):
        b = re.sub(r"\s+", " ", blk).strip()
        if b: paras.append(b)
    return paras, fns, tabs, heads


def thumb(lang, file_title, n, w0=None):
    j = api(lang, action="query", prop="imageinfo", titles=file_title, iiprop="url|size", iiurlwidth=2400,
            iiurlparam=f"page{n}-2400px")
    try:
        ii = j["query"]["pages"][0]["imageinfo"][0]
    except Exception:
        return None, None
    w = ii.get("width", 0)
    if w and w < 2400:
        j = api(lang, action="query", prop="imageinfo", titles=file_title, iiprop="url|size", iiurlwidth=w, iiurlparam=f"page{n}-{w}px")
        try: ii = j["query"]["pages"][0]["imageinfo"][0]
        except Exception: return None, None
    return ii.get("thumburl"), ii.get("width", 0)


POBIERACZ = None                                             # magazyn.Pobieracz: tylko potrzebne strony, w tempie serwera; brak = cały plik jak dawniej


def original(lang, file_title, sha1=None):
    j = api(lang, action="query", prop="imageinfo", titles=file_title, iiprop="url|size|mime|sha1")
    try: ii = j["query"]["pages"][0]["imageinfo"][0]
    except Exception: return None, 0
    if sha1 and ii.get("sha1") != sha1: raise ValueError("suma skanu inna niż na liście")
    return ii.get("url"), ii.get("size", 0)


def render_pages(lang, file, ns_list, sha1=None):
    """Oryginał DjVu/PDF z Commons (plik z CDN, bez limitów miniatur) → strony JPEG (szer. ≤ 2600 px)."""
    import subprocess, tempfile
    from PIL import Image
    url, size = original(lang, "File:" + file, sha1)
    if not url or size > 250_000_000: DIAG.append(f"brak oryginału {file} {size}"); return None
    data = None if POBIERACZ else get(url)
    if not data and not POBIERACZ: return None
    out = []
    with tempfile.TemporaryDirectory() as t:
        src = f"{t}/src" + (".djvu" if file.lower().endswith(".djvu") else ".pdf")
        if POBIERACZ:
            import magazyn; nr = magazyn.pobierz_strony(POBIERACZ, url, size, ns_list, src)
        else: open(src, "wb").write(data); nr = {n: n for n in ns_list}
        for n in (nr[x] for x in ns_list):
            if src.endswith(".djvu"):
                r = subprocess.run(["ddjvu", "-format=tiff", f"-page={n}", src, f"{t}/p.tif"], capture_output=True, timeout=300)
                f = f"{t}/p.tif"
            else:
                r = subprocess.run(["pdftoppm", "-f", str(n), "-l", str(n), "-r", "300", "-png", "-singlefile", src, f"{t}/p"], capture_output=True, timeout=300)
                f = f"{t}/p.png"
            if r.returncode != 0 or not os.path.exists(f):
                DIAG.append(f"render {n} rc={r.returncode} {r.stderr[-200:]!r}"); return None
            im = Image.open(f); im.load()
            if im.mode not in ("L", "RGB"): im = im.convert("RGB")
            if im.width > 2600: im = im.resize((2600, int(im.height * 2600 / im.width)), Image.LANCZOS)
            if im.width < 1000:
                DIAG.append(f"wąski {im.width}")
                if POBIERACZ: raise ValueError("wąski skan")
                return None
            import io; b = io.BytesIO(); im.save(b, "JPEG", quality=90); out.append((b.getvalue(), im.width))
            os.remove(f)
    return out


def prawa(lang, file_title):
    """(licencja, autor, tytuł) skanu z opisu pliku (Commons). Brak opisu = brak licencji = odrzucenie."""
    j = api(lang, action="query", prop="imageinfo", titles=file_title, iiprop="extmetadata")
    try: em = j["query"]["pages"][0]["imageinfo"][0]["extmetadata"]
    except Exception: return "", "", ""
    t = lambda k: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(em.get(k, {}).get("value", ""))))).strip()
    return t("LicenseShortName"), t("Artist"), t("ObjectName")


DIAG = []
def get(url):
    for a in range(6):
        try:
            r = S.get(url, timeout=300)
            if r.status_code == 200 and len(r.content) > 5000: return r.content
            DIAG.append(f"HTTP {r.status_code} {len(r.content)} {url[:120]}")
            if r.status_code in (429, 503): time.sleep(10 * (a + 1)); continue
            return None
        except Exception as e:
            DIAG.append(f"wyjątek {str(e)[:100]} {url[:100]}")
            time.sleep(5 * (a + 1))
    return None


@functools.lru_cache(64)
def stan_korekty(lang, idx_title):
    """Strony ze środka książki i jakość ich korekty; zapamiętane, bo ten sam tytuł bywa pytany o kilka układów stron z rzędu."""
    pages = index_pages(lang, idx_title)
    if len(pages) < 12: return [], {}
    mid = pages[int(len(pages) * 0.12):int(len(pages) * 0.92)]; return mid, qualities(lang, mid)


def book(lang, idx_title, kind, n_need, page_ns_prefix):
    mid, q = stan_korekty(lang, idx_title)
    if not mid: return None
    good = [t for t in mid if q.get(t, 0) >= 3]
    if len(good) < n_need + 2: return None
    gs = set(good)
    if kind == "probka":
        # 2 pary kolejnych stron (rozkład w książce: pierwsza i druga połowa)
        pairs = [(mid[i], mid[i + 1]) for i in range(len(mid) - 1) if mid[i] in gs and mid[i + 1] in gs]
        if len(pairs) < 2: return None
        rr = random.Random(hash(idx_title) & 0xffff)
        a = rr.choice(pairs[: max(1, len(pairs) // 2)])
        later = [p for p in pairs if mid.index(p[0]) > mid.index(a[1]) + 1]
        if not later: return None
        b = rr.choice(later)
        sel = [a[0], a[1], b[0], b[1]]
    elif kind == "pary":
        # n_need stron: pary kolejnych stron, po jednej z każdego równego odcinka książki; losowanie z nazwy, więc powtarzalne
        import hashlib
        rr = random.Random(hashlib.md5(idx_title.encode()).hexdigest()); k = n_need // 2; sel = []
        for j in range(k):
            od = mid[len(mid) * j // k:len(mid) * (j + 1) // k]; P = [(od[i], od[i + 1]) for i in range(len(od) - 1) if od[i] in gs and od[i + 1] in gs]
            if P: sel += rr.choice(P)
        if len(sel) < 4: return None
    else:
        runs = []; cur = []
        for t in mid:
            if t in gs: cur.append(t)
            else:
                if len(cur) >= n_need: runs.append(cur)
                cur = []
        if len(cur) >= n_need: runs.append(cur)
        if not runs: return None
        rr = random.Random(hash(idx_title) & 0xffff)
        r = rr.choice(runs); s0 = rr.randint(0, len(r) - n_need); sel = r[s0:s0 + n_need]
    cont = contents(lang, sel)
    out = []
    for t in sel:
        body = NOINC.sub("", cont.get(t, "")).strip()
        if len(re.sub(r"\W", "", body)) < 300:               # pusta / ilustracja
            if kind == "pary": continue                     # przy wielu stronach odpada sama strona, nie książka
            return None
        paras, fns, tabs, heads = to_gt(render(lang, t, body))
        if sum(len(p) for p in paras) < 300:
            if kind == "pary": continue
            return None
        m = re.match(r".*?:(.*)/(\d+)$", t)
        if not m: return None
        out.append(dict(title=t, file=m.group(1), n=int(m.group(2)), quality=q.get(t), paras=paras, fns=fns, tabs=tabs, heads=heads,
                        wiki=body[:20000]))
    return out if len(out) >= min(4, n_need) else None


def main():
    import threading, hashlib
    from concurrent.futures import ThreadPoolExecutor
    lang = os.environ["LANG_K4"]; shard = int(os.environ.get("SHARD", "0")); nsh = int(os.environ.get("NSHARD", "1"))
    want = {"probka": int(os.environ.get("N", "110")), "ciag": int(os.environ.get("C", "6"))}
    ciag = int(os.environ.get("CIAG", "24")); tag = os.environ.get("TAG", "a")
    os.makedirs(f"{OUT}/docs", exist_ok=True)
    made = {"probka": 0, "ciag": 0}; busy = {"probka": 0, "ciag": 0}
    lock = threading.Lock(); log = open(f"{OUT}/log.txt", "a"); seen_auth = {}; tries = [0]; fails = [0]
    rej = licencje.Rejestr(f"{OUT}/zrodla.jsonl"); ocena = rozlacznosc.ocena()
    pns, ins = namespaces(lang)
    idx = [t for t in all_indexes(lang, ins) if (t.endswith(".djvu") or t.endswith(".pdf")) and not SKIP.search(t)
           and t not in POMIN and int(hashlib.md5(t.encode()).hexdigest(), 16) % nsh == shard]
    R.shuffle(idx)
    print(lang, shard, "indeksów:", len(idx), flush=True); log.write(f"{lang} {shard} indeksów {len(idx)}\n")
    it_iter = iter(idx)

    def worker():
        while time.time() < T_END:
            with lock:
                # ciąg tylko co 4. próbę (ciągów 24 skorygowanych stron jest mało — wcześniej blokowały wszystkie wątki)
                tries[0] += 1
                need_c = made["ciag"] + busy["ciag"] < want["ciag"]; need_p = made["probka"] + busy["probka"] < want["probka"]
                kind = "ciag" if need_c and (tries[0] % 4 == 0 or not need_p) else ("probka" if need_p else None)
                if kind is None: return
                if tries[0] % 50 == 0: print("próby", tries[0], "zrobione", dict(made), "odrzucone", fails[0], flush=True)
                it = next(it_iter, None)
                if it is None: return
                auth = re.split(r" - |_-_|,", it.split(":", 1)[1])[0].strip().lower()[:40]
                if seen_auth.get(auth, 0) >= int(os.environ.get("NA_AUTORA", "2")): continue
                seen_auth[auth] = seen_auth.get(auth, 0) + 1; busy[kind] += 1
            ok = False
            try:
                plik = "File:" + it.split(":", 1)[1]; lic, aut, tyt = prawa(lang, plik); kod, powod = licencje.ocen(lic)
                if rozlacznosc.kolizja(dict(indeks=it, tytul=it.split(":", 1)[1].rsplit(".", 1)[0]), ocena): kod, powod = None, "zestaw oceny"
                if kod is None:
                    with lock: rej.odrzucone[powod] += 1; fails[0] += 1; busy[kind] -= 1; seen_auth[auth] -= 1
                    continue
                pages = book(lang, it, kind, ciag if kind == "ciag" else 4, pns)
                if not pages and kind == "ciag":
                    with lock:
                        sw = made["probka"] + busy["probka"] < want["probka"]
                        if sw: busy["ciag"] -= 1; busy["probka"] += 1; kind = "probka"
                    if kind == "probka": pages = book(lang, it, kind, 4, pns)
                if not pages:
                    with lock: fails[0] += 1
                if pages:
                    r = render_pages(lang, pages[0]["file"], [p["n"] for p in pages])
                    imgs = None
                    if r and len(r) == len(pages):
                        imgs = [x[0] for x in r]
                        for p, x in zip(pages, r): p["szer"] = x[1]
                    if imgs:
                        # suma obrazów użytych stron: oryginał bywa większy niż 100 MB i nie zostaje na dysku
                        adres = f"https://{lang}.wikisource.org/wiki/" + it.replace(" ", "_")
                        with lock: jest = rej.dodaj(adres, lic, aut or auth, tyt or it, b"".join(imgs), id=it, suma_z="obrazy użytych stron", strony=[p["n"] for p in pages])
                        if not jest: raise ValueError("rejestr licencji: " + str(dict(rej.odrzucone)))
                        with lock:
                            made[kind] += 1; k = made[kind]
                        ID = f"B{'c' if kind == 'ciag' else ''}{tag}{k:03d}_{lang}"
                        D = f"{OUT}/docs/{ID}"; os.makedirs(D, exist_ok=True)
                        for i, img in enumerate(imgs, 1): open(f"{D}/p{i:03d}.jpg", "wb").write(img)
                        json.dump(pages, open(f"{D}/strony.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
                        json.dump(dict(id=ID, jezyk=lang, rodzaj=kind, indeks=it, autor=aut or auth, licencja=lic, strony=len(pages),
                                       tabele=sum(len(p["tabs"]) for p in pages), przypisy=sum(len(p["fns"]) for p in pages)),
                                  open(f"{D}/meta.json", "w", encoding="utf-8"), ensure_ascii=False)
                        print(ID, it, len(pages), flush=True); ok = True
                    else:
                        with lock: log.write(f"bez obrazu {it}\n")
            except Exception as e:
                with lock: log.write(f"BŁĄD {it}: {e}\n")
            with lock:
                busy[kind] -= 1
                if not ok: seen_auth[auth] -= 1

    with ThreadPoolExecutor(int(os.environ.get("WATKI", "8"))) as ex:
        for _ in range(int(os.environ.get("WATKI", "8"))): ex.submit(worker)
    print("\n".join(DIAG[:40]), flush=True)
    print("licencje:", dict(rej.przyjete), "odrzucone:", dict(rej.odrzucone), flush=True)
    print("gotowe:", made, "prób", tries[0], "odrzuconych", fails[0], flush=True); log.write(f"gotowe {made}\n")


if __name__ == "__main__":
    main()
