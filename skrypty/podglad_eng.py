#!/usr/bin/env python3
"""Tymczasowe: próbka linii do obejrzenia (szyfrowana kluczem sesji) i liczby. podglad_eng.py <x> <wyj>"""
import collections, glob, json, os, random, shutil, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pomiar_linii import czytaj, LICZBA
import cudzyslowy as C
x, wyj = sys.argv[1:]; os.makedirs(wyj + "/l", exist_ok=True); ex = ThreadPoolExecutor(4); L = []; rr = random.Random(11)
gt = lambda f: " ".join(open(f[:-4] + ".gt.txt", encoding="utf-8").read().split()); K = collections.Counter
def daj(f, **k): shutil.copy(f, wyj + "/l/"); L.append(dict(f=os.path.basename(f), gt=gt(f), **k))
F = sorted(glob.glob(x + "/**/test/WS-*_en*_*_*.jpg", recursive=True)); G = [gt(f) for f in F]; O = {m: list(ex.map(lambda f: czytaj(f, m, "eng"), F)) for m in ("oficjalny", "obecny", "nowy")}
print("linie testowe stare-en", len(F))
for m, o in O.items(): print(m, "zgubione", sum(sum((K(LICZBA.findall(a)) - K(LICZBA.findall(b))).values()) for a, b in zip(G, o)), "dodane", sum(sum((K(LICZBA.findall(b)) - K(LICZBA.findall(a))).values()) for a, b in zip(G, o)))
for i, f in enumerate(F):
    if any(K(LICZBA.findall(O[m][i])) - K(LICZBA.findall(G[i])) for m in ("obecny", "nowy")): daj(f, typ="liczby", o={m: O[m][i] for m in O})
for j, lg in (("en", "eng"), ("pl", "pol")):
    for gr, pre in (("stare", "WS"), ("nowe", "BN")):
        A = sorted(glob.glob(f"{x}/**/{pre}-*_{j}*_*_*.jpg", recursive=True)); T = [gt(f) for f in A]; zn = K(c for t in T for c in t if c in "\"'“”„’‘"); P = [(f, t) for f, t in zip(A, T) if set(t) & set("\"'")]
        print(gr, j, "linii", len(A), "z prostym znakiem", len(P), dict(zn)); rr.shuffle(P); P = P[:2500]; st = K(); zz = K(); B = collections.defaultdict(list)
        for (f, t), o in zip(P, ex.map(lambda p: czytaj(p[0], "oficjalny", lg), P)):
            s, w = C.decyzja(t, o); st[s] += 1; zz.update(f"{t[i]}→{z}" for i, z in C.pary(t, o)); B[s].append((f, o, w))
        print("   decyzje", dict(st), "odczyt w miejscu prostego:", zz.most_common(12))
        for s, v in B.items():
            for f, o, w in v[:40 if s == "popraw" else 20]: daj(f, typ=f"cudz-{gr}-{j}-{s}", o={"oficjalny": o}, w=w)
json.dump(L, open(wyj + "/l.json", "w"), ensure_ascii=False)
