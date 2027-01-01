#!/usr/bin/env python3
"""Dowód na prawdziwych książkach: strony pobrane częściami mają tę samą sumę co strony z całego pliku (rejestr rundy 2). proba_magazynu.py <ile DjVu> <ile PDF>. Jawne są tylko liczby."""
import json, os, sys, time
import magazyn, licencje, pobierz_k4 as P
CZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dane", "czyste"); P.POBIERACZ = g = magazyn.Pobieracz(P.S, cierpliwosc=600); zle = ok = 0
L = [json.loads(l) for l in open(f"{CZ}/linie2/zrodla.jsonl", encoding="utf-8") if json.loads(l)["podzial"] == "trening"]
for k, ile in (("djvu", int(sys.argv[1])), ("pdf", int(sys.argv[2]))):
    for d in [d for d in L if d["indeks"].lower().endswith(k)][7:7 + ile]:
        p = d["indeks"].split(":", 1)[1]; n0 = dict(g.stat); t = time.time(); caly = P.original("en", "File:" + p)[1]
        try: r = P.render_pages("en", p, d["strony"], d["sha1_pliku"])
        except Exception as e: print(k, d["id"], "wyjątek", type(e).__name__, str(e)[:80]); zle += 1; continue
        z = bool(r) and licencje.sumy(b"".join(x[0] for x in r))["sha256"] == d["sha256"]; ok += z; zle += not z
        print(k, d["id"], "zgodne" if z else "INNE", f"stron {len(d['strony'])}, plik {caly / 1e6:.1f} MB,", {x: g.stat[x] - n0.get(x, 0) for x in g.stat if g.stat[x] - n0.get(x, 0)}, f"{time.time() - t:.0f} s", flush=True)
print("zgodnych", ok, "niezgodnych", zle, dict(g.stat)); sys.exit(zle > 0)
