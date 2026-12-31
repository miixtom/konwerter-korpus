#!/usr/bin/env python3
"""Kilka modeli na TYCH SAMYCH liniach: python3 pomiar_linii.py <katalog linii> <eng|pol> <maks. linii na grupę> <wynik.json> nazwa=tessdata ...
Grupy: stare / nowe × język dokumentu. Miary: błąd znaków (CER), linie bezbłędne, liczby (ile liczb wzorca zgubiono lub zmieniono),
błąd według rodzaju znaku. Różnica ostatniego modelu do poprzedniego z 95% przedziałem (losowanie dokumentów, nie linii). Bez treści linii."""
import collections, glob, json, os, random, re, subprocess, sys, unicodedata
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from czyste_linie import lekkie
from rapidfuzz.distance import Levenshtein as Lv

PL = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
def rodzaj(c):
    if c == " ": return "spacja"
    if c.isdigit() and c.isascii(): return "cyfry"
    if c in PL: return "polskie litery"
    if c in "’‘“”„\"'«»‹›′″": return "cudzysłowy i apostrofy"
    if c in "-–—−": return "kreski"
    if c in ".,;:!?…": return "interpunkcja"
    if c in "()[]{}/|\\": return "nawiasy i ukośniki"
    if c.isalpha() and c.isascii(): return "wielkie litery" if c.isupper() else "małe litery"
    if c.isalpha(): return "inne litery z akcentem"
    return "symbole (± × ° § % itd.)"


ZNAKI = "–’“”…°±×"          # osobno: znaki dodane do alfabetu, słaby punkt oficjalnego modelu
LICZBA = re.compile(r"\d+(?:[.,:/]\d+)*")
def porownaj(gt, o):
    zl = collections.Counter(); n = collections.Counter(map(rodzaj, gt))
    for tag, i, j in Lv.editops(gt, o):
        if tag == "insert": zl["wstawione"] += 1; continue
        zl[rodzaj(gt[i])] += 1
        if gt[i] in ZNAKI: zl["znak " + gt[i]] += 1
    n.update("znak " + c for c in gt if c in ZNAKI)
    if gt.endswith("-"): n["dywiz na końcu linii"] += 1; zl["dywiz na końcu linii"] += o[-1:] != "-"
    A, B = collections.Counter(LICZBA.findall(gt)), collections.Counter(LICZBA.findall(o))
    return dict(e=Lv.distance(gt, o), n=len(gt), zl=zl, zn=n, li=sum(A.values()), lz=sum((A - B).values()), ld=sum((B - A).values()))


AWARIE = []
def czytaj(f, td, lg):
    """Awaria czytnika na pojedynczej linii (dwa razy z rzędu) = pusty odczyt, policzony i wypisany; powyżej 0,5% linii pomiar jest nieważny."""
    for _ in range(2):
        r = subprocess.run(["tesseract", f, "-", "--psm", "7", "--tessdata-dir", td, "-l", lg], capture_output=True, text=True, errors="replace", env=dict(os.environ, OMP_THREAD_LIMIT="1"))
        if not r.returncode: break
    else: AWARIE.append((os.path.basename(f), td, r.returncode, r.stderr[-200:].strip())); return ""
    return unicodedata.normalize("NFC", " ".join(r.stdout.split()))


def suma(W, klucz): return sum(w[klucz] for w in W)
def cer(W): return 100 * suma(W, "e") / max(1, suma(W, "n"))


def main():
    kat, lg, mx, wyj = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; M = [a.split("=", 1) for a in sys.argv[5:]]; G = collections.defaultdict(list)
    for f in sorted(glob.glob(kat + "/**/*.jpg", recursive=True)):
        dok = os.path.basename(f).rsplit("_", 2)[0].rstrip("abc"); stary = dok.startswith("WS-"); G[("stare" if stary else "nowe") + "-" + dok[-2:]].append((f, dok, "" if stary else "lekkie" if lekkie(os.path.basename(f).rsplit("_", 2)[0]) else "pełne"))
    wyn = {}
    for g, L in sorted(G.items()):
        random.Random(3).shuffle(L); L = L[:mx]; gt = [" ".join(open(f[:-4] + ".gt.txt", encoding="utf-8").read().split()) for f, _, _ in L]; R = {}
        with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
            for n, td in M: R[n] = [porownaj(a, o) for a, o in zip(gt, ex.map(lambda x: czytaj(x[0], td, lg), L))]
        print(f"## {g}: {len(L)} linii, {len({x[1] for x in L})} dokumentów, {suma(R[M[0][0]], 'li')} liczb"); wyn[g] = dict(linii=len(L), dokumentow=len({x[1] for x in L}), modele={})
        for n, _ in M:
            W = R[n]; r = dict(cer=round(cer(W), 3), bezbledne=round(100 * sum(w["e"] == 0 for w in W) / len(W), 1), liczby_zle=suma(W, "lz"), liczby_dodane=suma(W, "ld"), liczb=suma(W, "li"), znakow=suma(W, "n"))
            zl = sum((w["zl"] for w in W), collections.Counter()); zn = sum((w["zn"] for w in W), collections.Counter()); r["znaki"] = {k: [zl[k], zn[k]] for k in sorted(zn)} | {"wstawione": [zl["wstawione"], r["znakow"]]}
            wyn[g]["modele"][n] = r; print(f"{n:12s} CER {r['cer']:.2f}%  bezbłędne {r['bezbledne']}%  liczby złe {r['liczby_zle']}/{r['liczb']}, dodane {r['liczby_dodane']}")
            sk = {p: [w for w, x in zip(W, L) if x[2] == p] for p in ("lekkie", "pełne")}
            if sk["lekkie"] and sk["pełne"]: r["psucie"] = {p: round(cer(v), 3) for p, v in sk.items()}; print(f"{'':12s} CER przy psuciu lekkim {r['psucie']['lekkie']:.2f}%, pełnym {r['psucie']['pełne']:.2f}%")
        if len(M) > 1:
            a, b = M[-2][0], M[-1][0]; D = collections.defaultdict(list); [D[d].append(i) for i, (_, d, _) in enumerate(L)]; K = sorted(D); rr = random.Random(1); X = []
            for _ in range(1000):
                I = [i for d in rr.choices(K, k=len(K)) for i in D[d]]; X.append(cer([R[b][i] for i in I]) - cer([R[a][i] for i in I]))
            X.sort(); wyn[g]["roznica"] = [round(cer(R[b]) - cer(R[a]), 3), round(X[25], 3), round(X[974], 3)]; print(f"różnica CER {b} − {a}: {wyn[g]['roznica'][0]:+.2f} pkt (95%: {X[25]:+.2f} do {X[974]:+.2f})")
            za, zb = wyn[g]["modele"][a]["znaki"], wyn[g]["modele"][b]["znaki"]; gorzej = [k for k in za if zb[k][0] > za[k][0]]
            print(f"rodzaje znaków, w których {b} przegrywa z {a}: " + ("; ".join(f"{k} {za[k][0]}→{zb[k][0]} z {za[k][1]}" for k in gorzej) or "brak"))
    n = sum(g["linii"] for g in wyn.values()) * len(M)
    if AWARIE: print(f"⚠ CER: awarie czytnika {len(AWARIE)} z {n} odczytów, liczone jako pusty odczyt: " + "; ".join(f"{f} ({t}, kod {k}{', ' + e if e else ''})" for f, t, k, e in AWARIE[:10]))
    if len(AWARIE) > 0.005 * n: raise SystemExit("za dużo awarii czytnika, pomiar nieważny")
    json.dump(wyn, open(wyj, "w"), ensure_ascii=False, indent=0)


if __name__ == "__main__": main()
