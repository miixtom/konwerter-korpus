#!/usr/bin/env python3
"""Pary linia+tekst ze STARYCH DRUKÓW (K4): wzorzec Wikiźródeł jest dla całej strony, bez położenia wierszy —
wiersze z OCR Tesseracta (tsv: ramki), tekst wiersza z dopasowania wyrazów OCR do wzorca (difflib), z obsługą
przenoszenia wyrazów („przy-” / „jaciel”). Wiersz przyjęty, gdy ≥ 60% jego wyrazów zgadza się ze wzorcem i
podobieństwo znakowe ≥ 0,7 — błędny OCR nie wyznacza wzorca, tylko wskazuje, który fragment wzorca leży w wierszu.
TRUDNE=1 (trudne_brzegi.py): wiersze odrzucone tylko przez brzeg wracają, gdy sąsiednie wiersze wyznaczają ich tekst, a drugi czytnik go potwierdza;
nazwa z końcówką t: tt = trudny tekst, tl/tp/tb = śmieć z lewej/prawej/obu stron (wzorzec to sam tekst), tj = sam śmieć (wzorzec „¤”).
Użycie: k4_linie.py — zmienne: OUT, TRENING (dok.), TEST (dok.), MAXLINII (na stronę).
"""
import os, re, sys, json, glob, random, subprocess, tempfile, difflib, csv, io
from PIL import Image

K4 = os.environ.get("K4DOCS", "/home/claude/korpus/k4/docs"); OUT = os.environ.get("OUT", "/home/claude/korpus/trening/linie_k4")
NTR = int(os.environ.get("TRENING", "250")); NTE = int(os.environ.get("TEST", "60")); MAXL = int(os.environ.get("MAXLINII", "25"))
TD = os.environ.get("TD", "/home/claude/buss/apk/assets/tessdata")
OLD = {"ſ": "s", "ﬅ": "st", "ﬁ": "fi", "ﬂ": "fl", "ꝛ": "r", "­": ""}
HY = "-‐‑=⸗¬"          # dywiz przeniesienia (stare druki: też „=” i „⸗”); we wzorcu zawsze „-”


def key(w):
    w = "".join(OLD.get(c, c) for c in w).lower()
    return re.sub(r"[^\w]", "", w)


def page_lines(img, lang):
    r = subprocess.run(["tesseract", img, "-", "--psm", "3", "--tessdata-dir", TD, "-l", lang, "-c", "tessedit_create_tsv=1"], capture_output=True, text=True,
                       env=dict(os.environ, OMP_THREAD_LIMIT="1"))
    rows = list(csv.DictReader(io.StringIO(r.stdout), delimiter="\t", quoting=csv.QUOTE_NONE))
    lines = {}
    for w in rows:
        if w.get("level") != "5" or not (w.get("text") or "").strip(): continue
        k = (w["block_num"], w["par_num"], w["line_num"])
        lines.setdefault(k, []).append((w["text"], int(w["left"]), int(w["top"]), int(w["width"]), int(w["height"])))
    return [v for _, v in sorted(lines.items(), key=lambda kv: (min(x[2] for x in kv[1]), min(x[1] for x in kv[1])))]


def zapisz(im, l, base, line_gt):
    x0 = min(w[1] for w in l); y0 = min(w[2] for w in l); x1 = max(w[1] + w[3] for w in l); y1 = max(w[2] + w[4] for w in l)
    h = y1 - y0; px = max(4, int(0.3 * h)); py = max(2, int(0.12 * h))
    cr = im.crop((max(0, x0 - px), max(0, y0 - py), min(im.width, x1 + px), min(im.height, y1 + py)))
    if cr.height > 64: cr = cr.resize((max(1, cr.width * 64 // cr.height), 64), Image.LANCZOS)
    cr.convert("L").save(base + ".jpg", quality=88); open(base + ".gt.txt", "w", encoding="utf-8").write(line_gt + "\n")


def main():
    rr = random.Random(41); TRU = None
    if os.environ.get("TRUDNE"): import trudne_brzegi as TRU
    metas = sorted(glob.glob(f"{K4}/*/meta.json")); rr.shuffle(metas)
    tr = [m for m in metas if json.load(open(m)).get("podzial") != "kontrola"][:NTR]
    te = [m for m in metas if json.load(open(m)).get("podzial") == "kontrola"][:NTE]
    tot = {"trening": 0, "test": 0}
    SH = int(os.environ.get("SHARD", "0")); NSH = int(os.environ.get("NSHARD", "1"))
    tr = tr[SH::NSH]; te = te[SH::NSH]
    for split, lst in (("trening", tr), ("test", te)):
        os.makedirs(f"{OUT}/{split}", exist_ok=True)
        for m in lst:
            j = json.load(open(m)); D = os.path.dirname(m); ID = os.path.basename(D)
            lang = "pol" if j.get("jezyk", "pl").startswith("pl") else "eng"
            gt = open(f"{D}/gt.txt", encoding="utf-8").read()
            G = re.findall(r"\S+", gt); GK = [key(x) for x in G]
            ST = json.load(open(f"{D}/strony.json", encoding="utf-8")) if TRU else []; przyp = lambda i: i >= len(ST) or bool(ST[i].get("fns"))
            with tempfile.TemporaryDirectory() as t:
                subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", f"{D}/{ID}.pdf", f"{t}/p"], capture_output=True)
                for pi, img in enumerate(sorted(glob.glob(f"{t}/p*.png"))):
                    L = page_lines(img, lang)
                    if not L: continue
                    words = [w for l in L for w in l]; OK = [key(w[0]) for w in words]
                    sm = difflib.SequenceMatcher(None, OK, GK, autojunk=False)
                    o2g = {}
                    for tag, a, b, c, d in sm.get_opcodes():
                        if tag == "equal":
                            for k in range(b - a): o2g[a + k] = (c + k, True)
                        elif tag == "replace" and (b - a) == (d - c):
                            for k in range(b - a): o2g[a + k] = (c + k, False)
                    im = Image.open(img); idx = 0; prev_split = None; got = 0; wziete = set()
                    for nl, l in enumerate(L):
                        ids = list(range(idx, idx + len(l))); idx += len(l)
                        mp = [o2g.get(i) for i in ids]
                        # 1.40: przeniesienia. Bez tego wiersze z „wszyst-” na końcu i „kich” na początku nie miały dopasowania
                        # i odpadały — w liniach ze starych druków dywiz na końcu był w 0,2% (współczesne: ~15%), a model
                        # uczony na nich gubił dywiz i aplikacja nie sklejała wyrazu („wszyst kich”: 56 → 311 rozbitych wyrazów)
                        if len(l) >= 2 and l[-1][0][-1:] in HY and len(key(l[-1][0])) >= 1 and mp[-2] is not None:
                            gi = mp[-2][0] + 1
                            if gi < len(G) and key(G[gi]).startswith(key(l[-1][0])) and len(key(G[gi])) > len(key(l[-1][0])):
                                mp[-1] = (gi, True)
                        if prev_split and mp[0] is None and len(l) >= 2 and key(l[0][0]) == key(prev_split[1]):
                            mp[0] = (prev_split[0], True)
                        if got >= MAXL or None in (mp[0], mp[-1]) or sum(1 for x in mp if x and x[1]) < 0.6 * len(l) or len(l) < 2:
                            prev_split = None; continue
                        g0, g1 = mp[0][0], mp[-1][0]
                        if g1 < g0 or g1 - g0 > len(l) + 3: prev_split = None; continue
                        toks = G[g0:g1 + 1]
                        if prev_split and prev_split[0] == g0: toks[0] = prev_split[1]          # reszta przeniesionego wyrazu
                        prev_split = None
                        last = l[-1][0]
                        if last[-1:] in HY and len(last) > 1:
                            pre = key(last[:-1]); full = G[g1]
                            if key(full).startswith(pre) and len(key(full)) > len(pre):
                                # część wzorca do długości przedrostka OCR (liczona po literach)
                                n = 0; cut = 0
                                for ci, ch in enumerate(full):
                                    if key(ch): n += 1
                                    if n == len(pre): cut = ci + 1; break
                                toks[-1] = full[:cut] + "-"; prev_split = (g1, full[cut:])
                        line_gt = "".join(OLD.get(c, c) for c in " ".join(toks))
                        ocr = " ".join(w[0] for w in l)
                        if difflib.SequenceMatcher(None, ocr, line_gt).ratio() < 0.7 or len(line_gt) < 8: continue
                        if TRU and przyp(pi) and TRU.cyfry(ocr) > TRU.cyfry(line_gt): continue    # odsyłacz przypisu jest w druku, a we wzorcu go nie ma
                        zapisz(im, l, f"{OUT}/{split}/{ID}_{pi + 1}_{got:02d}", line_gt)
                        got += 1; tot[split] += 1; wziete.add(nl)
                    if TRU:
                        for k, (nl, rodz, tekst) in enumerate(TRU.szukaj(L, o2g, G, wziete, key, HY, im, przyp(pi))):
                            zapisz(im, L[nl], f"{OUT}/{split}/{ID}_{pi + 1}_{k:02d}t{rodz}", "".join(OLD.get(c, c) for c in tekst)); tot[split] += 1; TRU.ILE[rodz] += 1
            print(split, ID, tot, flush=True)
    print("gotowe", tot)
    if TRU: print("TRUDNE", json.dumps(TRU.ILE), flush=True)


if __name__ == "__main__":
    main()
