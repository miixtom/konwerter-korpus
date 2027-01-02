#!/usr/bin/env python3
"""Całe dokumenty części „dobor” do oceny w aplikacji (diagnoza i wybór punktu; nigdy dokumenty oceny K8 ani część „test”).
  python3 dobor_dok.py nowe|stare <pl|en> <katalog>      → <katalog>/docs/<ID>/{<ID>.pdf, gt.txt, meta.json, digital.pdf}, <katalog>/zrodla.jsonl
nowe: publikacje z lista.jsonl, do PAR par stron z tekstem, to samo pogorszenie skanu co w treningu. stare: wszystkie książki „dobor” z wikizrodla.kand.jsonl, po 12, 8 albo 4 strony.
stare z CZESC=i/n: DODATKOWE książki z listy dozwolonej, które nie dały żadnej linii do treningu ani testu (ani inny tom tego dzieła); potem ta sama kontrola linii co w treningu.
nowe z LISTA=<plik.jsonl>: wszystkie publikacje z tej listy (źródła spoza Biblioteki Nauki, tylko „dobor”), do PAR par stron.
stare z ROZSTRZ="a.jsonl b.jsonl": próba rozstrzygająca. Dzieła, których nie ma w żadnej rundzie linii ani w dotychczasowej części „dobor”, po jednym tomie; bez współczesnych aktów i wyroków.
meta.polowa: „w” = wybór wariantu i punktu, „s” = sprawdzian po wyborze; tomy jednego dzieła zawsze razem."""
import json, os, random, re, shutil, sys
import czyste_linie as C, licencje, magazyn, rozlacznosc
rodz, lang, W = sys.argv[1:4]; os.makedirs(W, exist_ok=True); L0 = C.lista
LISTA = os.environ.get("LISTA", "lista.jsonl"); CZESC = [int(x) for x in os.environ.get("CZESC", "0/0").split("/")]
ROZSTRZ = os.environ.get("ROZSTRZ", "").split(); NIESTARE = re.compile(r"\bvs?\.|\bact\b|executive order|proclamation|fact sheet|gazette|supreme court|\bustaw|rozporz|wyrok|(?<!\d)(?:19[3-9]|20[0-3])\d(?!\d)", re.I)
if ROZSTRZ:
    GR = {C.grupa(json.loads(l)) for f in ("linie/zrodla", "linie2/zrodla", "dobor_stare2") for l in open(f"{C.CZ}/{f}.jsonl", encoding="utf-8")}
    def nowe_dziela(l):
        K = {}
        for d in (d for f in ROZSTRZ for d in L0(f, l, 0, 1)):
            if C.grupa(d) not in GR and not NIESTARE.search(d["tytul"] + " " + d["indeks"]): K.setdefault(C.grupa(d), d)
        return sorted(K.values(), key=lambda d: C.md("rozstrz1:" + C.grupa(d)))
    REJ = magazyn.Rejestr(os.environ.get("MAGAZYN", ""), "rozstrz"); os.environ["KRYTERIUM"] = "rozstrz"
    GR |= {C.grupa(d) for d in REJ.dok.values() if d["rola"] == "rozstrz"}                                  # już zebrane: następne uruchomienie idzie dalej
    if os.environ.get("ZAPAS"):                              # odłożone w rundzie 2 na „test”: pobrane, nigdy w treningu ani przy wyborze punktu
        nowe_dziela = lambda l: [d for d in map(json.loads, open(f"{C.CZ}/linie2/zrodla.jsonl", encoding="utf-8")) if d["jezyk"] == l and d["podzial"] == "test" and not NIESTARE.search(d["tytul"] + " " + d["indeks"])]
    C.lista = lambda plik, l, sh, n: nowe_dziela(l)[CZESC[0]::CZESC[1]]
elif os.environ.get("SKANY_XX"):                              # prawdziwe skany 1930–1995: „dobor” albo „rozstrz” z skany_xx.kand.jsonl
    XX = [d for d in L0("skany_xx.kand.jsonl", lang, 0, 1) if d["czesc"] == os.environ["SKANY_XX"]]; os.environ.update(KRYTERIUM="xx", NA_AUTORA="20"); C.lista = lambda plik, l, sh, n: XX
elif CZESC[1]:
    UZYTE = [json.loads(l) for l in open(f"{C.CZ}/linie/zrodla.jsonl", encoding="utf-8")]; GR = {C.grupa(d) for d in UZYTE}
    C.lista = lambda plik, l, sh, n: [d for d in L0(plik, l, 0, 1) if (C.podzial(d) == "trening" or C.grupa(d) in C.dobor2()) and C.grupa(d) not in GR][:int(os.environ.get("KANDYDATOW", "240"))][CZESC[0]::CZESC[1]]
elif LISTA != "lista.jsonl": C.lista = lambda plik, l, sh, n: L0(plik, l, 0, 1)
else: C.lista = lambda plik, l, sh, n: [d for d in L0(plik, l, 0, 1) if C.podzial(d) == "dobor"]
def polowa(d): return "ws"[C.md("polowa1:" + C.grupa(d)) % 2]
def skan(p):
    """Strona-obraz z ukrytą warstwą OCR: jej tekst to cudzy odczyt, nie wzorzec."""
    P = abs(p.rect); return any(abs(p.rect & x["bbox"]) > 0.6 * P for x in p.get_image_info()) or any(b[3] == 3 for b in ((0, 0, 0, t.get("type")) for t in p.get_texttrace()))
O = rozlacznosc.ocena(); O = (O[0], O[1] | rozlacznosc.prywatne(), O[2]); rej = licencje.Rejestr(f"{W}/zrodla.jsonl"); POL = {f"{d['id']}_{lang}": polowa(d) for d in C.lista(LISTA if rodz == "nowe" else "wikizrodla.kand.jsonl", lang, 0, 1)}
if rodz == "stare":
    # tylko książki, które przeszły już całą drogę do linii (rejestr linie/zrodla.jsonl); ciąg 12 stron po korekcie, a gdy go nie ma, 8 albo dwie pary
    os.environ.update(KSIAZEK=os.environ.get("KSIAZEK", "999"), MAXLINII="30" if CZESC[1] else "1", OUT=f"{W}/raw", LANG_K4=lang); import pobierz_k4 as P
    zn = set(POL) if CZESC[1] else {json.loads(l)["dok"] for l in open(f"{C.CZ}/linie/zrodla.jsonl", encoding="utf-8")}; L1 = C.lista; C.lista = lambda *a: [d for d in L1(*a) if f"{d['id']}_{lang}" in zn]
    B0 = P.book; P.book = lambda l, i, k, n, x: B0(l, i, "ciąg", 12, x) or B0(l, i, "ciąg", 8, x) or B0(l, i, k, n, x)
    C.stare(lang, 0, 1, W, O, rej)
    if CZESC[1]:                                             # wzorzec niezgodny z obrazem: ta sama kontrola i ten sam próg co przy liniach treningowych
        C.sprawdz_linie(f"{W}/linie", {"pl": "pol", "en": "eng"}[lang]); import glob; dobre = {os.path.basename(f).rsplit("_", 2)[0] for f in glob.glob(f"{W}/linie/*/*.jpg")}
        for ID in sorted(os.listdir(f"{W}/docs")):
            if ID not in dobre: print("odrzucony: linie niezgodne z obrazem", ID); ROZSTRZ and REJ.werdykt(f"{W}/werdykty.jsonl", ID.rsplit("_", 1)[0], "linie niezgodne z obrazem"); shutil.rmtree(f"{W}/docs/{ID}")
else:
    import fitz, time, k5_pobierz as K
    K.OUT = W; pelne = K.degrade; PAR = int(os.environ.get("PAR", "6"))
    for d in C.lista(LISTA, lang, 0, 1):
        time.sleep(1); r = K.get(d["adres"]); b = r.content if r is not None else b""; s = licencje.sumy(b)
        if s["sha256"] != d["sha256"]: print("suma inna albo nie pobrano", d["id"]); continue
        if rozlacznosc.kolizja(dict(d, **s), O): print("zestaw oceny", d["id"]); continue
        doc = fitz.open(stream=b, filetype="pdf"); rr = random.Random(C.md("caly1:" + d["id"])); ok = [i for i in range(doc.page_count) if len(doc[i].get_text("text").strip()) >= 400 and not (LISTA != "lista.jsonl" and skan(doc[i]))]
        pary = [ok[i:i + 2] for i in range(0, len(ok), 2)]; rr.shuffle(pary); n = 0; st = []
        for p in pary:
            if n >= PAR: break
            ID = f"{d['id']}_{lang}p{n}"; K.degrade = C.psuj_lekko if C.lekkie(ID) else pelne
            try: m = K.make_doc(doc, p, ID, dict(jezyk=lang, rodzaj="artykuł"), rr)
            except Exception as e: print("wyjątek", type(e).__name__); m = None
            if m: n += 1; st += [x + 1 for x in p]
            else: shutil.rmtree(f"{W}/docs/{ID}", ignore_errors=True)
        rej.dodaj(d["adres"], d["licencja"], d["autor"], d["tytul"], b, id=d["id"], dok=f"{d['id']}_{lang}", jezyk=lang, zrodlo=d["zrodlo"], podzial="dobor", strony=st)
ile = {"w": 0, "s": 0}; str_ = 0
for ID in sorted(os.listdir(f"{W}/docs")):
    f = f"{W}/docs/{ID}/meta.json"; m = json.load(open(f, encoding="utf-8")); k = ID.rsplit("p", 1)[0] if rodz == "nowe" else ID
    m["polowa"] = POL[k]; ile[POL[k]] += 1; str_ += m["strony"]; json.dump(m, open(f, "w", encoding="utf-8"), ensure_ascii=False)
print(f"::notice title=dobór {rodz} {lang}::dokumentów {sum(ile.values())}, stron {str_}, połowy {ile}")
