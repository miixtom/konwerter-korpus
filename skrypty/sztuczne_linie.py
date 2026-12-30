#!/usr/bin/env python3
"""Strony sztuczne ze znakami rzadkimi: tekst z linii TRENINGOWYCH z czystych źródeł (nigdy z testu), czcionki OFL z Google Fonts.
  python3 sztuczne_linie.py <katalogi z linie/trening, po przecinku> <znaki.txt> <linii> <katalog wynikowy> [min. wystąpień znaku]
Strona powstaje jako PDF, potem ta sama droga co prawdziwe publikacje: skan zniszczony (k5_pobierz.degrade) i wycinki (linie.extract).
Wynik: <katalog>/linie/trening/SZ-*, <katalog>/czcionki.json (adres, licencja, suma SHA-256 każdej czcionki)."""
import collections, glob, hashlib, json, os, random, re, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fitz, k5_pobierz as K, linie, licencje

FB = "https://raw.githubusercontent.com/google/fonts/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/"
CZ = """crimsontext/CrimsonText-Regular crimsontext/CrimsonText-Italic lato/Lato-Regular ptserif/PT_Serif-Web-Regular ptserif/PT_Serif-Web-Italic
ptsans/PT_Sans-Web-Regular gentiumbookplus/GentiumBookPlus-Regular gentiumbookplus/GentiumBookPlus-Italic ibmplexserif/IBMPlexSerif-Regular
firasans/FiraSans-Regular firasans/FiraSans-Italic oldstandardtt/OldStandard-Regular spectral/Spectral-Regular cardo/Cardo-Regular""".split()
# Znaki, które mają sens tylko w otoczeniu; {a} {b} {c} to losowe liczby, {w} wyraz z tekstu.
SZ = {"±": ["{a} ± {b}", "{a}±{b}"], "×": ["{a} × {b}", "{a}×{b} mm", "{b} × 10"], "°": ["{b}°C", "{b} °C", "{b}°"], "≤": ["p ≤ {c}", "≤ {a}"], "≥": ["≥ {a}", "n ≥ {b}"],
      "−": ["−{a}", "{a} − {b}"], "–": ["{a}–{b}", "{w} – {w}", "{w} –"], "—": ["{w} — {w}", "{w}—{w}"], "…": ["{w}…", "… {w}", "[…]"], "•": ["• {w}"], "·": ["{a}·{b}", "· {w}"],
      "’": ["{w}’s", "’{w}’", "l’{w}"], "‘": ["‘{w}’"], "“": ["“{w}”", "“{w} {w}”"], "”": ["“{w}”", "{w}.”"], "„": ["„{w}”", "„{w} {w}”"], "§": ["§ {b}", "§§ {b}–{b}"], "€": ["€{a}", "{a} €"],
      "£": ["£{b}", "£{a}"], "$": ["${a}", "${b}"], "¥": ["¥{b}"], "©": ["© {b} {w}"], "®": ["{w}®"], "™": ["{w}™"], "«": ["«{w}»", "«{w} {w}»"], "»": ["«{w}»"], "²": ["{b} m²", "R² = {c}"],
      "³": ["{b} cm³", "{a} m³"], "¹": ["{w}¹"], "½": ["{b}½", "½"], "¼": ["{b}¼"], "¾": ["{b}¾"], "†": ["† {w}", "{w}†"], "‡": ["{w}‡"], "′": ["{b}′"], "″": ["{b}′ {b}″"], "→": ["{w} → {w}"],
      "≈": ["≈ {a}"], "%": ["{a}%", "{b} %"], "#": ["#{b}"], "@": ["{w}@{w}.pl"], "&": ["{w} & {w}"], "=": ["n = {b}"], "+": ["{a} + {b}"], "<": ["p < {c}"], ">": ["> {a}"], "[": ["[{b}]"], "]": ["[{b}, {b}]"],
      "{": ["{{{w}}}"], "}": ["{{{w}}}"], "|": ["{a} | {b}"], "\\": ["{w}\\{w}"], "_": ["{w}_{b}"], "~": ["~{b}"], "^": ["{b}^{b}"], "*": ["{w}*", "* {w}"], "/": ["{b}/{b}"], "¢": ["{b}¢"], "¿": ["¿{w}?"], "¡": ["¡{w}!"]}
BAZA = {"ß": "s", "æ": "e", "Æ": "E", "œ": "e", "Œ": "E", "ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "ı": "i"}


def baza(c):
    import unicodedata
    return BAZA.get(c) or unicodedata.normalize("NFD", c)[0]


def wstaw(c, t, rr):
    """Linia t z wplecionym znakiem c; None, gdy się nie da."""
    w = t.split(); sl = [x.strip(".,;:()[]„”“\"'") for x in w]; sl = [x for x in sl if x.isalpha()] or ["and"]
    if c.isalpha() and not c.isascii() and ord(c) < 0x250:
        k = [i for i, x in enumerate(w) if baza(c) in x]
        if not k: return None
        i = rr.choice(k); p = rr.choice([m.start() for m in re.finditer(re.escape(baza(c)), w[i])]); w[i] = w[i][:p] + c + w[i][p + 1:]; return " ".join(w)
    if c in SZ: s = rr.choice(SZ[c])
    else: s = rr.choice(["{w} " + c.replace("{", "{{").replace("}", "}}"), c.replace("{", "{{").replace("}", "}}") + " = {a}"])
    s = re.sub(r"(?<!\{)\{([abcw])\}(?!\}\})|\{\{\{w\}\}\}", lambda m: "{" + rr.choice(sl) + "}" if not m[1] else dict(a=f"{rr.uniform(0, 200):.{rr.randint(1, 2)}f}".replace(".", rr.choice(".,")),
        b=str(rr.randint(1, rr.choice([9, 99, 999]))), c="0" + rr.choice(".,") + rr.choice(["05", "01", "001"]), w=rr.choice(sl))[m[1]], s)
    i = rr.randint(0, len(w)); return " ".join(w[:i] + [s] + w[i:])


def main():
    kat, zn, ile, W = sys.argv[1].split(","), [c for c in open(sys.argv[2], encoding="utf-8").read().split() if len(c) == 1], int(sys.argv[3]), sys.argv[4]; mn = int(([*sys.argv, "150"][5]))
    cz, nc = map(int, os.environ.get("CZESC", "0/1").split("/"))              # kilka procesów naraz: osobne ziarno i numery
    K.OUT = W; os.makedirs(W + "/f", exist_ok=True); rr = random.Random(77 + cz); T = []
    for k in kat:
        for f in sorted(glob.glob(k + "/**/trening/*.gt.txt", recursive=True)): T.append(open(f, encoding="utf-8").read().strip())
    licz = collections.Counter("".join(T)); T = [t for t in T if 25 <= len(t) <= 75]; assert len(T) > 100, "za mało tekstu"
    F = []; spis = []
    for c in CZ:
        p = f"{W}/f/{os.path.basename(c)}.ttf"
        if not os.path.exists(p): urllib.request.urlretrieve(FB + c + ".ttf", p)
        F.append((fitz.Font(fontfile=p), c)); spis.append(dict(czcionka=os.path.basename(c), adres=FB + c + ".ttf", licencja="SIL Open Font License 1.1", tekst_licencji=FB + c.split("/")[0] + "/OFL.txt", sha256=hashlib.sha256(open(p, "rb").read()).hexdigest()))
    json.dump(spis, open(f"{W}/czcionki.json", "w"), ensure_ascii=False, indent=0)
    # braki do progu, najwyżej 20 wystąpień jednego znaku na 1000 linii; reszta miejsca równo między wszystkie znaki
    brak = {c: -(-max(0, mn - licz[c]) // nc) for c in zn}; kol = [c for c, n in brak.items() for _ in range(n)]; rr.shuffle(kol); kol = kol[:ile]; kol += [rr.choice(zn) for _ in range(ile - len(kol))]
    print("znaki poniżej progu w prawdziwych liniach:", "".join(c for c, n in brak.items() if n))
    n = 0; s = 0; nieme = set()
    while kol:
        porcja, kol = kol[:36], kol[36:]; s += 1; doc = fitz.open(); pg = doc.new_page(width=595, height=842); ft, naz = rr.choice(F); st = rr.uniform(8.5, 12.5); y = 50; tw = fitz.TextWriter(pg.rect)
        for c in porcja:
            f = ft
            if not f.has_glyph(ord(c)):
                inne = [x for x, _ in F if x.has_glyph(ord(c))]
                if not inne: nieme.add(c); continue
                f = rr.choice(inne)
            for _ in range(30):
                t = wstaw(c, rr.choice(T), rr)
                if t and all(f.has_glyph(ord(z)) for z in t) and f.text_length(t, st) < 500: break
            else: continue
            tw.append((45, y), t, font=f, fontsize=st); y += st * rr.uniform(1.5, 1.9)
            if y > 800: break
        tw.write_text(pg); doc = fitz.open(stream=doc.tobytes(), filetype="pdf"); ID = f"SZ-{cz}{s:04d}_sz"
        if not K.make_doc(doc, [0], ID, {}, rr): continue
        m = json.load(open(f"{W}/docs/{ID}/meta.json")); m["podzial"] = "x"; n += linie.extract(f"{W}/docs/{ID}", m, rr, out=f"{W}/linie", maxl=99)
        import shutil; shutil.rmtree(f"{W}/docs/{ID}")
    print(f"linii sztucznych {n}, stron {s}, czcionek {len(F)}, bez czcionki: {sorted(nieme)}")
if __name__ == "__main__": main()
