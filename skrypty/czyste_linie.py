#!/usr/bin/env python3
"""Linie OCR z czystych źródeł: dokumenty z dane/czyste → wycinki linii + prawdziwy tekst (warstwa PDF albo korekta Wikiźródeł).

  python3 czyste_linie.py nowe <pl|en> <shard> <shardów> <katalog>    Biblioteka Nauki, lista.jsonl (CC BY, sumy sprawdzane)
  python3 czyste_linie.py stare <pl|en> <shard> <shardów> <katalog>   Wikiźródła, wikizrodla.kand.jsonl (licencja czytana ponownie)
Zmienne: OFIC (katalog z OFICJALNYM modelem eng/pol; nasze modele nie biorą udziału), KSIAZEK, MAXLINII (na stronę), CZAS (min), ILE (próba),
 LISTA (plik listy Wikiźródeł), STRON (stron z książki; 4 = dwie pary jak w rundzie 1, więcej = pary rozłożone po całej książce).
Wynik: <katalog>/linie/{trening,dobor,test}/*.jpg + .gt.txt, zrodla.jsonl (rejestr), odrzucone.json (liczby według powodu).
Podział według dokumentu (tomy tego samego dzieła razem), nigdy według linii.
"""
import collections, difflib, functools, glob, hashlib, json, os, random, re, shutil, subprocess, sys, threading, time, unicodedata
from concurrent.futures import ThreadPoolExecutor
SK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SK)
import licencje, magazyn, rozlacznosc
CZ = os.path.join(SK, "..", "dane", "czyste")
ODRZ = collections.Counter()
T_END = time.time() + 60 * float(os.environ.get("CZAS", "240"))


def md(t): return int(hashlib.md5(t.encode()).hexdigest(), 16)


def grupa(d):
    """Klucz podziału. Wikiźródła: autor + tytuł bez numeru tomu, więc tomy jednego dzieła trafiają do tej samej części."""
    if d["zrodlo"] != "Wikiźródła": return d["id"]
    t = re.sub(r"\b(?:t|tom|vol|volume|part|cz|część|v)\b|\b[ivxl]+\b|\d+", " ", rozlacznosc.tyt(d["tytul"]))
    return " ".join(t.split()) or d["id"]


@functools.lru_cache(None)
def dobor2():
    """Stare książki użyte do oceny drugiej krótkiej próby: odtąd nigdy w treningu, także inne tomy tego dzieła."""
    return {grupa(json.loads(l)) for l in open(f"{CZ}/dobor_stare2.jsonl", encoding="utf-8")}


@functools.lru_cache(None)
def rozstrz():
    """Dzieła zamrożone dla próby rozstrzygającej: nigdy więcej w zbieraniu linii."""
    f = f"{CZ}/rozstrz_stare.jsonl"; return {grupa(json.loads(l)) for l in open(f, encoding="utf-8")} if os.path.exists(f) else set()


@functools.lru_cache(None)
def xx():
    """Prawdziwe skany z lat 1930–1995 do sprawdzianu (skany_xx): nigdy w treningu, także inne tomy."""
    f = f"{CZ}/skany_xx.kand.jsonl"; return {grupa(json.loads(l)) for l in open(f, encoding="utf-8")} if os.path.exists(f) else set()


POSPOLITE = set("the a an of and in to on for by w i z na do o vol volume part tom t cz część book no number series new ser".split())
def luzny(d):
    """Klucz dzieła odporny na „The”, numery i kolejność wyrazów: „Johnson - Rambler 3” = „Johnson - The Rambler 1”. Przekład na inny język to inny tekst. Tylko do blokady odłożonych dzieł, nie do podziału."""
    return d.get("jezyk", "") + ": " + " ".join(sorted({w for w in re.sub(r"[\W\d_]+", " ", d["tytul"].lower()).split() if w not in POSPOLITE and not re.fullmatch("[ivxlc]+", w)}) or [d["id"]])


@functools.lru_cache(None)
def odlozone_luzne():
    """Luźne klucze dzieł do próby rozstrzygającej, bez wyłączonych z niej."""
    bez = set(open(f"{CZ}/rozstrz_wylaczone.txt", encoding="utf-8").read().split()); return {luzny(d) for d in map(json.loads, open(f"{CZ}/rozstrz_stare.jsonl", encoding="utf-8")) if d["dok"] not in bez}


def podzial(d):
    if grupa(d) in dobor2() or grupa(d) in xx(): return "dobor"
    m = md("podzial1:" + grupa(d)) % 100
    return "test" if m < 11 else "dobor" if m < 16 else "trening"


def lekkie(dok):
    """Które dokumenty (część a/b/c publikacji) dostają lekkie psucie skanu: 65%. Z nazwy, więc pomiar odtworzy podział bez metadanych."""
    return md("psucie1:" + dok) % 100 < 65


def psuj_lekko(img, rr):
    """Lekki skan: mały szum, rozmycie i przekos, JPEG 70–92, bez cieni i przebitki (te są w k5_pobierz.degrade, pozostałe 35%)."""
    import io, numpy as np; from PIL import Image, ImageFilter
    a = np.asarray(img.convert("L")).astype(np.float32); lo = rr.uniform(0, 30); a = lo + a * (rr.uniform(240, 255) - lo) / 255
    a = np.clip(a + np.random.default_rng(rr.randrange(1 << 30)).normal(0, rr.uniform(0.5, 3), a.shape), 0, 255); im = Image.fromarray(a.astype(np.uint8))
    if rr.random() < 0.4: im = im.filter(ImageFilter.GaussianBlur(rr.uniform(0.2, 0.5)))
    kat = rr.uniform(-0.6, 0.6); im = im.rotate(kat, resample=Image.BICUBIC, expand=False, fillcolor=255); b = io.BytesIO(); im.save(b, "JPEG", quality=rr.randint(70, 92))
    return Image.open(io.BytesIO(b.getvalue())), dict(kat=round(kat, 2), lekkie=1)


ZEPSUTE = re.compile(r"[\ue000-\uf8ff\ufffd\x00-\x08\x0b-\x1f]|\(cid:|[³¹¿](?=[^\W\d_])|[^\W\d_][¿¹£¥](?=\s|$)")   # zły zapis znaków w PDF („¹” = „ą”)


def norm(t):
    t = unicodedata.normalize("NFC", re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", t).replace("\u00a0", " ").replace("\u2011", "-").replace("\u2010", "-"))
    return re.sub(r"\s+", " ", t).strip()


def odczyt(f, lang):
    r = subprocess.run(["tesseract", f, "-", "--psm", "7", "--tessdata-dir", os.environ["OFIC"], "-l", lang], capture_output=True, text=True,
                       env=dict(os.environ, OMP_THREAD_LIMIT="1"))
    if r.returncode: raise SystemExit("tesseract: " + r.stderr[-300:])      # brak modelu odrzuciłby po cichu wszystkie linie
    return " ".join(r.stdout.split())


_SKLEJ = str.maketrans({"–": "-", "—": "-", "−": "-", "’": "'", "‘": "'", "“": '"', "”": '"', "„": '"', "«": '"', "»": '"'})
def plaski(t):
    t = t.translate(_SKLEJ).replace("ł", "l").replace("Ł", "L").replace("…", "...")
    return "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c)).replace(" ", "").lower()


def sprawdz_linie(kat, lang):
    """Zgodność tekstu z obrazem. Odczyt oficjalnym modelem służy TYLKO do odrzucenia linii, nigdy nie zmienia wzorca. Próg jest luźny
    (podobieństwo bez ogonków 0,6), żeby nie wyrzucać linii trudnych; cały dokument odpada, gdy zła jest co trzecia linia."""
    fs = sorted(glob.glob(f"{kat}/*/*.jpg")); dok = collections.defaultdict(list)
    def jeden(f):
        if f.endswith("tj.jpg"): return f, "¤", None                       # sam śmieć: nie ma tekstu do porównania (trudne_brzegi.py)
        t = norm(open(f[:-4] + ".gt.txt", encoding="utf-8").read())
        if len(t) < 3: return f, t, "krótka"
        if ZEPSUTE.search(t): return f, t, "zepsuty zapis znaków"
        p = difflib.SequenceMatcher(None, plaski(t), plaski(odczyt(f, lang)), autojunk=False).ratio()
        return f, t, None if p >= 0.6 else "tekst niezgodny z obrazem"
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        for f, t, p in ex.map(jeden, fs): dok[os.path.basename(f).rsplit("_", 2)[0].rstrip("abc")].append((f, t, p))
    for w in dok.values():
        zly = sum(1 for x in w if x[2] and x[2] != "krótka") > len(w) / 3
        for f, t, p in w:
            if zly and not p: p = "dokument z wieloma złymi liniami"
            if p:
                ODRZ["linia: " + p] += 1; os.remove(f); os.remove(f[:-4] + ".gt.txt")
            else: open(f[:-4] + ".gt.txt", "w", encoding="utf-8").write(t + "\n")


def lista(plik, lang, sh, nsh):
    L = [json.loads(l) for l in open(f"{CZ}/{plik}", encoding="utf-8")]
    L = sorted((d for d in L if d["jezyk"] == lang), key=lambda d: md("kolejnosc1:" + d["id"]))
    return L[sh::nsh]


def nowe(lang, sh, nsh, W, O, rej):
    import fitz, k5_pobierz as K, linie
    K.OUT = W; pelne = K.degrade; mx = int(os.environ.get("MAXLINII", "30")); L = lista("lista.jsonl", lang, sh, nsh)[:int(os.environ.get("ILE", "9999"))]
    dane = {}
    def pobierz(d): time.sleep(1); r = K.get(d["adres"]); return d, r.content if r is not None else None
    def zrob(d, b):
        s = licencje.sumy(b)
        if s["sha256"] != d["sha256"] or s["sha1"] != d["sha1"]: return "suma inna niż na liście"
        if rozlacznosc.kolizja(dict(d, **s), O): return "zestaw oceny (W6/W5)"
        doc = fitz.open(stream=b, filetype="pdf"); rr = random.Random(md(d["id"])); ID0 = f"{d['id']}_{lang}"
        zn = [len(doc[i].get_text("text").strip()) for i in range(doc.page_count)]
        strony = []; n = 0
        for suf, pn in K.pick(doc.page_count, rr, lambda i: zn[i] >= 400):
            K.degrade = psuj_lekko if lekkie(ID0 + suf) else pelne
            m = K.make_doc(doc, pn, ID0 + suf, dict(jezyk=lang), rr)
            if not m: continue
            m["podzial"] = "x"; n += linie.extract(f"{W}/docs/{ID0 + suf}", m, rr, out=f"{W}/l/{podzial(d)}", maxl=mx); strony += [p + 1 for p in pn]
            shutil.rmtree(f"{W}/docs/{ID0 + suf}")
        if not n: return "bez linii"
        with LOCK: ok = rej.dodaj(d["adres"], d["licencja"], d["autor"], d["tytul"], b, id=d["id"], dok=ID0, jezyk=lang, zrodlo=d["zrodlo"], podzial=podzial(d), strony=strony)
        return None if ok else "rejestr licencji"
    with ThreadPoolExecutor(2) as ex:                       # pobieranie wolne; skład (CPU) w głównym wątku
        for d, b in ex.map(pobierz, L):
            if time.time() > T_END: ODRZ["dok.: brak czasu"] += 1; continue
            try: p = "nie pobrano" if b is None else zrob(d, b)
            except Exception as e: p = "wyjątek " + type(e).__name__
            ODRZ["dok.: " + (p or "przyjęty")] += 1
    for cz in ("trening", "dobor", "test"):
        os.makedirs(f"{W}/linie/{cz}", exist_ok=True)
        for f in glob.glob(f"{W}/l/{cz}/trening/*"): shutil.move(f, f"{W}/linie/{cz}/")


def zapas(kat, L, lang, W, O, rej, META):
    """Książki z magazynu zamiast z sieci: katalog <ID>/ z obrazami stron i wzorcem. Suma obrazów musi się zgadzać z rejestrem źródeł."""
    for d in L:
        ID = f"{d['id']}_{lang}"; D = f"{kat}/{ID}"
        if not os.path.isdir(D): ODRZ["dok.: brak w zapasie"] += 1; continue
        b = b"".join(open(f, "rb").read() for f in sorted(glob.glob(f"{D}/p*.jpg")))
        if licencje.sumy(b)["sha256"] != d["sha256"]: ODRZ["dok.: suma stron inna niż w rejestrze"] += 1; continue
        if rozlacznosc.kolizja(d, O): ODRZ["dok.: zestaw oceny (W6)"] += 1; continue
        if not rej.dodaj(d["adres"], d["licencja"], d["autor"], d["tytul"], b, **{k: d[k] for k in ("id", "indeks", "sha1_pliku", "dok", "jezyk", "zrodlo", "podzial", "suma_z", "strony")}): ODRZ["dok.: rejestr licencji"] += 1; continue
        shutil.copytree(D, f"{W}/raw/docs/{ID}"); META[ID] = d; ODRZ["dok.: przyjęty"] += 1


def stare(lang, sh, nsh, W, O, rej):
    os.environ.update(OUT=f"{W}/raw", LANG_K4=lang); import pobierz_k4 as P
    chce = int(os.environ.get("KSIAZEK", "30")); chce = min(chce, int(os.environ.get("ILE", "9999"))); stron = int(os.environ.get("STRON") or 4); L = iter(lista(os.environ.get("LISTA") or "wikizrodla.kand.jsonl", lang, sh, nsh)); aut = collections.Counter(); META = {}
    REJ = magazyn.Rejestr(os.environ.get("MAGAZYN", ""), os.environ.get("KRYTERIUM") or f"strony{stron}"); P.POBIERACZ = magazyn.Pobieracz(P.S); KONIEC = threading.Event()
    def ksiazka(d):
        lic, a, tyt = P.prawa(lang, "File:" + d["indeks"].split(":", 1)[1])
        if licencje.ocen(lic)[0] is None: return "licencja: " + licencje.ocen(lic)[1]
        if rozlacznosc.kolizja(d, O): return "zestaw oceny (W6)"
        s = P.book(lang, d["indeks"], "probka" if stron == 4 else "pary", stron, None)
        if not s: return "za mało stron po korekcie"
        r = P.render_pages(lang, s[0]["file"], [p["n"] for p in s], d["sha1"])
        if not r or len(r) != len(s): return "bez obrazu"
        ID = f"{d['id']}_{lang}"; D = f"{W}/raw/docs/{ID}"; b = b"".join(x[0] for x in r)
        if rozlacznosc.kolizja(dict(d, **licencje.sumy(b)), O): return "zestaw oceny (W6/W5)"
        with LOCK:
            if len(META) >= chce: return "ponad cel"
            if not rej.dodaj(d["adres"], lic, a or d["autor"], d["tytul"], b, id=d["id"], indeks=d["indeks"], sha1_pliku=d["sha1"], dok=ID, jezyk=lang, zrodlo=d["zrodlo"], podzial=podzial(d),
                             suma_z="obrazy użytych stron", strony=[p["n"] for p in s]): return "rejestr licencji"
            META[ID] = d
        os.makedirs(D)
        for i, (p, x) in enumerate(zip(s, r), 1): p["szer"] = x[1]; open(f"{D}/p{i:03d}.jpg", "wb").write(x[0])
        json.dump(s, open(f"{D}/strony.json", "w", encoding="utf-8"), ensure_ascii=False)
        # rodzaj „ksiazka”: jeden dokument, bez dzielenia na dwie pary stron
        json.dump(dict(id=ID, jezyk=lang, rodzaj="ksiazka", indeks=d["indeks"]), open(f"{D}/meta.json", "w", encoding="utf-8"), ensure_ascii=False)
    def watek():
        while time.time() < T_END and len(META) < chce and not KONIEC.is_set():
            with LOCK:
                d = next(L, None)
                if d is None: return
                if d["id"] in REJ.odrz: ODRZ["dok.: odrzucony już wcześniej"] += 1; continue
                if f"{d['id']}_{lang}" in REJ.dok or grupa(d) in rozstrz(): ODRZ["dok.: już w magazynie"] += 1; continue
                a = rozlacznosc.tyt(d["autor"])[:40]
                if aut[a] >= int(os.environ.get("NA_AUTORA") or 4): ODRZ["dok.: limit autora"] += 1; continue
                aut[a] += 1
            try: p = ksiazka(d)
            except magazyn.Przerwa: p = "serwer odmawia, zostaje na następny raz"; KONIEC.set()
            except magazyn.BladSerwera: p = "bez obrazu"
            except Exception as e: p = str(e) if str(e).startswith(("suma skanu", "wąski")) else "wyjątek " + type(e).__name__
            with LOCK: REJ.werdykt(f"{W}/werdykty.jsonl", d["id"], p)
            with LOCK: ODRZ["dok.: " + (p or "przyjęty")] += 1; aut[a] -= bool(p)
    if os.environ.get("ZAPAS"): zapas(os.environ["ZAPAS"], L, lang, W, O, rej, META)
    else: W_ = [threading.Thread(target=watek) for _ in range(2)]; [t.start() for t in W_]; [t.join() for t in W_]
    print("pobieranie:", dict(P.POBIERACZ.stat), f"odstęp {P.POBIERACZ.odstep:.0f} s")
    print("powody:", dict(ODRZ)); print("diagnostyka:", collections.Counter(re.sub(r"https?://\S+|\d{4,}", "…", x)[:90] for x in P.DIAG).most_common(8), flush=True)
    if not META: print(f"::warning::{lang} {sh}/{nsh}: żadnej książki"); raise SystemExit(0 if os.environ.get("ROZSTRZ") else 1)
    env = dict(os.environ, K4DOCS=f"{W}/docs", PODZIAL="1", TD=os.environ["OFIC"], TRENING="0", TEST="100000", MAXLINII=os.environ.get("MAXLINII", "30"))
    subprocess.run([sys.executable, f"{SK}/prep_k4.py", f"{W}/raw/docs"], env=env, check=True)
    if os.environ.get("STRONY"): shutil.move(f"{W}/raw/docs", os.environ["STRONY"])      # obrazy stron do archiwum: nowy sposób wycinania nie wymaga wtedy pobierania
    else: shutil.rmtree(f"{W}/raw/docs")
    n = os.cpu_count() or 2
    pr = [subprocess.Popen([sys.executable, f"{SK}/k4_linie.py"], env=dict(env, OUT=f"{W}/l", SHARD=str(i), NSHARD=str(n)), stdout=open(f"{W}/k4_{i}.log", "w")) for i in range(n)]
    if any(p.wait() for p in pr): raise SystemExit("k4_linie.py: błąd")
    for p in glob.glob(f"{W}/k4_*.log"):
        for l in open(p, encoding="utf-8"):
            if l.startswith("TRUDNE "):
                for k, v in json.loads(l[7:]).items(): ODRZ["trudne: " + k] += v
    for cz in ("trening", "dobor", "test"): os.makedirs(f"{W}/linie/{cz}", exist_ok=True)
    for f in glob.glob(f"{W}/l/test/*"): shutil.move(f, f"{W}/linie/{podzial(META[os.path.basename(f).rsplit('_', 2)[0]])}/")


LOCK = threading.Lock()
if __name__ == "__main__":
    rodz, lang, sh, nsh, W = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; os.makedirs(W, exist_ok=True)
    O = rozlacznosc.ocena(); pr = rozlacznosc.prywatne()
    if not pr: print("::notice title=W5: lista dozwolona::właściciel nie wysyła listy prywatnej; obowiązuje lista dozwolona (kontrola_linii.py)")
    O = (O[0], O[1] | pr, O[2]); rej = licencje.Rejestr(f"{W}/zrodla.jsonl"); t0 = time.time()
    dict(nowe=nowe, stare=stare)[rodz](lang, sh, nsh, W, O, rej); t1 = time.time()
    ODRZ["linia: przed kontrolą"] = len(glob.glob(f"{W}/linie/*/*.jpg")); sprawdz_linie(f"{W}/linie", {"pl": "pol", "en": "eng"}[lang])
    for cz in ("trening", "dobor", "test"): ODRZ["linii " + cz] = len(glob.glob(f"{W}/linie/{cz}/*.jpg"))
    # rejestr: tylko dokumenty, z których zostały linie, z ich liczbą
    ile = collections.Counter(os.path.basename(f).rsplit("_", 2)[0].rstrip("abc") for f in glob.glob(f"{W}/linie/*/*.jpg"))
    R = [json.loads(l) for l in open(f"{W}/zrodla.jsonl", encoding="utf-8")]
    with open(f"{W}/zrodla.jsonl", "w", encoding="utf-8") as h:
        for d in R:
            if ile[d["dok"]]: h.write(json.dumps(dict(d, linii=ile[d["dok"]]), ensure_ascii=False) + "\n")
    print(f"czas: dokumenty {t1 - t0:.0f} s, kontrola {time.time() - t1:.0f} s"); json.dump(ODRZ, open(f"{W}/odrzucone.json", "w"), ensure_ascii=False, indent=0)
    for k, v in sorted(ODRZ.items()): print(f"{v:6d}  {k}")
