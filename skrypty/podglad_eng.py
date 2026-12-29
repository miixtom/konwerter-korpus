#!/usr/bin/env python3
"""Tymczasowe: próbka po regule cudzysłowów. podglad_eng.py <przed> <po> <wyj>"""
import glob, json, os, random, shutil, sys
a, b, w = sys.argv[1:]; os.makedirs(w + "/l"); L = []; G = lambda f: open(f, encoding="utf-8").read().strip(); X = {"popraw": [], "bez zmian": []}
for f in sorted(glob.glob(b + "/**/WS-*.gt.txt", recursive=True)):
    p, t = G(a + f[len(b):]), G(f)
    if p != t: X["popraw"].append((f, p, t))
    elif set(p) & set("\"'"): X["bez zmian"].append((f, p, t))
for s, k in (("popraw", 80), ("bez zmian", 40)):
    random.Random(77).shuffle(X[s])
    for f, p, t in X[s][:k]: j = f[:-7] + ".jpg"; shutil.copy(j, w + "/l/"); L.append(dict(f=os.path.basename(j), gt=p, w=t, typ=s, o={"oficjalny": ""}))
json.dump(L, open(w + "/l.json", "w"), ensure_ascii=False)
