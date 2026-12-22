#!/usr/bin/env python3
"""Dane do modelu struktury tabeli (tabnet2.py) z czterech źródeł w jednej małej postaci.

  bn    <wyj> <minuty>                 nowe tabele z publikacji Biblioteki Nauki (PDF z warstwą tekstu → strona jak ze skanu)
  hf    <wyj> <ptn|fin> <zestaw> <n>   PubTables-1M / FinTabNet.c (CDLA-Permissive-2.0): prawdziwe tabele, dużo bez linii
  stare <wyj> <katalog>                archiwa tabele_* (tabele_wyciag.py, tabele_synt.py)

Wynik: <wyj>/<źródło>_<nazwa>.jpg (szary, dłuższy bok ≤ 1000) + .json: {"H","W","r":[[a,b]…],"c":[[a,b]…],"nr","nc","zr","cz","lin"}
  r, c = pasy separatorów jako ułamki wysokości/szerokości; cz = tr | val | test (z dokumentu, nie z tabeli).
Książki testowe: identyfikatory z dane/{ocena_bn,pominiete_k5,pula_bn}.txt i dane/k5/bn.tsv nie są pobierane, a tabela,
której pola zgadzają się z dane/test_tabel_skroty.txt, odpada z każdego źródła mającego tekst.
"""
import glob, hashlib, io, json, os, random, re, subprocess, sys, tarfile, time
from multiprocessing import Pool
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageFilter

T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
ROOT = os.path.dirname(T)
import tabstrukt as ts
BOK = 1000
HF = "https://huggingface.co/datasets/bsmock/"


def skrot(t):
    t = re.sub(r"\s+", "", str(t)).lower()
    return hashlib.sha1(t.encode()).hexdigest()[:12] if len(t) >= 4 else None


try: TESTOWE = set(open(f"{ROOT}/dane/test_tabel_skroty.txt").read().split())
except OSError: TESTOWE = set()


def testowa(teksty):
    s = {x for x in map(skrot, teksty) if x}
    return len(s & TESTOWE) >= 4 and len(s & TESTOWE) >= 0.4 * len(s)


def czesc(dok):
    h = int(hashlib.md5(dok.encode()).hexdigest(), 16) % 100
    return "test" if h < 6 else "val" if h < 12 else "tr"


def skan(r, im, moc=1.0):
    """Ślady druku i skanowania na szarym obrazie; geometria zostaje (przekos ≤ 0,35°)."""
    pap = int(np.percentile(np.asarray(im), 90))
    if r.random() < 0.5 * moc: im = im.rotate(r.uniform(-.35, .35), resample=Image.BICUBIC, fillcolor=pap)
    if r.random() < 0.12 * moc: im = im.filter(ImageFilter.MinFilter(3))
    if r.random() < 0.6 * moc:
        k = r.uniform(.5, .95); w, h = im.size
        im = im.resize((max(8, int(w * k)), max(8, int(h * k))), Image.BILINEAR).resize((w, h), Image.BICUBIC)
    if r.random() < 0.4 * moc: im = im.filter(ImageFilter.GaussianBlur(r.uniform(.3, 1.0)))
    a = np.asarray(im, np.float32); g = np.random.default_rng(r.randrange(1 << 30))
    if r.random() < 0.35 * moc:                                   # blady druk
        lo = r.uniform(60, 165); a = lo + a * (255 - lo) / 255
    if r.random() < 0.25 * moc:                                   # cień grzbietu albo brzegu
        x = np.linspace(0, 1, a.shape[1])[None]; x = x if r.random() < .5 else 1 - x
        a = a - r.uniform(15, 70) * np.exp(-x / r.uniform(.05, .3))
    if r.random() < 0.10 * moc:                                   # raster tła
        k = r.choice([4, 5, 6, 8]); m = np.zeros(a.shape, bool); m[::k, ::k] = True; m[k // 2::k, k // 2::k] = True
        a = np.where(m, a - r.uniform(30, 90), a)
    if r.random() < 0.7 * moc: a = a + g.normal(0, r.uniform(1.5, 12), a.shape)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def _otw(m, L):
    """Otwarcie morfologiczne poziomym odcinkiem L: zostają tylko przebiegi ≥ L."""
    k = np.cumsum(np.pad(m, ((0, 0), (1, 0))).astype(np.int32), 1); W = m.shape[1]
    if W < L: return np.zeros_like(m)
    e = (k[:, L:] - k[:, :-L]) == L
    d = np.cumsum(np.pad(e, ((0, 0), (L, L))).astype(np.int32), 1)
    return (d[:, L:L + W] - d[:, :W]) > 0


def cele2(js, g, linie=None):
    """Jak ts.cele, ale linie tabeli (także częściowe) znikają z otoczką 2 px, więc pas to cała przerwa między treścią
    obu stron — tak samo przy granicy z linią i bez niej."""
    H, W = g.shape; med = float(np.median(g)); dark = float(np.percentile(g, .5))
    ink = g < min(med - .08, (med + dark) / 2)
    zn = np.median([b - a for a, b in js["rows"]]) if js["rows"] else 40
    def grub(li):
        for _ in range(2):
            q = li.copy(); q[1:] |= li[:-1]; q[:-1] |= li[1:]; q[:, 1:] |= li[:, :-1]; q[:, :-1] |= li[:, 1:]; li = q
        return li
    po, pi = grub(_otw(ink, int(max(30, min(1.5 * zn, .2 * W))))), grub(_otw(ink.T, int(max(30, min(1.2 * zn, .5 * H)))).T)
    if linie is not None: linie += [po, pi]
    li = po | pi
    ink &= ~li
    def os_(el, n, prof, zakr, cel):
        t = np.zeros(n, np.float32); ce = [(a + b) / 2 for a, b in el]
        for i in range(len(el) - 1):
            m = np.ones(cel, bool)
            for c in js["cells"]:
                a, ln = zakr(c)
                if a <= i < a + ln - 1:
                    u, v = (c["box"][0], c["box"][2]) if el is js["rows"] else (c["box"][1], c["box"][3]); m[max(0, int(u)):max(0, int(v))] = False
            if m.sum() >= 4: t = np.maximum(t, ts._pasy(prof(m), [(el[i][1] + el[i + 1][0]) / 2], ce[i:i + 2], n, m.sum() * .002))
        return t
    return (os_(js["rows"], H, lambda m: ink[:, m].sum(1), lambda c: (c["r"], c["rs"]), W),
            os_(js["cols"], W, lambda m: ink[m].sum(0), lambda c: (c["c"], c["cs"]), H))


SPIS = re.compile(r"\s*(rys(unek|\.)|tab(ela|\.)|wykres|schemat|fot|fig(ure|\.)|table|rozdział|chapter)\s*\d", re.I)


def zapisz(wyj, nazwa, im, js, zr, cz, po=None, bez=""):
    """cele z czystego obrazu [im]; zapis obrazu [po] albo [im]; [po] może być funkcją obrazu (zniszczenie).
    [bez]: „h” / „v” — wymaż linie poziome / pionowe (prawdziwa treść, trudniejszy układ)."""
    g = np.asarray(im, np.float32) / 255
    linie = []; rt, ct = cele2(js, g, linie); r, c = ts._runs(rt), ts._runs(ct); H, W = g.shape
    if len(js["rows"]) < 2 or len(js["cols"]) < 2 or not r or not c: return False
    # wzorzec wątpliwy, gdy brakuje pasa dla którejś granicy (granice zlane albo przesunięte)
    if len(r) < 0.9 * (len(js["rows"]) - 1) or len(c) < len(js["cols"]) - 1: return False
    med = np.median(g); ink = g < med - .15
    lin = int((ink.mean(1) > .6).sum() > 0) + 2 * int((ink.mean(0) > .6).sum() > 0)
    if bez:
        a = np.asarray(im).copy(); pap = int(np.percentile(a, 90)); po_, pi_ = linie
        g8 = max(9, int(.25 * np.median([y - x for x, y in js["rows"]]))); po_ = po_ & ~_otw(po_.T, g8).T; pi_ = pi_ & ~_otw(pi_, g8)   # tło nagłówka to nie kreska
        m = (po_ & ~(pi_ if "v" not in bez else np.zeros_like(pi_))) if "h" in bez else np.zeros_like(po_)
        if "v" in bez: m |= pi_ & ~(po_ if "h" not in bez else np.zeros_like(po_))
        a[m] = pap; im = Image.fromarray(a); lin = lin & (0 if "h" in bez else 1) | lin & (0 if "v" in bez else 2)
    o = po(im) if callable(po) else po or im; s = min(1, BOK / max(o.size))
    if s < 1: o = o.resize((max(16, int(o.width * s)), max(16, int(o.height * s))), Image.BILINEAR)
    o.save(f"{wyj}/{zr}_{nazwa}.jpg", quality=88)
    json.dump(dict(H=H, W=W, r=[[round(a / H, 5), round((b + 1) / H, 5)] for a, b in r], c=[[round(a / W, 5), round((b + 1) / W, 5)] for a, b in c],
                   nr=len(js["rows"]), nc=len(js["cols"]), zr=zr, cz=cz, lin=lin), open(f"{wyj}/{zr}_{nazwa}.json", "w"))
    return True


# ───────── archiwa ─────────
def _stary(a):
    jp, wyj = a
    try:
        js = ts.wczytaj(jp)
        if js is None or testowa([c.get("text", "") for c in js["cells"]]): return None
        syn = bool(js.get("synt")); zr = "synt" if syn else "stare"; dok = str(js.get("doc")).split("_")[0]
        cz = czesc(jp) if syn else ({"kontrola": "test"}.get(js.get("podzial")) or ("val" if czesc(dok) == "val" else "tr"))
        im = Image.open(jp[:-5] + ".jpg").convert("L")
        arch = next((x for x in jp.split("/") if x.startswith("tabele_")), "x")
        return zr if zapisz(wyj, re.sub(r"\W", "-", arch + "-" + os.path.basename(jp)[:-5]), im, js, zr, cz) else None
    except Exception: return None


def stare(wyj, src):
    fs = sorted(glob.glob(f"{src}/**/*.json", recursive=True)); n = {}
    with Pool(os.cpu_count()) as p:
        for z in p.imap_unordered(_stary, [(f, wyj) for f in fs], chunksize=32): n[z] = n.get(z, 0) + 1
    print("stare:", n)


# ───────── PubTables-1M, FinTabNet.c ─────────
def voc(x):
    o = {}
    for e in ET.fromstring(x).iter("object"):
        b = e.find("bndbox"); o.setdefault(e.findtext("name"), []).append([float(b.findtext(k)) for k in ("xmin", "ymin", "xmax", "ymax")])
    return o


def _hf(a):
    nazwa, img, xml, wyj, zr, cz = a
    try:
        o = voc(xml); r = random.Random(nazwa); im = Image.open(io.BytesIO(img)).convert("L")
        if not o.get("table") or len(o.get("table row", [])) < 2 or len(o.get("table column", [])) < 2: return None
        t = o["table"][0]; m = r.uniform(0, 14)                    # aplikacja podaje wycinek ciasny, bez marginesu zbioru
        bx = [max(0, int(t[0] - m)), max(0, int(t[1] - m)), min(im.width, int(t[2] + m)), min(im.height, int(t[3] + m))]
        if bx[2] - bx[0] < 60 or bx[3] - bx[1] < 40: return None
        im = im.crop(bx); k = min(3.0, max(1.0, 1100 / max(im.size)))
        if k > 1.2: im = im.resize((int(im.width * k), int(im.height * k)), Image.BICUBIC)
        else: k = 1.0
        P = lambda v, i: (v - bx[i]) * k
        rows = sorted([P(b[1], 1), P(b[3], 1)] for b in o["table row"]); cols = sorted([P(b[0], 0), P(b[2], 0)] for b in o["table column"])
        cells = []
        for b in o.get("table spanning cell", []) + o.get("table projected row header", []):
            y0, y1, x0, x1 = P(b[1], 1), P(b[3], 1), P(b[0], 0), P(b[2], 0)
            ri = [i for i, q in enumerate(rows) if min(y1, q[1]) - max(y0, q[0]) > .5 * (q[1] - q[0])]
            ci = [i for i, q in enumerate(cols) if min(x1, q[1]) - max(x0, q[0]) > .5 * (q[1] - q[0])]
            if ri and ci: cells.append(dict(r=ri[0], c=ci[0], rs=len(ri), cs=len(ci), box=[x0, y0, x1, y1]))
        return zr if zapisz(wyj, nazwa, im, dict(rows=rows, cols=cols, cells=cells), zr, cz, skan(r, im)) else None
    except Exception: return None


def _strumien(url):
    p = subprocess.Popen(["curl", "-sSL", "--retry", "5", url], stdout=subprocess.PIPE)
    return p, tarfile.open(fileobj=p.stdout, mode="r|gz")


def hf(wyj, zb, zestaw, n):
    n = int(n); cz = {"train": "tr", "val": "val", "test": "test"}[zestaw.split("-")[0]]; t0 = time.time()
    if zb == "ptn":
        Z = {"train": "Train", "val": "Val", "test": "Test"}[zestaw]
        a_url = HF + f"pubtables-1m/resolve/main/PubTables-1M-Structure_Annotations_{Z}.tar.gz"
        b_url = HF + f"pubtables-1m/resolve/main/PubTables-1M-Structure_Images_{Z}.tar.gz"
        p, tf = _strumien(a_url); ann = {}; ile = n * 2
        for m in tf:
            if m.name.endswith(".xml") and int(hashlib.md5(os.path.basename(m.name).encode()).hexdigest(), 16) % 4 == 0:
                ann[os.path.basename(m.name)[:-4]] = tf.extractfile(m).read()
        p.kill(); print("adnotacji", len(ann), f"{time.time() - t0:.0f} s", flush=True)
        def pary():
            p, tf = _strumien(b_url)
            for m in tf:
                if ok >= n: break
                k = os.path.splitext(os.path.basename(m.name))[0]
                if m.isfile() and k in ann: yield k, tf.extractfile(m).read(), ann[k], wyj, zb, cz
            p.kill()
    else:   # jedno archiwum: images/ i train|val|test/ w dowolnej kolejności
        def pary():
            p, tf = _strumien(HF + "FinTabNet.c/resolve/main/FinTabNet.c-Structure.tar.gz"); im, an = {}, {}; ile = {"tr": n, "val": max(20, n // 20), "test": max(20, n // 15)}
            for m in tf:
                if ok >= n or ile["tr"] <= 0: break   # limit zebrany: nie czytaj reszty archiwum (22.12: 150 min i utrata danych)
                if not m.isfile(): continue
                k, e = os.path.splitext(os.path.basename(m.name))
                if int(hashlib.md5(k.encode()).hexdigest(), 16) % 3: continue
                if e in (".jpg", ".png"): im[k] = tf.extractfile(m).read()
                elif e == ".xml": an[k] = (tf.extractfile(m).read(), "test" if "/test/" in m.name else "val" if "/val/" in m.name else "tr")
                if k in im and k in an:
                    x, c = an.pop(k); b = im.pop(k); ile[c] -= 1
                    if ile[c] >= 0: yield k, b, x, wyj, zb, c
            p.kill()
    k = {}; ok = 0
    with Pool(os.cpu_count()) as pool:
        def ogr():
            for i, x in enumerate(pary()):
                if ok >= n: return
                yield x
        for z in pool.imap_unordered(_hf, ogr(), chunksize=8):
            k[z] = k.get(z, 0) + 1; ok += z is not None
            if ok % 2000 == 0 and z: print(ok, f"{time.time() - t0:.0f} s", flush=True)
    print(zb, zestaw, k, f"{time.time() - t0:.0f} s")


# ───────── Biblioteka Nauki ─────────
def bn(wyj, minuty):
    import fitz
    P = f"{wyj}/_pomin.txt"; ids = set()
    for f in ("ocena_bn.txt", "pominiete_k5.txt", "pula_bn.txt", "k5/bn.tsv"):
        ids |= set(re.findall(r"oai:bibliotekanauki\.pl:\d+", open(f"{ROOT}/dane/{f}", encoding="utf-8").read()))
    open(P, "w").write("\n".join(sorted(ids))); print("wykluczonych publikacji:", len(ids))
    os.environ.update(POMIN=P, OUT=wyj, OAI_START="losowy", CZAS=str(minuty), RUNDA=os.environ.get("RUNDA", "70"))
    import k5_pobierz as k5
    k5.OUT = wyj; sh = k5.SHARD; t_end = time.time() + 60 * float(minuty); r = random.Random(900 + sh)
    kand = []
    for kind in ("books", "articles"): kand += k5.harvest(kind, 1500)
    kand = [c for c in kand if c["id"] not in ids]; r.shuffle(kand); print("kandydatów:", len(kand), flush=True)
    dok = tab = odp = 0; slowa = []
    for c in kand:
        if time.time() > t_end: break
        q = k5.get(next((u for u in c["urls"] if ".pdf" in u.lower()), c["urls"][0]))
        if q is None or not q.content.startswith(b"%PDF") or len(q.content) > 60_000_000: continue
        try: d = fitz.open(stream=q.content, filetype="pdf")
        except Exception: continue
        dok += 1; ile = 0; strony = list(range(d.page_count)); r.shuffle(strony); t1 = time.time()
        for pn in strony[:80]:
            if ile >= 8 or time.time() - t1 > 45: break
            try:
                pg = d[pn]; tx = pg.get_text()
                if len(slowa) < 200000: slowa += re.findall(r"[^\W\d_]{2,18}", tx)
                if len(pg.get_drawings()) < 3 or len(tx) < 80: continue
                tabs = pg.find_tables().tables
            except Exception: continue
            for ti, t in enumerate(tabs):
                try:
                    if t.row_count < 2 or t.col_count < 2: continue
                    tr_ = t.extract()
                    # kilka wierszy liczb w jednym polu (brak linii między nimi): wzorzec z linii pomija prawdziwe wiersze
                    if any(sum(len(q := str(x).strip().split("\n")) >= 3 and sum(bool(re.search(r"\d", y)) and len(y) < 14 for y in q) >= 3 for x in w if x) >= 2 for w in tr_): odp += 1; continue
                    dane = [x for w in tr_ for x in w if x is not None]; pelne = [x for x in dane if str(x).strip()]
                    if len(pelne) < .3 * t.row_count * t.col_count or testowa(pelne): odp += 1; continue
                    if sum(bool(re.search(r"(\.\s?){4,}|…{2,}|_{6,}", str(x))) for x in pelne) > .3 * len(pelne): continue
                    if t.col_count <= 3 and sum(bool(SPIS.match(str(x))) for x in pelne) > .3 * t.row_count: continue   # spis rysunków
                    kier = [abs(l["dir"][0]) < .5 for b in pg.get_text("dict", clip=fitz.Rect(t.bbox))["blocks"] for l in b.get("lines", [])]
                    if sum(kier) > .4 * max(1, len(kier)): continue                                    # tabela bokiem — aplikacja obraca ją przed odczytem
                    dpi = r.choice([200, 250, 300]); s = dpi / 72; m = r.uniform(0, 10)
                    cl = fitz.Rect(t.bbox) + (-m / s, -m / s, m / s, m / s); cl &= pg.rect
                    px = pg.get_pixmap(dpi=dpi, clip=cl, colorspace=fitz.csGRAY)
                    im = Image.frombytes("L", (px.width, px.height), px.samples)
                    if min(im.size) < 60: continue
                    X = lambda v: v * s - px.x; Y = lambda v: v * s - px.y
                    rows = [[Y(w.bbox[1]), Y(w.bbox[3])] for w in t.rows]; kx = {}; cells = []
                    for ri, w in enumerate(t.rows):
                        for ci, b in enumerate(w.cells):
                            if b is None: continue
                            cs = rs = 1
                            while ci + cs < t.col_count and w.cells[ci + cs] is None and b[2] > w.bbox[0] and cs < t.col_count: cs += 1
                            while ri + rs < t.row_count and t.rows[ri + rs].cells[ci] is None: rs += 1
                            if cs == 1: kx.setdefault(ci, []).append((b[0], b[2]))
                            if cs > 1 or rs > 1: cells.append(dict(r=ri, c=ci, rs=rs, cs=cs, box=[X(b[0]), Y(b[1]), X(b[2]), Y(b[3])]))
                    if len(kx) < t.col_count: continue
                    cols = [[X(float(np.median([a for a, _ in kx[i]]))), X(float(np.median([b for _, b in kx[i]])))] for i in range(t.col_count)]
                    if any(cols[i][0] >= cols[i + 1][0] for i in range(len(cols) - 1)): continue
                    n = f"{sh}-{c['id'].split(':')[-1]}-{pn}-{ti}"
                    if zapisz(wyj, n, im, dict(rows=rows, cols=cols, cells=cells), "bn", czesc(c["id"]), lambda q: skan(r, q),
                              r.choices(["", "h", "hv", "v"], [50, 28, 15, 7])[0] if czesc(c["id"]) == "tr" else ""): tab += 1; ile += 1
                except Exception: odp += 1
        d.close()
        if dok % 25 == 0: print(f"publikacji {dok}, tabel {tab}, odrzuconych {odp}", flush=True)
    print(f"KONIEC bn {sh}: publikacji {dok}, tabel {tab}, odrzuconych {odp}")
    os.remove(P)
    # sztuczne z tym samym słownictwem — nowe układy (tabele_synt.py: tylko pionowe linie, scalenia w pionie, komórki wielowierszowe)
    ns = int(os.environ.get("SYNT", "0"))
    if ns and len(set(slowa)) > 200:
        import tabele_synt as sy
        k = 0; fts = sy.fonty()
        for i in range(ns):
            try:
                im, js = sy.generuj(r, slowa, "pl", fts, f"n{sh}_{i}")
                k += zapisz(wyj, f"n{sh}-{i}", im, js, "synt", czesc(f"n{sh}-{i}"))
            except Exception: pass
        print("sztucznych:", k)


if __name__ == "__main__":
    os.makedirs(sys.argv[2], exist_ok=True)
    {"bn": bn, "hf": hf, "stare": stare}[sys.argv[1]](*sys.argv[2:])
