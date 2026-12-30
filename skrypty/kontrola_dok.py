#!/usr/bin/env python3
"""Bramka całych dokumentów „dobor” przed oceną: kontrola_dok.py <zrodla.jsonl> <katalog docs>
Te same reguły co kontrola_linii.py: lista dozwolona z tym samym adresem i sumą (W5), rozłączność z zestawami oceny (W6), licencja, autor.
Do tego: dokument ani inny tom tego dzieła nie dał żadnej linii do treningu ani testu. Kod 1 przy każdym błędzie."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import licencje, rozlacznosc
from czyste_linie import CZ, grupa
W = lambda p: [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
R = {d["dok"]: d for d in W(sys.argv[1])}; O = rozlacznosc.ocena(); O = (O[0], O[1] | rozlacznosc.prywatne(), O[2]); zle = []; DOZW = {}
for p in ("lista.jsonl", "wikizrodla.kand.jsonl", "lista_dobor2.jsonl"):
    for w in W(f"{CZ}/{p}"): DOZW[w["id"]] = (w["adres"], w["sha1"], w.get("sha256"))
UZ = [d for d in W(f"{CZ}/linie/zrodla.jsonl") if d["podzial"] != "dobor"]; ud = {d["dok"] for d in UZ}; ug = {grupa(d) for d in UZ}
D = {re.sub(r"p\d+$", "", x) for x in os.listdir(sys.argv[2])}
for x in sorted(D):
    d = R.get(x)
    if not d: zle.append("dokument bez źródła " + x); continue
    if DOZW.get(d["id"]) != ((d["adres"], d["sha1_pliku"], None) if "sha1_pliku" in d else (d["adres"], d["sha1"], d["sha256"])): zle.append("spoza listy dozwolonej albo inna suma " + x)
    if rozlacznosc.kolizja(d, O): zle.append("W6/W5 " + x)
    if licencje.ocen(d["licencja"])[0] is None: zle.append("licencja " + x)
    if not d.get("autor"): zle.append("brak autora " + x)
    if x in ud or grupa(d) in ug: zle.append("użyty w treningu albo teście " + x)
print(f"kontrola dokumentów: {len(D)}, błędów {len(zle)}"); [print("  BŁĄD", z) for z in zle[:20]]
sys.exit(bool(zle) or not D)
