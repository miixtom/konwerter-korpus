#!/usr/bin/env python3
"""Bramka danych OCR przed treningiem: python3 kontrola_linii.py <katalog z rozpakowanymi archiwami> <zrodla.jsonl> [stat.json]
Błąd (kod 1), gdy: źródło pokrywa się z zestawem oceny albo listą prywatną (W6/W5), licencja nie przechodzi filtra, linia nie ma źródła
w rejestrze, dokument lub grupa tomów leży w dwóch częściach podziału.
Brak listy prywatnej: kod 3 („W5 niesprawdzone”). Trening i wydanie wymagają kodu 0, przygotowanie danych dopuszcza 3."""
import collections, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import licencje, rozlacznosc
from czyste_linie import grupa, podzial

kat, rej = sys.argv[1:3]; R = {}; zle = []; O = rozlacznosc.ocena(); pr = rozlacznosc.prywatne()
O = (O[0], O[1] | pr, O[2]); gr = {}
for l in open(rej, encoding="utf-8"):
    d = json.loads(l); k = rozlacznosc.kolizja(d, O); n = rozlacznosc.nieporownywalny(d)
    if d["dok"] in R: zle.append("powtórzony dokument " + d["dok"])
    R[d["dok"]] = d
    if k: zle.append("W6/W5: " + k + " " + ("—" if k == "suma pliku" else d["id"]))
    if n: zle.append(n + " " + d["id"])
    if licencje.ocen(d["licencja"])[0] is None: zle.append("licencja " + d["id"])
    if d["podzial"] != podzial(d) or gr.setdefault(grupa(d), d["podzial"]) != d["podzial"]: zle.append("podział " + d["id"])
st = collections.Counter(); byl = set()
for f in glob.glob(f"{kat}/**/*.jpg", recursive=True):
    cz = os.path.basename(os.path.dirname(f)); dok = os.path.basename(f).rsplit("_", 2)[0].rstrip("abc"); d = R.get(dok)
    if not d: zle.append("linia bez źródła " + dok); continue
    if d["podzial"] != cz: zle.append(f"linia w złej części {dok} {cz}")
    byl.add(dok); st[f"{'stare' if d['zrodlo'] == 'Wikiźródła' else 'nowe'}-{d['jezyk']} {cz} linii"] += 1
for x in byl: d = R[x]; st[f"{'stare' if d['zrodlo'] == 'Wikiźródła' else 'nowe'}-{d['jezyk']} {d['podzial']} dokumentów"] += 1
for k, v in sorted(st.items()): print(f"{v:7d}  {k}")
print(f"kontrola: źródeł {len(R)}, użytych {len(byl)}, błędów {len(zle)}")
for z in sorted(set(zle))[:20]: print("  BŁĄD", z)
if len(sys.argv) > 3: json.dump(st, open(sys.argv[3], "w"), ensure_ascii=False, indent=0, sort_keys=True)
if not pr: print("W5 NIESPRAWDZONE: brak sekretu PRYWATNE_SHA256; trening i wydanie zablokowane")
sys.exit(1 if zle or not byl else 0 if pr else 3)
