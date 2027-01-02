#!/usr/bin/env python3
"""Bramka danych OCR przed treningiem: python3 kontrola_linii.py <katalog z rozpakowanymi archiwami> <zrodla.jsonl> [stat.json]
Błąd (kod 1), gdy: źródło pokrywa się z zestawem oceny albo listą prywatną (W6/W5), licencja nie przechodzi filtra, linia nie ma źródła
w rejestrze, dzieło (choćby inny tom) jest odłożone do oceny, dokument lub grupa tomów leży w dwóch częściach podziału.
Kontrolą W5 jest lista dozwolona (dane/czyste): plik spoza niej, z dysku albo z inną sumą to błąd. Listy prywatnej właściciel nie wysyła (decyzja 29.12)."""
import collections, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import licencje, rozlacznosc
from czyste_linie import grupa, luzny, odlozone_luzne, podzial, rozstrz, xx

kat, rej = sys.argv[1:3]; R = {}; zle = []; O = rozlacznosc.ocena(); pr = rozlacznosc.prywatne()
O = (O[0], O[1] | pr, O[2]); gr = {}
# Lista dozwolona: dokument musi być na publicznej liście z tym samym adresem i sumą pobranego pliku (Wikiźródła: SHA-1 skanu z Commons).
CZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dane", "czyste"); DOZW = {}
for p in ("lista.jsonl", "wikizrodla.kand.jsonl", "wikizrodla2.kand.jsonl"):
    if p == "wikizrodla2.kand.jsonl" and not os.path.exists(f"{CZ}/{p}"): continue
    for l in open(f"{CZ}/{p}", encoding="utf-8"): w = json.loads(l); DOZW[w["id"]] = (w["adres"], w["sha1"], w.get("sha256"))
for l in open(rej, encoding="utf-8"):
    d = json.loads(l); k = rozlacznosc.kolizja(d, O); n = rozlacznosc.nieporownywalny(d)
    if d["dok"] in R: zle.append("powtórzony dokument " + d["dok"])
    R[d["dok"]] = d
    w = DOZW.get(d["id"])
    if not w: zle.append("spoza listy dozwolonej " + str(d["id"]))
    elif w != ((d["adres"], d["sha1_pliku"], None) if "sha1_pliku" in d else (d["adres"], d["sha1"], d["sha256"])): zle.append("adres lub suma inne niż na liście " + d["id"])
    if k: zle.append("W6/W5: " + k + " " + ("—" if k == "suma pliku" else d["id"]))
    if n: zle.append(n + " " + d["id"])
    if licencje.ocen(d["licencja"])[0] is None: zle.append("licencja " + d["id"])
    if d["podzial"] == "trening" and (grupa(d) in rozstrz() | xx() or luzny(d) in odlozone_luzne()): zle.append("dzieło odłożone do oceny, także inny tom " + d["id"])
    if d["podzial"] != podzial(d) or gr.setdefault(grupa(d), d["podzial"]) != d["podzial"]: zle.append("podział " + d["id"])
st = collections.Counter(); byl = set()
for f in glob.glob(f"{kat}/**/*", recursive=True):
    if os.path.isdir(f) or f.endswith(".gt.txt") and os.path.exists(f[:-7] + ".jpg"): continue
    if not f.endswith(".jpg") or not os.path.exists(f[:-4] + ".gt.txt"): zle.append("obcy plik ." + f.rsplit(".", 1)[-1]); continue
    cz = os.path.basename(os.path.dirname(f)); dok = os.path.basename(f).rsplit("_", 2)[0].rstrip("abc"); d = R.get(dok)
    if not d: zle.append("linia bez źródła " + dok); continue
    if d["podzial"] != cz: zle.append(f"linia w złej części {dok} {cz}")
    byl.add(dok); st[f"{'stare' if d['zrodlo'] == 'Wikiźródła' else 'nowe'}-{d['jezyk']} {cz} linii"] += 1
for x in byl: d = R[x]; st[f"{'stare' if d['zrodlo'] == 'Wikiźródła' else 'nowe'}-{d['jezyk']} {d['podzial']} dokumentów"] += 1
for k, v in sorted(st.items()): print(f"{v:7d}  {k}")
print(f"kontrola: źródeł {len(R)}, użytych {len(byl)}, błędów {len(zle)}")
for z in sorted(set(zle))[:20]: print("  BŁĄD", z)
if len(sys.argv) > 3: json.dump(st, open(sys.argv[3], "w"), ensure_ascii=False, indent=0, sort_keys=True)
if not pr: print("W5: sprawdzono listę dozwoloną (adres i suma każdego dokumentu); listy prywatnej właściciel nie wysyła")
sys.exit(bool(zle) or not byl)
