#!/usr/bin/env python3
"""Kolejka etapu B: z raportów strażnika (b_r*_s*.raport.json, meta z b_r*_s*.meta.jsonl) dokumenty niedokończone
albo do ponownego etykietowania (Z4), których żaden późniejszy
raport nie ma jako kompletnych → kolejka.jsonl (zbior_b.py KOLEJKA). Też podsumowanie wszystkich raportów.
  python3 kolejka_b.py <katalog raportów> <kolejka.jsonl>"""
import sys, json, glob
D, OUT = sys.argv[1:3]
done, q, stat = set(), {}, {"kompletne": 0, "niekompletne": 0, "do_przegladu": 0, "odrzucone": 0, "przebiegi_zlamane": 0}
odrz = set()
meta = {}
for f in glob.glob(f"{D}/*.meta.jsonl"):
    for ln in open(f):
        if ln.strip():
            m = json.loads(ln); meta[m["id"]] = m
            if "0q" in m["id"][4:7]: m["z_kolejki"] = True   # runda 2 zapisała ID kolejki bez znacznika (błąd zbior_b.py)
for f in sorted(glob.glob(f"{D}/*.raport.json")):
    R = json.load(open(f))
    przeg = {p["id"] for p in R.get("przeglad", [])}
    bez_proby = {p["id"] for p in R.get("przeglad", []) if p.get("blad_narzedzia")}   # błąd narzędzia — próba się nie liczy
    for ID, d in R["dokumenty"].items():
        if d["stan"] == "kompletny" and ID not in przeg: done.add(d["oai"]); stat["kompletne"] += 1
        elif ID in przeg:
            stat["do_przegladu"] += 1; m = meta.get(ID)
            pr = m.get("proba", 2 if m.get("z_kolejki") else 1) - (1 if ID in bez_proby else 0) if m else 0
            if m and (pr >= 3 or m.get("rodzaj") == "doclaynet"): odrz.add(m["oai"])   # DocLayNet nie wraca w kolejce     # trzecia nieudana próba — odrzucony z powodem
            elif m:
                q[m["oai"]] = {k: m[k] for k in ("oai", "zrodlo", "rodzaj", "stron", "jezyk", "tytul", "autor", "licencja", "wydawca", "shard") if k in m}
                q[m["oai"]]["proba"] = pr + 1
        else: stat["niekompletne"] += 1
    odrz |= {o["oai"] for o in R["odrzucone"]}
    for e in R["kolejka"]:
        q[e["oai"]] = dict(e); q[e["oai"]]["proba"] = e.get("proba", 1) + 1
        if e.get("proba", 1) >= 3: odrz.add(e["oai"])
    stat["odrzucone"] += len(R["odrzucone"]); stat["przebiegi_zlamane"] += R["wynik"] != "OK"
with open(OUT, "w") as o:
    for oai, e in q.items():
        if oai not in done and oai not in odrz: o.write(json.dumps(e, ensure_ascii=False) + "\n")
# 07.12: wszystkie OAI już obecne w raportach (zebrane, w kolejce, odrzucone) — zbior_b.py ich NIE wybiera jako nowych
# (rundy 8–15 powtarzały 60–94% dokumentów pod nowymi ID: ta sama książka w treningu i teście), strażnik Z5 to sprawdza
seen = set(done) | set(odrz) | set(q) | {d["oai"] for f in glob.glob(f"{D}/*.raport.json") for d in json.load(open(f))["dokumenty"].values()}
open(OUT.rsplit("/", 1)[0] + "/zebrane.txt" if "/" in OUT else "zebrane.txt", "w").write("\n".join(sorted(seen)) + "\n")
print(json.dumps(stat, ensure_ascii=False), "| w kolejce:", sum(1 for _ in open(OUT)), "| zebranych OAI:", len(seen))
