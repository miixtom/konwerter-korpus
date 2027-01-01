#!/usr/bin/env python3
"""Sztuczne linie trudne, których brakuje w prawdziwych danych: maszynopis, dawne cyfry, drobna bibliografia.
  python3 sztuczne_trudne.py <katalogi z linie/trening, po przecinku> <linii> <katalog wynikowy>     (CZESC=i/n: kilka procesów naraz)
Tekst wyłącznie z linii TRENINGOWYCH z czystych źródeł, czcionki wolne (OFL, Special Elite: Apache 2.0). Ta sama droga co sztuczne_linie.py: PDF → zniszczony skan → wycinki.
Wynik: <katalog>/linie/trening/SZ-t*."""
import glob, hashlib, json, os, random, re, shutil, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fitz, k5_pobierz as K, linie
FB = "https://raw.githubusercontent.com/google/fonts/d50d12f162efc7bde4ce60f64b03949c56c9f317/"
MASZYNA = "ofl/courierprime/CourierPrime-Regular ofl/cutivemono/CutiveMono-Regular apache/specialelite/SpecialElite-Regular ofl/cutive/Cutive-Regular".split()
DAWNE = "ofl/goudybookletter1911/GoudyBookletter1911 ofl/lindenhill/LindenHill-Regular ofl/fanwoodtext/FanwoodText-Regular ofl/sortsmillgoudy/SortsMillGoudy-Regular ofl/imfellenglish/IMFeENrm28P ofl/imfelldwpica/IMFePIrm28P ofl/imfellgreatprimer/IMFeGPrm28P".split()
DRUK = "ofl/crimsontext/CrimsonText-Regular ofl/ptserif/PT_Serif-Web-Regular ofl/oldstandardtt/OldStandard-Regular ofl/cardo/Cardo-Regular ofl/gildadisplay/GildaDisplay-Regular".split()


def liczba(rr):
    """Liczba taka, jaka stoi w książkach: rok, strony, kwota, ułamek, data."""
    r = rr.random(); n = rr.randint
    return (str(n(1700, 2024)) if r < .35 else str(n(1, 99)) if r < .55 else str(n(100, 999)) if r < .68 else f"{n(1, 99)},{n(0, 999):03d}" if r < .76 else f"{n(0, 99)}.{n(0, 99):02d}" if r < .84
            else f"{(a := n(1, 480))}–{a + n(1, 40)}" if r < .94 else f"{n(1, 31)}th" if r < .97 else f"£{n(1, 900)}")


def proza(T, rr):
    w = rr.choice(T).split()
    for _ in range(rr.choice([0, 1, 1, 2])): w.insert(rr.randint(0, len(w)), liczba(rr))
    return " ".join(w)


def bibl(T, N, rr):
    """Ciągła bibliografia: opisy jeden za drugim, łamane dopiero na wiersze strony."""
    n = rr.randint; W = lambda k: " ".join(rr.choice(T).split()[:k]).strip(" ,.;:-–—("); a = n(1, 480); z = a + n(1, 30); rok = n(1880, 2024); J = lambda: " ".join(rr.choice(N) for _ in range(n(1, 3)))
    os_ = ", ".join(f"{rr.choice(N)} {chr(n(65, 90))}." for _ in range(n(1, 3)))
    return rr.choice([f"{os_} ({rok}). {W(9)}. {J()}, {n(1, 90)}({n(1, 12)}), {a}–{z}.", f"{n(1, 199)}. {os_} {W(8)}. {J()} {rok};{n(1, 300)}:{a}–{z}.", f"{os_}, {W(7)}, {J()} {n(1, 60)} ({rok}), pp. {a}–{z}.",
                      f"[{n(1, 199)}] {os_}, “{W(7)},” {J()}, vol. {n(1, 90)}, no. {n(1, 12)}, pp. {a}–{z}, {rok}.", f"{os_} {rok}, {W(6)}, {J()}, p. {a}."])


def main():
    kat, ile, W = sys.argv[1].split(","), int(sys.argv[2]), sys.argv[3]; cz, nc = map(int, os.environ.get("CZESC", "0/1").split("/")); K.OUT = W; os.makedirs(W + "/f", exist_ok=True); rr = random.Random(1701 + cz); T = []
    for k in kat:
        for f in sorted(glob.glob(k + "/**/trening/*.gt.txt", recursive=True)):
            if "_en" in os.path.basename(f) and not os.path.basename(f).startswith("SZ-"): T.append(open(f, encoding="utf-8").read().strip())
    T = [t for t in T if 20 <= len(t) <= 90]; assert len(T) > 100, "za mało tekstu"
    N = sorted({w for t in T for w in re.findall(r"(?<=[a-z,] )[A-Z][a-z]{3,11}\b", t)}) or ["Smith", "Brown"]
    def cz_(c):
        p = f"{W}/f/{os.path.basename(c)}.ttf"
        if not os.path.exists(p): urllib.request.urlretrieve(FB + c + ".ttf", p)
        return fitz.Font(fontfile=p)
    F = {r: [cz_(c) for c in L] for r, L in dict(maszyna=MASZYNA, dawne=DAWNE, drobny=DRUK + DAWNE[:3]).items()}; n = s = 0
    while n < ile and s < ile:
        s += 1; r = rr.choices(["maszyna", "dawne", "drobny"], [3, 4, 3])[0]; ft = rr.choice(F[r]); st = dict(maszyna=rr.uniform(9, 11.5), dawne=rr.uniform(9, 12.5), drobny=rr.uniform(6, 8))[r]; ok = lambda t: all(ft.has_glyph(ord(c)) for c in t if c != " ")
        doc = fitz.open(); pg = doc.new_page(width=595, height=842); tw = fitz.TextWriter(pg.rect); y = 50; sz = rr.uniform(300, 490); od = st * rr.uniform(1.25, 1.9); wiersz = []; zapas = []
        def dalej():
            nonlocal zapas
            for _ in range(50):
                if zapas: return zapas.pop(0)
                t = bibl(T, N, rr) if r == "drobny" or rr.random() < .15 else proza(T, rr)
                if ok(t): zapas = t.split()
            return None
        while y < 800:
            w = dalej()
            if w is None: break
            if wiersz and ft.text_length(" ".join(wiersz + [w]), st) > sz:
                x = 45 + (rr.uniform(0, 12) if r == "maszyna" else 0); tw.append((x, y), " ".join(wiersz), font=ft, fontsize=st); y += od; wiersz = []
            wiersz.append(w)
        tw.write_text(pg); doc = fitz.open(stream=doc.tobytes(), filetype="pdf"); ID = f"SZ-t{cz}{s:04d}_sz"
        if not K.make_doc(doc, [0], ID, {}, rr): continue
        m = json.load(open(f"{W}/docs/{ID}/meta.json")); m["podzial"] = "x"; n += linie.extract(f"{W}/docs/{ID}", m, rr, out=f"{W}/linie", maxl=99); shutil.rmtree(f"{W}/docs/{ID}")
    print(f"linii trudnych {n}, stron {s}"); sys.exit(n < ile * .8)
if __name__ == "__main__": main()
