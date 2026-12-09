#!/usr/bin/env python3
"""Pętla zamknięta planu D (09.12): wagi wyboru ukierunkowanego (CELE dla zbior_b/cechy_b) z ostatnich wyników.
  python3 cele_b.py <katalog dane/trening_c> <katalog dane/pomiar>   → wiersz CELE="..." na stdout, uzasadnienie na stderr
Źródła: trening C (F1 ról; wariant o najwyższym makro-F1) i ostatni raport pomiaru (skany wersji najnowszej):
  nag3 ← F1 nag3, spis ← F1 spis, lista ← F1 lista;
  dwie_kolumny ← nag_r kategorii dwie_kolumny/skan, wzory ← nag_r wzory/skan, ilustracje ← il_wyn/il_ref ilustracje/skan,
  tabele ← TEDS skanów (gdy zmierzone), inaczej tab_wyn/tab_ref kategorii tabele/skan.
Waga = 0,5 + 5 × niedobór względem celu 0,85 (obcięta do 0,5…3): rola dobra → mało danych, słaba → dużo. Brak źródła →
waga domyślna (cechy_b.DOMYSLNE) i wpis „brak danych” (strażnik nie zgaduje po cichu)."""
import sys, os, json, glob, re

CEL = 0.85
DOM = {"nag3": 3, "spis": 2, "lista": 2, "dwie_kolumny": 1, "tabele": 1, "wzory": 1, "ilustracje": 1}
waga = lambda q: round(min(3.0, max(0.5, 0.5 + 5 * (CEL - q))), 2)
TC, PM = sys.argv[1], sys.argv[2]
cele, why = dict(DOM), {}

tr = []
for f in glob.glob(f"{TC}/*.json"):
    try: d = json.load(open(f)); tr.append((d.get("makro_F1", 0), os.path.basename(f), d))
    except Exception: pass
if tr:
    mk, nm, d = max(tr, key=lambda x: x[0]); m = d.get("miary", {})
    for k in ("nag3", "spis", "lista"):
        if k in m: cele[k] = waga(m[k]["F1"]); why[k] = f"F1 {m[k]['F1']:.3f} ({nm})"
else:
    why["trening"] = "brak danych treningu C — wagi domyślne ról"

rp = sorted(glob.glob(f"{PM}/raport_p*.json"), key=lambda f: int(re.search(r"p(\d+)", f).group(1)))
if rp:
    r = json.load(open(rp[-1])); nowa = r["wersje"][-1]
    s = {(x["kategoria"], x["tryb"]): x for x in r["srednie"] if x["wersja"] == nowa}
    def ratio(v):
        a, b = (int(t) for t in v.split("/")); return min(1.0, a / b) if b else None
    for k, (kat, m) in {"dwie_kolumny": ("dwie_kolumny", "nag_r"), "wzory": ("wzory", "nag_r")}.items():
        q = (s.get((kat, "skan")) or {}).get(m)
        if q is not None: cele[k] = waga(q); why[k] = f"{kat}/skan {m} {q:.3f} ({os.path.basename(rp[-1])})"
    il = s.get(("ilustracje", "skan"))
    if il and ratio(il["il_wyn/ref"]) is not None: q = ratio(il["il_wyn/ref"]); cele["ilustracje"] = waga(q); why["ilustracje"] = f"ilustracje/skan {il['il_wyn/ref']}"
    teds = [x["teds"] for (kat, t), x in s.items() if t == "skan" and x.get("teds") is not None]
    if teds: q = sum(teds) / len(teds); cele["tabele"] = waga(q); why["tabele"] = f"TEDS skanów {q:.3f}"
    elif s.get(("tabele", "skan")) and ratio(s[("tabele", "skan")]["tab_wyn/ref"]) is not None:
        q = ratio(s[("tabele", "skan")]["tab_wyn/ref"]); cele["tabele"] = waga(q); why["tabele"] = f"tabele/skan {s[('tabele', 'skan')]['tab_wyn/ref']}"
else:
    why["pomiar"] = "brak raportu pomiaru — wagi domyślne obszarów"

print("CELE=\"" + ",".join(f"{k}={v}" for k, v in cele.items()) + "\"")
for k, v in why.items(): print(f"  {k}: {v} → waga {cele.get(k, '—')}", file=sys.stderr)
