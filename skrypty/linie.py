#!/usr/bin/env python3
"""Pary do treningu OCR: wycinek linii ze ZNISZCZONEGO skanu + dokładny tekst tej linii z warstwy PDF.

Źródła: K5 (prawdziwe współczesne PDF-y) i K6 (synteza) — oba mają digital.pdf (te same strony, wektorowo)
i parametry zniszczenia (kąt obrotu). Linie z `pdftotext -bbox-layout`, skan obrócony z powrotem o −kąt,
wycinek z marginesem. Podział: meta.podzial == "kontrola" → test, reszta → trening.
Wynik: OUT/{trening,test}/<doc>_<s>_<n>.png + .gt.txt (+ lista.txt). Zmienne: ZRODLA, OUT, MAXDOK, MAXLINII.
"""
import os, re, sys, json, glob, random, subprocess, tempfile, html
from PIL import Image

ZR = os.environ.get("ZRODLA", "/home/claude/korpus/k5/docs,/home/claude/korpus/k6/docs").split(",")
OUT = os.environ.get("OUT", "/home/claude/korpus/trening/linie")
MAXDOK = int(os.environ.get("MAXDOK", "100000")); MAXL = int(os.environ.get("MAXLINII", "40"))
LIG = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl", "­": "", "‑": "-"}


_DIA = "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ"
def clean_gt(t):
    """1.39: wzorzec linii z warstwy PDF — oderwane ogonki („wskazuj ą”, „cz ę ś ci”: osobne glify w PDF) sklejane;
    linia ze spacjowaniem liter („A k a d e m i i”) pomijana (None) — uczyła model wstawiać spacje"""
    for _ in range(4):
        t2 = re.sub(rf"(?<=\w)((?: [{_DIA}](?!\w))+) ?(?=\w)", lambda m: m.group(1).replace(" ", ""), t)
        if t2 == t: break
        t = t2
    t = re.sub(rf"(?<=\w) ([{_DIA}])(?=[\s.,;:!?)]|$)", r"\1", t)
    t = re.sub(rf"(^|[\s(„\"]) ?([{_DIA}]) (?=\w)", r"\1\2", t)
    if re.search(r"(?:(?<!\S)[^\W\d_](?!\S)\s+){3,}", t): return None
    return t


def lines_of(pdf, page):
    x = subprocess.run(["pdftotext", "-f", str(page), "-l", str(page), "-cropbox", "-bbox-layout", pdf, "-"], capture_output=True, text=True).stdout
    pg = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', x)
    if not pg: return None, []
    W, H = float(pg.group(1)), float(pg.group(2)); out = []
    for m in re.finditer(r"<line xMin=\"([\d.]+)\" yMin=\"([\d.]+)\" xMax=\"([\d.]+)\" yMax=\"([\d.]+)\">(.*?)</line>", x, re.S):
        ws = re.findall(r'<word xMin="([\d.]+)" yMin="[\d.]+" xMax="([\d.]+)" yMax="[\d.]+">(.*?)</word>', m.group(5), re.S)
        # 1.39: odstęp między „wyrazami” węższy niż 12% wysokości wiersza to nie spacja, tylko osobny glif w PDF
        # („oś rodki”, „ró wnoprawne” — polska litera jako osobny znak); na obrazie skanu spacji nie ma
        lh = float(m.group(4)) - float(m.group(2)); t = ""
        for i, (x0, x1, w) in enumerate(ws):
            if i and float(x0) - float(ws[i - 1][1]) >= 0.12 * lh: t += " "
            t += html.unescape(w)
        # 1.40: miękki dywiz na końcu wiersza jest na skanie widoczny („wszyst-”) — we wzorcu „-”, nie znika
        t = t.rstrip()
        if t.endswith("\u00ad"): t = t[:-1] + "-"
        for a, b in LIG.items(): t = t.replace(a, b)
        t = clean_gt(t.strip())
        if t is None: continue
        out.append((float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), t))
    return (W, H), out


def extract(D, j, rr, out=None, maxl=None):
    """linie jednego dokumentu → out/{trening,test}; zwraca liczbę linii"""
    out = out or OUT; maxl = maxl or MAXL
    ID = os.path.basename(D); k_all = 0
    if not os.path.exists(f"{D}/digital.pdf") or not os.path.exists(f"{D}/{ID}.pdf"): return 0
    split = "test" if j.get("podzial") == "kontrola" else "trening"
    os.makedirs(f"{out}/{split}", exist_ok=True)
    params = j.get("zniszczenie") or []
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdfimages", "-png", f"{D}/{ID}.pdf", f"{t}/s"], capture_output=True)
        for pi, sp in enumerate(sorted(glob.glob(f"{t}/s-*.png"))):
            (wh, ls) = lines_of(f"{D}/digital.pdf", pi + 1)
            if not wh or not ls: continue
            im = Image.open(sp).convert("L")
            kat = (params[pi] if pi < len(params) else {}).get("kat", 0.0)
            if kat: im = im.rotate(-kat, resample=Image.BICUBIC, expand=False, fillcolor=255)
            sx = im.width / wh[0]; sy = im.height / wh[1]
            rr.shuffle(ls); k = 0
            for (x0, y0, x1, y1, txt) in ls:
                if k >= maxl: break
                if len(txt) < 3 or (y1 - y0) > 40 or (x1 - x0) < 15: continue      # bez pojedynczych znaków i wielkich tytułów
                h = (y1 - y0) * sy; px = max(4, int(0.3 * h)); py = max(2, int(0.08 * h))   # ramka pdftotext ma już wydłużenia liter
                box = (max(0, int(x0 * sx) - px), max(0, int(y0 * sy) - py), min(im.width, int(x1 * sx) + px), min(im.height, int(y1 * sy) + py))
                if box[2] - box[0] < 20 or box[3] - box[1] < 8: continue
                base = f"{out}/{split}/{ID}_{pi + 1}_{k:02d}"
                cr = im.crop(box)
                if cr.height > 64: cr = cr.resize((max(1, cr.width * 64 // cr.height), 64), Image.LANCZOS)   # LSTM i tak skaluje do 36–48 px
                cr.save(base + ".jpg", quality=88)        # szum skanu: PNG ~55 KB na linię, JPEG ~12 KB
                open(base + ".gt.txt", "w", encoding="utf-8").write(txt + "\n")
                k += 1; k_all += 1
    return k_all


def main():
    rr = random.Random(11)
    for s in ("trening", "test"): os.makedirs(f"{OUT}/{s}", exist_ok=True)
    docs = []
    for z in ZR: docs += sorted(glob.glob(f"{z}/*/meta.json"))
    rr.shuffle(docs); n = 0; nd = 0
    for m in docs[:MAXDOK]:
        j = json.load(open(m, encoding="utf-8"))
        if j.get("wyklucz"): continue
        n += extract(os.path.dirname(m), j, rr); nd += 1
        if nd % 50 == 0: print(nd, "dok.", n, "linii", flush=True)
    print("gotowe", nd, "dok.", n, "linii")


if __name__ == "__main__":
    main()
