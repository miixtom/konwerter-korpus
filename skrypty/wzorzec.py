#!/usr/bin/env python3
"""Wzorzec struktury z cyfrowego PDF-a (etap A planu PLAN-struktura.md; ten sam generator posłuży etykietom w etapie B).
  python3 wzorzec.py <plik.pdf> <wzorzec.json> [--tabele]
  --tabele wymaga pdfplumber. Komórka to [wiersz, kolumna, colspan, rowspan, tekst],
  pozycje od 0. Pole p oznacza stronę PDF od 1. Bez opcji nie zmieniamy dawnych wzorców.
Z warstwy tekstu (pdfminer, wiersze w obrębie bloków — kolumny osobno) i zakładek:
  - zakładki: tytuł, poziom (1–3, głębsze → 3), strona PDF; „sprawdzona”, gdy tytuł jest na stronie (±1),
  - wiersze z rolą: pagina (powtarzalny wiersz na brzegu strony), numer (sam numer strony na brzegu),
    nagłówek (typografia: większy stopień albo cały wiersz pogrubiony, krótki), lista (znak wypunktowania /
    numeracja ≥ 2 pozycji), podpis (Rys./Tab./Fot./Figure… + numer na początku bloku), tekst,
  - poziomy nagłówków typograficznych: ranga stopnia pisma w dokumencie,
  - drukowany spis (strony z wierszami „tytuł … numer”) z przesunięciem numeracji → cel w stronach PDF.
Strony PDF są 1-bazowe."""
import sys, os, re, json, statistics, unicodedata
import csv
import hashlib
from pathlib import Path
from collections import Counter, defaultdict
from pdfminer.high_level import extract_pages
from pdfminer.layout import LTFigure, LTImage, LTCurve, LTRect, LTLine, LAParams, LTTextBoxHorizontal, LTTextLineHorizontal, LTChar, LTAnno
import pypdf

BOLD = re.compile(r"bold|black|heavy|semibold|demi|,b\b|-b\b|bd\b", re.I)
BULLET = set("•●▪■◦▸►∙·○□✓✔❖➢➤–—-*") | {chr(c) for c in range(0xF000, 0xF100)}
CAP = re.compile(r"^(rys(unek)?|ryc(ina)?|fot(ografia)?|tab(ela|lica)?|wykres|schemat|il(ustracja)?|mapa|diagram|zdj(ęcie)?|"
                 r"fig(ure)?|table|chart|photo|plate|exhibit|box|ramka)\.?\s*[0-9IVXLC]+([.,–-][0-9]+)*[a-z]?\b", re.I)
NUMLIST = re.compile(r"^(\(?\d{1,2}[.)]|\(?[a-z][)]|[ivx]{1,4}[.)])\s+\S")
PAGENUM = re.compile(r"^[\[\(\-–—\s]*(\d{1,4}|[ivxlcdm]{1,6})[\]\)\-–—\s]*$", re.I)
# WZ_DIAG=1 (E6, 15.12): wzorzec zapisuje też przyczynę odrzucenia kandydata („why”), font, blok — tylko do pomiaru;
# bez flagi wynik bajt w bajt jak dotąd (te same klucze)
DIAG = os.environ.get("WZ_DIAG") == "1"
KLUCZE = ("t", "role", "lvl", "sz", "b", "top", "bot", "x0", "x1") + (("why", "font", "box", "first", "n") if DIAG else ())
# WZ_E6=b1,b2,... (E6, 15.12): poprawki reguł nagłówków zaprojektowane na zbiorze dev DocLayNet (etykiety_dln.conf),
# oceniane na rozłącznym zbiorze test; bez flagi etykiety bez zmian. Opis reguł w miejscach użycia.
E6 = {x.strip() for x in os.environ.get("WZ_E6", "").split(",") if x.strip()}
NAZWA_PLIKU = re.compile(r"^[^\s]+\.[A-Za-z]{1,5}$|^[^\s]*[\\/][^\s]*$")


def wersaliki(t):
    """Wiersz wersalikami: ≥ 4 litery, ≥ 80% wielkich."""
    L = [c for c in t if c.isalpha()]
    return len(L) >= 4 and sum(c.isupper() for c in L) >= 0.8 * len(L)


def poczatek_e6(t):
    """E6 b3: dopuszczalny początek nagłówka poza wielką literą/cyfrą: „[0138] TYTUŁ”, „(a) Tytuł”, identyfikator
    w rodzaju „pullSource.sh” / „getValue()” (wielka litera wewnątrz pierwszego słowa albo kropka/podkreślnik)."""
    s = t.lstrip("[(«\"'“„‘ ")
    if s and (s[0].isupper() or s[0].isdigit()): return True
    w0 = t.split()[0] if t.split() else ""
    return bool(re.search(r"[A-Z]", w0[1:]) or re.search(r"\w[._]\w", w0))


# 1.47: ta sama normalizacja co Norm.t aplikacji (PDF-y Wolnych Lektur: „bęǳie”, kapitaliki U+F761… w imionach postaci
# i tytułach rozdziałów) — tekst etykiet treningowych i wzorca pomiaru porównywalny z wynikiem aplikacji
_LIG = {"ǳ": "dz", "ǲ": "Dz", "Ǳ": "DZ", "ǆ": "dż", "ǅ": "Dż", "Ǆ": "DŻ", "ĳ": "ij", "Ĳ": "IJ", "ǉ": "lj", "ǈ": "Lj", "Ǉ": "LJ",
        "ǌ": "nj", "ǋ": "Nj", "Ǌ": "NJ", "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"}
def _pua(c):
    b = chr(ord(c) - 0xF700)
    return b.upper() if b.isalpha() else b if b.isdigit() or b in "!$&?¡¢¿" else c
def fix_text(t):
    t = re.sub("[\uF721-\uF7FF]", lambda m: _pua(m.group()), t)
    return re.sub("|".join(_LIG), lambda m: _LIG[m.group()], t)


def norm(s):
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def key_pagina(s):
    return re.sub(r"\d+", "#", norm(s))


# #90. Obserwacje wzorca PDF, niezależne od wyniku konwersji i jego heurystyk.
MOWA = re.compile(r"\s[–—-]\s*(?:powiedzia|rzek|odpar|spyta|mówi|zapyta|krzykn|odpowiedzia|doda|szepn|zawoła|stwierdzi|mrukn|przerwa|said|asked|replied)", re.I)
KONIEC = re.compile(r'[.!?…:;][”»")\]]*$')
WTRACENIE = re.compile(r"\s[–—-]\s")


def pomylka_listy(pg, i):
    """Powód pominięcia pozycji w O6 v2. Brak dowodu zachowuje starą rolę."""
    l = pg[i]
    if l["role"] != "lista":
        return None
    t = l["t"].strip()
    if not t or NUMLIST.match(t):
        return None
    znak, s = t[0], t[1:].lstrip()
    if znak in "©®™=∑∇∈×⋅≈±÷":
        return "symbol"
    if znak not in "–—-<>+~|≤≥":
        return None
    em = max(1, l["sz"])
    dx = lambda a: round((a["x0"] - l["x0"]) / em, 1)
    seria = [j for j in range(max(0, i-10), min(len(pg), i+11))
             if j != i and pg[j]["role"] == "lista" and pg[j]["t"].strip().startswith(znak)
             and abs(pg[j]["x0"] - l["x0"]) <= 1.2 * em]
    if znak not in "–—-":
        return None if seria and t[1:2] == " " else "symbol"
    po = pg[i+1] if i+1 < len(pg) else None
    wiszace = po and po["role"] == "tekst" and 0.7 <= dx(po) <= 5
    if MOWA.search(s) and s[:1].isupper() and not wiszace:
        return "dialog"
    if not i:
        return None
    przed = pg[i-1]
    if (przed["role"] != "tekst" or KONIEC.search(przed["t"].rstrip())
            or not -0.6 <= round((l["top"] - przed["bot"]) / em, 1) <= 1.15):
        return None
    rowno = abs(dx(przed)) <= 0.65
    mala = s[:1].islower()
    wstawka = WTRACENIE.search(s)
    if not seria and not wiszace and (rowno or mala or wstawka):
        return "kontynuacja"
    if rowno and mala:
        if wstawka and all(abs(j-i) > 1 for j in seria):
            return "kontynuacja"
        # Krótkie domknięcie przed nowym akapitem albo druga pauza wtrącenia.
        if not seria and len(s.split()) == 1 and len(norm(s)) <= 6 and KONIEC.search(s):
            return "kontynuacja"
        if (len(seria) == 1 and seria[0] < i-5 and WTRACENIE.search(pg[seria[0]]["t"][1:])
                and po and dx(po) == 0 and po["t"][:1].islower()):
            return "kontynuacja"
    return None


def krawedzie(lt, ox, h):
    """Kreski i krawędzie prostokątów w układzie współrzędnych wierszy."""
    for x in lt:
        if isinstance(x, LTFigure):
            yield from krawedzie(x, ox, h)
        elif isinstance(x, (LTLine, LTRect)):
            a, b, c, d = x.bbox
            a, c, b, d = a-ox, c-ox, h-d, h-b
            if c-a >= 4 and (isinstance(x, LTRect) or d-b <= 1):
                yield ('h', b, a, c)
                if d-b >= 4:
                    yield ('h', d, a, c)
            if d-b >= 4 and (isinstance(x, LTRect) or c-a <= 1):
                yield ('v', a, b, d)
                if c-a >= 4:
                    yield ('v', c, b, d)


def w_siatce(l, kreski):
    """Domknięta komórka i dodatkowa linia siatki. Sama ramka nie wystarcza."""
    x, y = (l["x0"]+l["x1"])/2, (l["top"]+l["bot"])/2
    h = [(k,a,b) for typ,k,a,b in kreski if typ == 'h' and a <= x <= b]
    v = [(k,a,b) for typ,k,a,b in kreski if typ == 'v' and a <= y <= b]
    if not h or not v:
        return False
    def brzegi(lines, pos):
        return (max((k for k,a,b in lines if k < pos), default=None),
                min((k for k,a,b in lines if k > pos), default=None))
    left, right = brzegi(v, x)
    top, bottom = brzegi(h, y)
    if None in (left, right, top, bottom):
        return False
    def pelne(lines, lo, hi):
        return {k for k,a,b in lines if a <= lo+1 and b >= hi-1}
    H, V = pelne(h, left, right), pelne(v, top, bottom)
    return ({left, right} <= V and {top, bottom} <= H and
            (any(k < left-2 or k > right+2 for k in V) or
             any(k < top-2 or k > bottom+2 for k in H)))


def zakres_dev(dokument):
    """O5: zakres kontroli #79. O6: zamrożone niepewne etykiety #87."""
    with Path(__file__).with_name("zakres-dev-90.tsv").open(encoding="utf-8") as f:
        return {(int(r["strona"]), int(r["wiersz"]), r["sha256_16"]): r["zakres"]
                for r in csv.DictReader(f, delimiter="\t") if r["dokument"] == dokument}


def oznacz_dev(wz, dokument, siatki):
    """Metadane wyłącznie na żądanie pomiaru dev. Nie nadpisuj role."""
    wz["dev90"] = dokument
    zakres = zakres_dev(dokument)
    for pi, (pg, kreski) in enumerate(zip(wz["strony_wiersze"], siatki, strict=True), 1):
        for i, l in enumerate(pg):
            t = norm(l["t"])
            if l["role"] in ("lista", "pagina", "numer"):
                h = hashlib.sha256(t.encode()).hexdigest()[:16]
                if l["role"] == "lista":
                    powod = pomylka_listy(pg, i)
                    if powod and zakres.get((pi, i+1, h)) != "niepewne-O6":
                        l["rola2"] = "tekst"
                        l["powod2"] = powod
                elif zakres.get((pi, 0, h)) == "sprawdzone-O5":
                    l["sprawdzone5"] = True
            if t.isdigit() and w_siatce(l, kreski):
                l["siatka"] = True


def lines_of(path, siatki=None):
    pages = []
    # WZ_FIGURY=1: tekst także z LTFigure (strony jako Form XObject) — etap B, runda 3: w 43 dokumentach 15–72% wierszy OCR
    # nie miało odpowiednika we wzorcu („inne_brak_tekstu_we_wzorcu”). Ocena A (wzorce 1.43) liczona bez tego — przy
    # następnym pomiarze A włączyć i przeliczyć punkt odniesienia (PLAN-struktura.md, strażnik).
    figs = os.environ.get("WZ_FIGURY") == "1"
    lap = LAParams(line_margin=0.5, char_margin=2.0, boxes_flow=0.5, all_texts=figs)
    def boxes(o):
        for x in o:
            if isinstance(x, LTTextBoxHorizontal): yield x
            elif figs and isinstance(x, LTFigure): yield from boxes(x)
    for pi, lt in enumerate(extract_pages(path, laparams=lap), 1):
        H = lt.height; W = lt.width; out = []; ox = 0.0
        if figs:   # tryb B: pdftoppm renderuje MediaBox od jego narożnika — przy początku ≠ (0,0) współrzędne pdfminera
            ox = lt.x0; H = lt.y1  # są bezwzględne (sprawdzone: CropBox pdftoppm domyślnie pomija)
        bid = 0
        for box in boxes(lt):
            bid += 1; first = True
            for ln in box:
                if not isinstance(ln, LTTextLineHorizontal): continue
                t = fix_text(ln.get_text()).strip()
                if not t: continue
                ch = [c for c in ln if isinstance(c, LTChar) and c.get_text().strip()]
                if not ch: continue
                sz = statistics.median(round(c.size, 1) for c in ch)
                bold = sum(1 for c in ch if BOLD.search(c.fontname or "")) >= 0.8 * len(ch)
                out.append({"t": t, "x0": round(ln.x0 - ox, 1), "x1": round(ln.x1 - ox, 1), "top": round(H - ln.y1, 1), "bot": round(H - ln.y0, 1),
                            "sz": sz, "b": bold, "box": bid, "first": first, "n": len(ch),
                            "font": Counter(c.fontname or "" for c in ch).most_common(1)[0][0]})
                first = False
        gr = []
        if figs:
            # grafika strony (obrazy, rysunki, wektory): tekst w niej nie ma warstwy tekstu, a OCR go czyta — etykiety.py
            # oznacza takie wiersze „ilustracja” zamiast „brak” (runda 5: wiersze bez etykiety mediana 8 znaków, 24% cyfr)
            def walk(o):
                for x in o:
                    if isinstance(x, (LTImage, LTFigure)): gr.append(x.bbox)
                    elif isinstance(x, (LTCurve, LTRect, LTLine)) and (x.width > 2 or x.height > 2): gr.append(x.bbox)
                    if isinstance(x, LTFigure): walk(x)
            walk(lt)
            # także obraz całej strony (wklejone skany tablic): dotyczy tylko wierszy BEZ pary we wzorcu
            gr = [[round(a - ox, 1), round(H - d, 1), round(c - ox, 1), round(H - b, 1)] for a, b, c, d in gr][:2000]
        if siatki is not None:
            siatki.append(list(krawedzie(lt, ox, H)))
        pages.append({"w": W, "h": H, "lines": out, "grafika": gr})
    return pages


def outline_of(path):
    r = pypdf.PdfReader(path); res = []
    def walk(o, d):
        for x in o:
            if isinstance(x, list): walk(x, d + 1); continue
            try: p = r.get_destination_page_number(x) + 1
            except Exception: p = -1
            res.append({"t": str(x.title or "").strip(), "lvl": min(d, 3), "depth": d, "p": p})
    try: walk(r.outline, 1)
    except Exception: pass
    return res


def tabela_pdf(tab, pi):
    """Komórki pdfplumber mają współrzędne w punktach od góry strony."""
    xs = sorted({x for a, _, b, _ in tab.cells for x in (a, b)})
    ys = sorted({y for _, a, _, b in tab.cells for y in (a, b)})
    if len(xs) < 3 or len(ys) < 3:
        return None
    cells = []
    for row, texts in zip(tab.rows, tab.extract(), strict=True):
        for box, text in zip(row.cells, texts, strict=True):
            if box is None:
                continue
            a, b, c, d = box
            cells.append([ys.index(b), xs.index(a), xs.index(c)-xs.index(a),
                          ys.index(d)-ys.index(b), fix_text(text or "").strip()])
    # Brakujące krawędzie na obwodzie i ramki bez podziału nie są siatką.
    if sum(w*h for _, _, w, h, _ in cells) != (len(xs)-1)*(len(ys)-1):
        return None
    filled = [(r, c) for r, c, _, _, t in cells if t]
    if len({r for r, c in filled}) < 2 or len({c for r, c in filled}) < 2:
        return None
    return dict(p=pi, wiersze=len(ys)-1, kolumny=len(xs)-1, komorki=cells)


def bez_siatki(page, boxes):
    """Kandydaci bez linii. Trzy kolejne wyrównane rzędy z odstępami i cyframi."""
    rows = defaultdict(list)
    for word in page.extract_words():
        x, y = word["x0"], word["top"]
        if not any(a <= x <= c and b <= y <= d for a, b, c, d in boxes):
            rows[round(y/3)].append(word)
    prev, run, last = [], 0, -100
    for y, words in sorted(rows.items()):
        words.sort(key=lambda w: w["x0"])
        starts = [words[0]["x0"]] + [b["x0"] for a, b in zip(words, words[1:])
                                       if b["x0"]-a["x1"] >= 12]
        if len(starts) < 2 or not any(re.search(r"\d", w["text"]) for w in words):
            run = 0
            continue
        aligned = sum(any(abs(x-z) <= 4 for z in prev) for x in starts)
        run = run+1 if aligned >= 2 and y-last <= 10 else 1
        if run == 3:
            yield round(y*3)
        prev, last = starts, y


def tabele_pdf(pdf):
    import pdfplumber
    tables, other = [], []
    with pdfplumber.open(pdf) as doc:
        for pi, page in enumerate(doc.pages, 1):
            boxes = []
            for tab in page.find_tables():
                t = tabela_pdf(tab, pi)
                if t:
                    boxes.append(tab.bbox)
                    tables.append(t)
            other.extend(dict(p=pi, y=y) for y in bez_siatki(page, boxes))
            page.close()
    return tables, other


def main(pdf, dst, *, dev_id=None, tabele=False):
    siatki = [] if dev_id else None
    P = lines_of(pdf, siatki); n = len(P)
    # stopień tekstu głównego: najczęstszy (ważony liczbą znaków)
    cs = Counter()
    for p in P:
        for l in p["lines"]: cs[l["sz"]] += l["n"]
    body = cs.most_common(1)[0][0] if cs else 10.0
    # paginy: wiersz w górnych/dolnych 9% strony, klucz (cyfry → #) na ≥ 3 stronach i ≥ 2% stron
    marg = defaultdict(set)
    for i, p in enumerate(P):
        for l in p["lines"]:
            if l["top"] < 0.09 * p["h"] or l["bot"] > 0.91 * p["h"]:
                k = key_pagina(l["t"])
                if k and k != "#": marg[k].add(i)
    rep = {k for k, s in marg.items() if len(s) >= max(3, 0.02 * n)}
    for i, p in enumerate(P):
        bc = Counter(l["box"] for l in p["lines"])
        for l in p["lines"]:
            edge = l["top"] < 0.09 * p["h"] or l["bot"] > 0.91 * p["h"]
            t = l["t"]; role = "tekst"
            # E6 b4: pogrubione wersaliki mniejsze od tekstu (raporty finansowe); b5: samodzielne wersaliki krojem tekstu (patenty)
            e6_kand = ("b4" in E6 and l["b"] and wersaliki(t) and l["sz"] >= body * 0.8) or \
                      ("b5" in E6 and wersaliki(t) and l["sz"] >= body * 0.95 and bc[l["box"]] <= 2 and len(t.split()) <= 12)
            if edge and PAGENUM.match(t): role = "numer"
            elif edge and key_pagina(t) in rep: role = "pagina"
            elif "b2" in E6 and edge and NAZWA_PLIKU.search(t.strip()): role = "pagina"   # E6 b2: „8456TOC.fm” na brzegu
            elif CAP.match(t) and l["first"]: role = "podpis"
            elif len(t) > 2 and (t[0] in BULLET or unicodedata.category(t[0]) in ("So", "Sm")) and \
                    (t[1] == " " or t[0] not in "–—-*"): role = "lista"
            elif (l["sz"] >= body * 1.12 or (l["b"] and l["sz"] >= body * 0.95) or e6_kand) and re.search(r"[^\W\d_]{2}", t) \
                    and len(t.split()) <= 20 and not PAGENUM.match(t): role = "nag"
            l["role"] = role
            if DIAG:   # E6 (15.12): dlaczego wiersz nie został nagłówkiem — diagnostyka pomiaru etykiety_dln.py
                if role not in ("tekst", "nag"): l["why"] = role
                elif role == "tekst":
                    l["why"] = "+".join(w for w, c in (
                        ("styl", not (l["sz"] >= body * 1.12 or (l["b"] and l["sz"] >= body * 0.95))),
                        ("brak_liter", not re.search(r"[^\W\d_]{2}", t)), ("dlugi", len(t.split()) > 20),
                        ("numer", bool(PAGENUM.match(t)))) if c)
        # numerowane listy: ≥ 2 wiersze z numeracją w tej samej kolumnie na stronie, nie nagłówki
        nl = [l for l in p["lines"] if l["role"] == "tekst" and NUMLIST.match(l["t"])]
        if len(nl) >= 2:
            for l in nl: l["role"] = "lista"; l["why"] = "lista_num"
        # nagłówek wielowierszowy: kolejne wiersze nag tego samego bloku i stopnia → jeden
        merged = []
        for l in p["lines"]:
            if merged and l["role"] == "nag" and merged[-1]["role"] == "nag" and merged[-1]["box"] == l["box"] \
                    and abs(merged[-1]["sz"] - l["sz"]) < 0.6 and merged[-1]["b"] == l["b"] and l["top"] - merged[-1]["bot"] < 1.2 * l["sz"]:
                merged[-1]["t"] += " " + l["t"]; merged[-1]["bot"] = l["bot"]
                merged[-1]["x0"] = min(merged[-1]["x0"], l["x0"]); merged[-1]["x1"] = max(merged[-1]["x1"], l["x1"]); continue
            merged.append(dict(l))
        p["lines"] = merged
    # nagłówek typograficzny tylko, gdy wiersz jest odrębny: pierwszy w bloku, zaczyna się wielką literą/cyfrą, nie kończy
    # przecinkiem/łącznikiem, a następny wiersz bloku ma inny styl (albo go nie ma); blok > 3 wierszy w jednym stylu = wyróżniony akapit
    for p in P:
        L = p["lines"]; pole = max(1.0, p["w"] * p["h"])
        for j, l in enumerate(L):
            if l["role"] != "nag": continue
            nxt = L[j + 1] if j + 1 < len(L) and L[j + 1]["box"] == l["box"] else None
            same = nxt is not None and abs(nxt["sz"] - l["sz"]) < 0.6 and nxt["b"] == l["b"]
            t = l["t"].strip()
            if "b5" in E6 and same and wersaliki(t) and not wersaliki(nxt["t"]): same = False   # tytuł wersalikami nad tekstem
            boxn = sum(1 for m in L if m["box"] == l["box"])
            blok = boxn > 3 and l["sz"] < body * 1.12
            if "b3" in E6 and blok:   # E6 b3: „wyróżniony akapit” tylko, gdy ≥ 3 inne wiersze bloku mają ten sam styl
                blok = sum(1 for m in L if m is not l and m["box"] == l["box"] and abs(m["sz"] - l["sz"]) < 0.6 and m["b"] == l["b"]) >= 3
            start = t[0].isupper() or t[0].isdigit() or ("b3" in E6 and poczatek_e6(t))
            # E6 b1: wiersz w grafice (rysunek, schemat, obraz) zajmującej < 60% strony — etykieta rysunku, nie nagłówek
            cx = (l["x0"] + l["x1"]) / 2; cy = (l["top"] + l["bot"]) / 2
            graf = "b1" in E6 and any(x0 - 1 <= cx <= x1 + 1 and y0 - 1 <= cy <= y1 + 1 and (x1 - x0) * (y1 - y0) < 0.6 * pole
                                      for x0, y0, x1, y1 in p.get("grafika", []))
            why = [w for w, c in (("nie_pierwszy", not l["first"]), ("styl_jak_nastepny", same), ("blok>3", blok),
                                  ("mala_litera", not start), ("koniec_znak", t[-1] in ",-‐;"), ("grafika", graf)) if c]
            if why: l["role"] = "tekst"; l["why"] = "+".join(why)
    # 1.47: ten sam wiersz-„nagłówek” ≥ 8 razy na ≥ 3 stronach to etykieta powtarzana w treści, nie tytuł działu (imiona
    # postaci w dramatach WL: „GUŚLARZ” 12 pt ×200 — po odczytaniu kapitalików wzorzec oznaczał je jako nagłówki)
    rp = defaultdict(set); rc = Counter()
    for i, p in enumerate(P):
        for l in p["lines"]:
            if l["role"] == "nag": k = norm(l["t"]); rc[k] += 1; rp[k].add(i)
    for p in P:
        for l in p["lines"]:
            if l["role"] == "nag":
                k = norm(l["t"])
                if rc[k] >= 8 and len(rp[k]) >= 3: l["role"] = "tekst"; l["why"] = "powtarzany"
    # poziomy nagłówków typograficznych: ranga stopnia (≥ 3 wystąpienia), większy = wyższy; pogrubiony stopnia głównego = najniższy
    hs = Counter(round(l["sz"]) for p in P for l in p["lines"] if l["role"] == "nag")
    sizes = sorted([s for s, c in hs.items() if c >= 3 and s > round(body)], reverse=True)
    for p in P:
        for l in p["lines"]:
            if l["role"] == "nag":
                s = round(l["sz"]); l["lvl"] = min(3, sizes.index(s) + 1) if s in sizes else min(3, len(sizes) + 1)
    ol = outline_of(pdf)
    # zakładka sprawdzona: tytuł (znormalizowany) obecny w tekście strony celu albo sąsiedniej
    ptext = [norm(" ".join(l["t"] for l in p["lines"])) for p in P]
    for o in ol:
        tn = norm(o["t"]); o["ok"] = False
        if len(tn) < 2 or o["p"] < 1: continue
        probe = tn[:60]
        for q in (o["p"], o["p"] + 1, o["p"] - 1):
            if 1 <= q <= n and probe in ptext[q - 1]: o["ok"] = True; o["p_txt"] = q; break
        if not o["ok"]:
            ws = probe.split()
            for q in (o["p"], o["p"] + 1):
                if 1 <= q <= n and len(ws) >= 2 and sum(w in ptext[q - 1].split() for w in ws) >= 0.8 * len(ws):
                    o["ok"] = True; o["p_txt"] = q; break
    spis = printed_toc(P, ptext)
    wz = {"pdf": pdf, "strony": n, "body": body, "zakladki": ol, "spis": spis,
          "strony_wiersze": [[{k: l[k] for k in KLUCZE if k in l} for l in p["lines"]] for p in P],
          "strony_wym": [[round(p["w"], 1), round(p["h"], 1)] for p in P],
          "strony_grafika": [p.get("grafika", []) for p in P]}
    zm = ""
    if os.environ.get("WZ_ZAKLADKI") == "1":   # E4 (14.12): sprawdzone zakładki poprawiają etykiety nagłówków (zakladki.py)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from zakladki import popraw
        wz["e4"] = dict(popraw(wz)); zm = f", E4 {wz['e4']}"
    if dev_id:
        oznacz_dev(wz, dev_id, siatki)
    if tabele:
        wz["tabele"], wz["bez_siatki"] = tabele_pdf(pdf)
    with open(dst, "w", encoding="utf-8") as stream:
        json.dump(wz, stream, ensure_ascii=False)
    rc = Counter(l["role"] for p in wz["strony_wiersze"] for l in p)
    print(f"{dst}: stron {n}, body {body}, zakładki {len(ol)} (spr. {sum(o['ok'] for o in ol)}), spis {len(spis)}, role {dict(rc)}{zm}")


TOCLINE = re.compile(r"^(.*?[^\d\s.…·])[\s.…·_]{1,}(\d{1,4})$")


def printed_toc(P, ptext):
    """Drukowany spis: strony z ≥ 6 wierszami „tytuł … numer” i rosnącymi numerami; przesunięcie numeracji = moda
    (strona PDF, na której tytuł występuje) − numer."""
    n = len(P); cand = []
    for i, p in enumerate(P):
        rows = []
        for l in p["lines"]:
            m = TOCLINE.match(l["t"].strip())
            if m and re.search(r"[^\W\d_]{3}", m.group(1)): rows.append((m.group(1).strip(" .…"), int(m.group(2)), l))
        if len(rows) >= 6:
            nums = [r[1] for r in rows]; inc = sum(1 for a, b in zip(nums, nums[1:]) if b >= a)
            if inc >= 0.8 * (len(nums) - 1): cand.append((i, rows))
    if not cand: return []
    # tylko zwarty ciąg stron spisu (pierwszy klaster)
    first = cand[0][0]; ent = []
    for i, rows in cand:
        if i - first > 12: break
        for t, num, l in rows: ent.append({"t": t, "num": num, "sz": l["sz"], "x0": l["x0"], "strona_spisu": i + 1})
    offs = Counter()
    for e in ent:
        tn = norm(e["t"])[:50]
        if len(tn) < 4: continue
        for off in range(-40, 41):
            q = e["num"] + off
            if 1 <= q <= n and tn in ptext[q - 1] and q - 1 > first: offs[off] += 1
    off = offs.most_common(1)[0][0] if offs else 0
    xs = sorted({round(e["x0"] / 6) for e in ent})
    for e in ent:
        e["p"] = e["num"] + off; e["lvl"] = min(3, xs.index(round(e["x0"] / 6)) + 1)
        tn = norm(e["t"])[:50]
        e["ok"] = any(1 <= q <= n and tn in ptext[q - 1] for q in (e["p"], e["p"] + 1, e["p"] - 1))
    return ent


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], tabele="--tabele" in sys.argv[3:])
