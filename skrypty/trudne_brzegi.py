"""Wiersze starych druków odrzucone przez k4_linie.py tylko dlatego, że OCR pomylił się na brzegu (diagnoza Codexa, KonwerterPDF #399).
Bez nich model widzi same łatwe brzegi: plama przed wierszem odczytana jako „1” usuwała wiersz z treningu, więc nic go nie uczyło, że to nie cyfra.

Tekst wiersza wyznaczają sąsiedzi: między ostatnim pewnym wyrazem poprzedniego wiersza a pierwszym następnego stoi dokładnie znany kawałek wzorca.
- na brzegu nie brakuje wyrazów wzorca, a OCR coś tam czyta → śmieć albo znak, którego wzorzec nie ma (numer wiersza, odsyłacz). Rozstrzyga drugi czytnik: widzi literę lub cyfrę = odrzucone;
- brakuje ich tyle, ile OCR pomylił → trudny tekst, przyjęty, gdy drugi czytnik czyta go zgodnie ze wzorcem;
- cały wiersz bez wyrazu i bez liter, a drugi czytnik też nic nie widzi → sam śmieć.
Na stronach z przypisami śmieci nie zbieramy, bo odsyłacz wygląda jak śmieć. Drugi czytnik: PP-OCR (RapidOCR, Apache 2.0); jego odczyt niczego nie wpisuje do wzorca."""
import collections, difflib, re, unicodedata
ILE = collections.Counter(); _OCR = None
cyfry = lambda s: sum(c.isdigit() for c in s)
plaski = lambda s: "".join(c for c in unicodedata.normalize("NFD", s.replace("ł", "l").replace("Ł", "L")) if c.isalnum()).lower()


def drugi(im):
    """Odczyt wiersza drugim czytnikiem → tekst (pusty, gdy niepewny)."""
    global _OCR
    import numpy as np
    if _OCR is None:
        import logging; from rapidocr import RapidOCR
        logging.disable(logging.WARNING); _OCR = RapidOCR(params={"EngineConfig.onnxruntime.intra_op_num_threads": 1, "EngineConfig.onnxruntime.inter_op_num_threads": 1})
    r = _OCR(np.asarray(im.convert("RGB")), use_det=False, use_cls=False, use_rec=True)
    return " ".join(t for t, s in zip(r.txts or (), r.scores or ()) if s >= 0.3)


def wycinek(im, l, m=0.3):
    x0 = min(w[1] for w in l); y0 = min(w[2] for w in l); x1 = max(w[1] + w[3] for w in l); y1 = max(w[2] + w[4] for w in l); h = y1 - y0
    return im.crop((max(0, int(x0 - m * h)), max(0, int(y0 - .12 * h)), min(im.width, int(x1 + m * h)), min(im.height, int(y1 + .12 * h))))


def szukaj(L, o2g, G, wziete, key, HY, im, przypisy, czytaj=None):
    """[(numer wiersza, rodzaj, tekst)]; rodzaj: t, l, p, b, j."""
    czytaj = czytaj or drugi; out = []; W = []; i = 0
    for l in L:
        M = [(k, o2g[i + k][0]) for k in range(len(l)) if o2g.get(i + k, (0, 0))[1] and len(key(l[k][0])) >= 2]; i += len(l); W.append(M)
    for n, l in enumerate(L):
        if n in wziete: continue
        M = W[n]
        if not M:
            # sam śmieć: krótki wiersz bez słów; żadnych liter także u drugiego czytnika
            if przypisy or len(l) > 6 or any(len(key(w[0])) > 2 for w in l): continue
            h = max(w[2] + w[4] for w in l) - min(w[2] for w in l); ILE["kandydat j"] += 1
            if 12 <= h <= 160 and not plaski(czytaj(wycinek(im, l))): out.append((n, "j", "¤"))
            continue
        if len(M) < max(2, 0.4 * len(l)) or any(b <= a for (_, a), (_, b) in zip(M, M[1:])) or M[-1][1] - M[0][1] > len(l) + 3: continue
        # granice: najbliższe pewne wyrazy przed i za wierszem; sąsiad z przeniesieniem nie wyznacza granicy
        a = b = None
        if n and W[n - 1] and L[n - 1][-1][0][-1:] not in HY: q = W[n - 1][-1]; a = q[1] if q[0] == len(L[n - 1]) - 1 else None
        if n + 1 < len(L) and W[n + 1] and l[-1][0][-1:] not in HY: q = W[n + 1][0]; b = q[1] if q[0] == 0 else None
        lo, hi = M[0][0], len(l) - 1 - M[-1][0]                       # wyrazy OCR na brzegach bez pary we wzorcu
        bl = M[0][1] - a - 1 if a is not None else None; bp = b - M[-1][1] - 1 if b is not None else None
        if lo == 0 and bl is None: bl = 0                             # brzeg pewny sam z siebie
        if hi == 0 and bp is None: bp = 0
        if bl is None or bp is None or not (0 <= bl <= lo + 1 and 0 <= bp <= hi + 1) or lo == 0 and bl or hi == 0 and bp: continue
        tekst = " ".join(G[M[0][1] - bl:M[-1][1] + bp + 1]); sm = ("l" if lo and not bl else "") + ("p" if hi and not bp else "")
        # „severity ?”, „“ Well”: przestankowanie z odstępem jest częścią tekstu, we wzorcu stoi przy wyrazie (obejrzana próbka 1.01: większość dawnych „śmieci na brzegu”)
        samo = lambda W: all(not key(w[0]) for w in W)
        if "l" in sm and samo(l[:lo]) and not tekst[0].isalnum(): sm = sm.replace("l", "")
        if "p" in sm and samo(l[len(l) - hi:]) and not tekst[-1].isalnum(): sm = sm.replace("p", "")
        if len(tekst) < 8 or not (lo or hi): continue
        ILE["kandydat " + ("śmieć" if sm else "tekst")] += 1
        if sm and (przypisy or any(len(key(w[0])) > 3 for w in (l[:lo] if "l" in sm else []) + (l[len(l) - hi:] if "p" in sm else []))): continue
        d, t = plaski(czytaj(wycinek(im, l))), plaski(tekst); s = difflib.SequenceMatcher(None, d, t, autojunk=False)
        if s.ratio() < 0.85: ILE["niepotwierdzone"] += 1; continue
        B = [x for x in s.get_matching_blocks() if x.size >= 3]
        if not B or sm and (d[:B[0].a] and not B[0].b or d[B[-1].a + B[-1].size:] and B[-1].b + B[-1].size == len(t)): ILE["drugi czytnik też widzi znak"] += 1; continue
        out.append((n, {"": "t", "l": "l", "p": "p", "lp": "b"}[sm], tekst))
    return out
