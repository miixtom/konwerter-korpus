#!/usr/bin/env python3
"""Strażnik założeń par PDF+EPUB (G2b) — ten sam format raportu co straznik_b.py (trenuj_c.py czyta „dokumenty”/„przeglad”).
  python3 straznik_p.py <katalog b> <katalog wyj> <raport.json>   → kod 1, gdy złamane założenie
  P1 rozłączność: w danych tylko pary roli „trening” (20% „ocena” = miarka struktury, nigdy w treningu), żaden ID/URL
     z puli akceptacyjnej (dane/pula.jsonl) ani z dane/ocena_bn.txt → inaczej przebieg nieważny (dane usuwane).
  P2 licencja: tylko otwarte (pd, cc0, cc-by*, cc-by-nc*) → inaczej przebieg nieważny.
  P3 całe dokumenty: wiersze OCR z każdej strony → inaczej poza danymi (do kolejki: zebrane.txt go nie zawiera).
  P4 etykiety z EPUB: pokrycie ≥ 0,8 (wzorzec_epub.py) i „brak” ≤ 15% → inaczej poza treningiem („do_przegladu”).
Wynik czerwony tylko dla P1/P2 (błąd zasad); P3/P4 to jakość — liczby w raporcie i podsumowaniu."""
import sys, os, json, glob, re, ast
B, O, OUT = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__)); DANE = os.path.join(HERE, "..", "..", "dane")
LIC_OK = {"pd", "cc0", "cc-by", "cc-by-sa", "cc-by-nc", "cc-by-nc-sa"}
WYKL = set()
for l in open(os.path.join(DANE, "ocena_bn.txt")):
    if l.strip(): WYKL.add(l.split()[0])
if os.path.exists(os.path.join(DANE, "pula.jsonl")):
    for l in open(os.path.join(DANE, "pula.jsonl")):
        if l.strip(): d = json.loads(l); WYKL |= {d.get("id", ""), d.get("url", ""), d.get("wzorzec_epub", "")}
WYKL.discard("")
metas = {os.path.basename(os.path.dirname(f)): json.load(open(f)) for f in glob.glob(f"{B}/docs/*/meta.json")}
komp = {}
if os.path.exists(f"{O}/kompletnosc.tsv"):
    for ln in open(f"{O}/kompletnosc.tsv"):
        c = ln.split()
        if len(c) == 3: komp[c[0]] = (int(c[1]), int(c[2]))
et = {}
if os.path.exists(f"{O}/etykiety.log"):
    for ln in open(f"{O}/etykiety.log"):
        m = re.match(r"(\S+): stron (\d+), wierszy (\d+), role (\{.*?\}), brak: (\{.*\})", ln.strip())
        if m: et[m.group(1)] = (int(m.group(3)), ast.literal_eval(m.group(4)).get("brak", 0))
pok = {}
for f in glob.glob(f"{O}/wz/*.json"):
    try: pok[os.path.basename(f)[:-5]] = json.load(open(f)).get("epub", {}).get("pokrycie")
    except Exception: pass
odrz_epub = set(open(f"{O}/odrzucone_epub.txt").read().split()) if os.path.exists(f"{O}/odrzucone_epub.txt") else set()
R = {"zalozenia": {}, "kolejka": [], "odrzucone": [], "przeglad": [], "dokumenty": {}}
p1 = sorted(ID for ID, m in metas.items() if m.get("rola") != "trening" or ID in WYKL or m.get("pdf") in WYKL or m.get("epub") in WYKL)
p2 = sorted(ID for ID, m in metas.items() if m.get("licencja") not in LIC_OK)
for ID, m in metas.items():
    N, L = komp.get(ID, (m["stron"], 0))
    st = "kompletny" if (ID in komp and L >= N and ID in et) else "niekompletny"
    R["dokumenty"][ID] = {"oai": ID, "stron": N, "stron_ocr": L, "stan": st, "pokrycie_epub": pok.get(ID),
                          "zrodlo": m.get("zrodlo"), "jezyk": m.get("jezyk")}
    if ID in odrz_epub: R["odrzucone"].append({"id": ID, "oai": ID, "powod": "EPUB nie pasuje do PDF (pokrycie < 0,8) albo nieczytelny"})
    elif st != "kompletny": R["odrzucone"].append({"id": ID, "oai": ID, "powod": f"niekompletny ({L}/{N} str.)"})
    elif ID in et and et[ID][1] > 0.15 * max(1, et[ID][0]):
        R["przeglad"].append({"id": ID, "powod": f"brak {et[ID][1]}/{et[ID][0]} wierszy > 15%"})
R["zalozenia"]["P1_rozlacznosc"] = {"ok": not p1, "naruszenia": p1, "remedium": "dane przebiegu usunięte; sprawdź zbierz.py (WYKL) i ROLA"}
R["zalozenia"]["P2_licencja"] = {"ok": not p2, "naruszenia": p2, "remedium": "dane przebiegu usunięte; popraw licencja() w zbierz.py"}
kom = sum(d["stan"] == "kompletny" for d in R["dokumenty"].values())
R["zalozenia"]["P3_cale"] = {"ok": kom == len(metas) - len(odrz_epub), "kompletne": kom, "dokumentow": len(metas)}
R["zalozenia"]["P4_etykiety"] = {"ok": not R["przeglad"], "odrzucone_epub": len(odrz_epub), "do_przegladu": len(R["przeglad"]),
                                 "pokrycie": sorted(v for v in pok.values() if v is not None)}
json.dump(R, open(OUT, "w"), ensure_ascii=False, indent=1)
bad = p1 or p2
if bad and os.path.exists(f"{O}/dane.jsonl.gz"): os.remove(f"{O}/dane.jsonl.gz")
txt = (f"### Strażnik par {os.path.basename(OUT)}\n| założenie | ok | szczegóły |\n|---|---|---|\n" +
       "".join(f"| {k} | {'✅' if v['ok'] else '❌'} | {json.dumps({a: b for a, b in v.items() if a != 'ok'}, ensure_ascii=False)[:300]} |\n"
               for k, v in R["zalozenia"].items()))
print(txt)
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt)
sys.exit(1 if bad else 0)
