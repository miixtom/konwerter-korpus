#!/usr/bin/env python3
"""Kolejka etapu B: z raportów strażnika (b_r*_s*.raport.json) dokumenty niedokończone, których żaden późniejszy
raport nie ma jako kompletnych → kolejka.jsonl (zbior_b.py KOLEJKA). Też podsumowanie wszystkich raportów.
  python3 kolejka_b.py <katalog raportów> <kolejka.jsonl>"""
import sys, json, glob
D, OUT = sys.argv[1:3]
done, q, stat = set(), {}, {"kompletne": 0, "niekompletne": 0, "odrzucone": 0, "przebiegi_zlamane": 0}
for f in sorted(glob.glob(f"{D}/*.raport.json")):
    R = json.load(open(f))
    for ID, d in R["dokumenty"].items():
        if d["stan"] == "kompletny": done.add(d["oai"]); stat["kompletne"] += 1
        else: stat["niekompletne"] += 1
    for e in R["kolejka"]: q[e["oai"]] = e
    stat["odrzucone"] += len(R["odrzucone"]); stat["przebiegi_zlamane"] += R["wynik"] != "OK"
with open(OUT, "w") as o:
    for oai, e in q.items():
        if oai not in done: o.write(json.dumps(e, ensure_ascii=False) + "\n")
print(json.dumps(stat, ensure_ascii=False), "| w kolejce:", sum(1 for _ in open(OUT)))
