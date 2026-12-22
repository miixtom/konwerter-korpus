#!/usr/bin/env python3
"""Syntetyczne tabele z dokładnym wzorcem struktury — uzupełnienie bazy tabel z prawdziwych skanów.

Słownictwo i liczby pochodzą z warstwy tekstu dokumentów shardu (digital.pdf), więc język i dziedzina
odpowiadają prawdziwym publikacjom. Style: pełna siatka, linie poziome (booktabs), sama ramka, bez linii,
zebra, cieniowany nagłówek, częściowe linie pionowe; nagłówki dwupoziomowe ze scaleniami; komórki
wielowierszowe; liczby w formacie PL/EN; puste pola i myślniki. Zniszczenia: papier, szum, rozmycie,
zmiana rozdzielczości, rozlanie/wytarcie farby, JPEG, mały przekos.

Użycie: tabele_synt.py <katalog docs> <katalog wyjścia> <liczba> [ziarno]
Zmienne: JEZYK (pl|en; domyślnie z meta.json), FONTY (katalog z .ttf; domyślnie systemowe).
Wynik: <wyj>/S<ziarno>_<nr>.jpg + .json w formacie tabele_wyciag.py (+ "synt": true, "styl").
"""
import os, sys, json, re, random, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

WORD = re.compile(r"[^\W\d_][^\W\d_\-’']{1,18}", re.U)


def slownictwo(src):
    words, lang = [], {}
    try:
        import fitz
    except Exception:
        fitz = None
    for ID in sorted(os.listdir(src)) if os.path.isdir(src) else []:
        p = f"{src}/{ID}/digital.pdf"
        try:
            m = json.load(open(f"{src}/{ID}/meta.json", encoding="utf-8"))
            lang[m.get("jezyk")] = lang.get(m.get("jezyk"), 0) + 1
        except Exception:
            pass
        if fitz is None or not os.path.exists(p): continue
        try:
            d = fitz.open(p)
            for pg in d:
                words += WORD.findall(pg.get_text())
                if len(words) > 400000: break
        except Exception:
            continue
        if len(words) > 400000: break
    jez = max(lang, key=lang.get) if lang else None
    return words, jez


ZAPAS = {"pl": "badanie wynik grupa próba średnia wartość liczba okres rok wiek płeć kobiety mężczyźni ogółem razem "
               "województwo powiat gmina miasto wieś udział zmiana wzrost spadek źródło opracowanie własne dane "
               "ocena wskaźnik koszt przychód zysk struktura poziom wysoki niski średni brak tak nie inne",
         "en": "study result group sample mean value number period year age sex women men total region county city "
               "rural share change increase decrease source own data score index cost revenue profit structure level "
               "high low medium none yes no other control treatment baseline follow up"}


def fonty():
    d = os.environ.get("FONTY")
    pats = [f"{d}/**/*.ttf"] if d else ["/usr/share/fonts/truetype/**/*.ttf", "/usr/share/fonts/opentype/**/*.otf"]
    fs = [f for p in pats for f in glob.glob(p, recursive=True)]
    ok = [f for f in fs if re.search(r"(DejaVu|Liberation|Noto(Sans|Serif)-|FreeS|Lato|OpenSans|Carlito|Caladea|Gentium|Ubuntu)", f)
          and not re.search(r"(Mono|CJK|Emoji|Symbol|Math|Extra|Light|Thin|Hairline)", f)]
    return ok or fs


def liczba(r, jez):
    k = r.random()
    if k < 0.45:
        v = r.choice([r.randint(0, 99), r.randint(100, 9999), r.randint(10000, 9999999)])
        s = f"{v:,}"
        return s.replace(",", " " if r.random() < 0.5 else " ") if jez == "pl" else s
    if k < 0.8:
        v = r.uniform(0, 1000) * r.choice([0.01, 0.1, 1, 10]); dz = r.choice([1, 1, 2, 2, 3])
        s = f"{v:,.{dz}f}"
        if jez == "pl": s = s.replace(",", " ").replace(".", ",")
        return s
    if k < 0.9:
        v = r.uniform(0, 100); s = f"{v:.1f}"
        if jez == "pl": s = s.replace(".", ",")
        return s + r.choice(["%", " %"])
    if k < 0.95:
        return r.choice(["–", "-", "—", "x", "b.d.", "n/a"]) if jez != "pl" else r.choice(["–", "-", "—", "x", "b.d."])
    a, b = r.randint(1, 99), r.randint(1, 99)
    return f"{a}–{b}" if r.random() < 0.5 else f"{r.randint(1990, 2025)}"


def fraza(r, words, n):
    return " ".join(r.choice(words) for _ in range(n))


def zawin(draw, txt, font, maxw):
    lines, cur = [], ""
    for w in txt.split(" "):
        t = (cur + " " + w).strip()
        if cur and draw.textlength(t, font=font) > maxw:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur: lines.append(cur)
    return lines


def generuj(r, words, jez, fts, nr_id):
    # 22.12: „czesciowe” (linie pionowe bez poziomych) częściej — takie tabele aplikacja oddawała jako zwykły tekst
    style = r.choice(["siatka", "siatka", "poziome", "poziome", "poziome", "ramka", "brak", "brak", "zebra", "naglowek", "czesciowe", "czesciowe", "czesciowe"])
    wiele = r.random() < 0.3                                 # tekst w kilku wierszach także poza pierwszą kolumną
    nc = r.choice([2, 3, 3, 4, 4, 5, 5, 6, 7, 8]); nbody = r.randint(2, 22)
    hdr2 = nc >= 4 and r.random() < 0.3                      # nagłówek dwupoziomowy ze scaleniem
    fsz = r.randint(15, 34); f = fts[r.randrange(len(fts))]
    try:
        font = ImageFont.truetype(f, fsz)
        bold = ImageFont.truetype(next((b for b in fts if os.path.basename(f).split("-")[0] in b and "Bold" in b), f), fsz)
    except Exception:
        font = bold = ImageFont.load_default()
    num_col = [c > 0 and r.random() < 0.75 for c in range(nc)]
    if r.random() < 0.15: num_col[0] = True                  # tabela czysto liczbowa
    pad = max(4, int(fsz * r.uniform(0.25, 0.7))); lh = int(fsz * r.uniform(1.15, 1.4))
    im0 = Image.new("L", (10, 10)); dr0 = ImageDraw.Draw(im0)
    # treść
    nh = 2 if hdr2 else 1
    grid = []   # [wiersz][kol] = (tekst, rs, cs) albo None (pokryte scaleniem)
    if hdr2:
        top = [None] * nc; c = 0
        top[0] = (fraza(r, words, r.randint(1, 2)), 2, 1); c = 1
        while c < nc:
            span = min(nc - c, r.choice([1, 2, 2, 3]))
            top[c] = (fraza(r, words, r.randint(1, 3)), 1 if span > 1 else 2, span)
            for k in range(1, span): top[c + k] = None
            c += span
        sub = [None] * nc
        for c in range(1, nc):
            covered = any(top[k] and k <= c < k + top[k][2] and top[k][1] == 2 for k in range(nc))
            sub[c] = None if covered else (fraza(r, words, r.randint(1, 2)) if r.random() < 0.6 else str(r.randint(1990, 2025)), 1, 1)
        grid += [top, sub]
    else:
        grid.append([(fraza(r, words, r.randint(1, 3)), 1, 1) for _ in range(nc)])
    for _ in range(nbody):
        row = []
        for c in range(nc):
            if num_col[c]: t = liczba(r, jez)
            else: t = fraza(r, words, r.choice([1, 1, 2, 2, 3, 4, 6]) if c == 0 else r.choice([2, 4, 6, 9, 14]) if wiele else r.choice([1, 1, 2]))
            if r.random() < 0.04: t = ""
            row.append((t, 1, 1))
        grid.append(row)
    if nbody >= 4 and r.random() < 0.25:                     # pierwsza kolumna scalona w pionie (grupy wierszy)
        i = nh
        while i < nh + nbody:
            k = min(r.choice([1, 2, 2, 3, 4]), nh + nbody - i)
            grid[i][0] = (fraza(r, words, r.randint(1, 3)), k, 1)
            for q in range(i + 1, i + k): grid[q][0] = None
            i += k
    elif r.random() < 0.2:                                     # wiersz „Razem/Ogółem” albo scalona etykieta grupy
        if r.random() < 0.5:
            grid.insert(nh + r.randrange(max(1, nbody // 2)), [(fraza(r, words, r.randint(1, 3)), 1, nc)] + [None] * (nc - 1))
    nrw = len(grid)
    # szerokości kolumn
    maxw = [0] * nc
    for row in grid:
        for c, cell in enumerate(row):
            if cell and cell[2] == 1:
                maxw[c] = max(maxw[c], dr0.textlength(cell[0], font=font))
    lim = [fsz * (r.uniform(8, 16) if not num_col[c] else 12) for c in range(nc)]
    colw = [int(min(max(m, fsz * 1.5), lim[c]) + 2 * pad) + 3 for c, m in enumerate(maxw)]
    xs = [0]
    for w in colw: xs.append(xs[-1] + w)
    # wysokości wierszy (zawijanie)
    lay = []
    for ri, row in enumerate(grid):
        lr = []
        for c, cell in enumerate(row):
            if not cell: lr.append(None); continue
            w = xs[c + cell[2]] - xs[c] - 2 * pad
            lr.append([] if not cell[0] else [cell[0]] if (num_col[c] and ri >= nh) else zawin(dr0, cell[0], bold if ri < nh else font, w))
        lay.append(lr)
    rh = []
    for ri, row in enumerate(grid):
        need = 1
        for c, cell in enumerate(row):
            if cell and cell[1] == 1: need = max(need, len(lay[ri][c]))
        rh.append(need * lh + 2 * pad)
    for ri, row in enumerate(grid):                          # scalenia pionowe: dopełnij wysokość
        for c, cell in enumerate(row):
            if cell and cell[1] > 1:
                need = len(lay[ri][c]) * lh + 2 * pad; have = sum(rh[ri:ri + cell[1]])
                if need > have: rh[ri + cell[1] - 1] += need - have
    ys = [0]
    for h in rh: ys.append(ys[-1] + h)
    M = r.randint(8, 40)
    W, H = xs[-1] + 2 * M, ys[-1] + 2 * M
    paper = r.randint(215, 255)
    im = Image.new("L", (W, H), paper); dr = ImageDraw.Draw(im)
    ink = r.randint(0, 70); lw = r.choice([1, 1, 2, 2, 3])
    X = lambda x: x + M; Y = lambda y: y + M
    if style == "zebra":
        sh = paper - r.randint(12, 40)
        for ri in range(nh, nrw, 2): dr.rectangle([X(0), Y(ys[ri]), X(xs[-1]), Y(ys[ri + 1])], fill=sh)
    if style in ("naglowek", "zebra") and r.random() < 0.8:
        dr.rectangle([X(0), Y(0), X(xs[-1]), Y(ys[nh])], fill=paper - r.randint(25, 70))
    def hl(y, w=lw): dr.line([X(0), Y(y), X(xs[-1]), Y(y)], fill=ink, width=w)
    def vl(x, y0=0, y1=None): dr.line([X(x), Y(y0), X(x), Y(ys[-1] if y1 is None else y1)], fill=ink, width=lw)
    if style == "siatka":
        for ri, row in enumerate(grid):
            for c, cell in enumerate(row):
                if cell:
                    dr.rectangle([X(xs[c]), Y(ys[ri]), X(xs[c + cell[2]]), Y(ys[ri + cell[1]])], outline=ink, width=lw)
    elif style in ("poziome", "naglowek", "zebra"):
        hl(0, lw + 1); hl(ys[nh]); hl(ys[-1], lw + 1)
        if hdr2:   # linie pod grupami nagłówka (cmidrule)
            for c, cell in enumerate(grid[0]):
                if cell and cell[2] > 1: dr.line([X(xs[c] + pad), Y(ys[1]), X(xs[c + cell[2]] - pad), Y(ys[1])], fill=ink, width=1)
    elif style == "ramka":
        dr.rectangle([X(0), Y(0), X(xs[-1]), Y(ys[-1])], outline=ink, width=lw); hl(ys[nh])
    elif style == "czesciowe":
        hl(0); hl(ys[nh]); hl(ys[-1])
        for c in range(1, nc): vl(xs[c])
    # tekst
    cells = []
    for ri, row in enumerate(grid):
        for c, cell in enumerate(row):
            if not cell: continue
            x0, x1 = xs[c], xs[c + cell[2]]; y0, y1 = ys[ri], ys[ri + cell[1]]
            ls = lay[ri][c]; fnt = bold if ri < nh and r.random() < 0.7 else font
            ty = y0 + pad + ((y1 - y0 - 2 * pad) - len(ls) * lh) // 2 if (ri < nh or cell[1] > 1) else y0 + pad
            for li, s in enumerate(ls):
                tw = dr.textlength(s, font=fnt)
                if ri < nh: tx = x0 + (x1 - x0 - tw) / 2
                elif num_col[c] and ri >= nh: tx = x1 - pad - tw
                else: tx = x0 + pad
                dr.text((X(tx), Y(ty + li * lh)), s, font=fnt, fill=ink)
            cells.append(dict(r=ri, c=c, rs=cell[1], cs=cell[2], box=[X(x0), Y(y0), X(x1), Y(y1)], text=" ".join(ls)))
    rows = [[Y(ys[i]), Y(ys[i + 1])] for i in range(nrw)]
    cols = [[X(xs[i]), X(xs[i + 1])] for i in range(nc)]
    im, kat = zniszcz(r, im, paper, fsz, lw)
    return im, dict(doc=f"S{nr_id}", page=0, dpi=300, kat=kat, w=im.width, h=im.height, rows=rows, cols=cols, cells=cells,
                    podzial="synt", jezyk=jez, synt=True, styl=style + ("+h2" if hdr2 else ""))


def zniszcz(r, im, paper, fsz, lw):
    kat = 0.0
    if r.random() < 0.5:                                     # mały przekos — ramki zostają w układzie sprzed obrotu
        kat = round(r.uniform(-0.35, 0.35), 2); im = im.rotate(kat, resample=Image.BICUBIC, fillcolor=paper)
    if r.random() < 0.15:                                    # rozlanie farby (ciemniej, grubiej)
        im = im.filter(ImageFilter.MinFilter(3))
    elif r.random() < 0.15 and fsz >= 24 and lw >= 2:        # wytarcie farby — tylko gdy kreski to przeżyją
        im = im.filter(ImageFilter.MaxFilter(3))
    if r.random() < 0.6:                                     # niższa rozdzielczość skanu
        k = r.uniform(0.45, 0.9); w, h = im.size
        im = im.resize((max(8, int(w * k)), max(8, int(h * k))), Image.BILINEAR).resize((w, h), Image.BICUBIC)
    if r.random() < 0.5: im = im.filter(ImageFilter.GaussianBlur(r.uniform(0.3, 1.1)))
    a = np.asarray(im).astype(np.float32)
    if r.random() < 0.7: a += np.random.default_rng(r.randrange(1 << 30)).normal(0, r.uniform(2, 14), a.shape)
    if r.random() < 0.3:                                     # nierówne oświetlenie / plama
        h, w = a.shape; yy, xx = np.mgrid[0:h, 0:w]
        a -= r.uniform(5, 30) * np.exp(-(((xx - r.uniform(0, w)) / (w * 0.6)) ** 2 + ((yy - r.uniform(0, h)) / (h * 0.6)) ** 2))
    if r.random() < 0.2:                                     # pieprz i sól
        m = np.random.default_rng(r.randrange(1 << 30)).random(a.shape)
        a[m < 0.002] = 30; a[m > 0.998] = 250
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return im, kat


def main(src, out, n, seed):
    os.makedirs(out, exist_ok=True)
    r = random.Random(seed)
    words, jez = slownictwo(src)
    jez = os.environ.get("JEZYK") or jez or "pl"
    words = [w for w in words if len(w) >= 2] or ZAPAS.get(jez, ZAPAS["en"]).split()
    if len(set(words)) < 200: words += ZAPAS.get(jez, ZAPAS["en"]).split() * 3
    fts = fonty()
    if not fts: print("brak fontów"); return
    k = 0
    for i in range(n):
        try:
            im, js = generuj(r, words, jez, fts, f"{seed}_{i}")
        except Exception as e:
            print("błąd", i, e); continue
        if max(im.size) > 1800:
            s = 1800 / max(im.size); im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
            sc = lambda v: round(v * s, 1)
            js["rows"] = [[sc(a), sc(b)] for a, b in js["rows"]]; js["cols"] = [[sc(a), sc(b)] for a, b in js["cols"]]
            for c in js["cells"]: c["box"] = [sc(v) for v in c["box"]]
            js["w"], js["h"] = im.width, im.height
        name = f"S{seed}_{i:05d}"
        im.save(f"{out}/{name}.jpg", quality=r.randint(40, 90))
        json.dump(js, open(f"{out}/{name}.json", "w", encoding="utf-8"), ensure_ascii=False)
        k += 1
    print(f"tabele syntetyczne: {k} ({jez}, {len(fts)} fontów, {len(set(words))} słów)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 1)
