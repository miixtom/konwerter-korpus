#!/usr/bin/env python3
"""Scalenie części puli (pula.py) z dane/pula.jsonl + STRAŻNIK puli (P1–P5). Wynik: dane/pula.jsonl, dane/pula_bn.txt
(OAI z Biblioteki Nauki — zbior_b.py i straznik_b.py wyłączają je z treningu), raport w podsumowaniu przebiegu.
  ZEBRANE=zebrane.txt python3 pula_scal.py <katalog części> dane/pula.jsonl raport.json
Założenia:
  P1 rozłączność: żaden dokument puli nie jest w ocenie (ocena_bn.txt) ani w treningu B (zebrane.txt) → kolizje usuwane z puli.
  P2 bez duplikatów: ten sam plik (sha1) lub identyfikator tylko raz → duplikaty usuwane.
  P3 pokrycie kategorii: każda kategoria z CEL ma ≥ CEL dokumentów → brak wykazany z remedium (który ZRODLO/N zwiększyć).
  P4 źródła: każde źródło z części dało ≥ 50% zamówionego N → inaczej wykazane (blokada serwera / za krótki CZAS).
  P5 kompletność wpisów: url, sha1, kategoria, cechy.stron > 0 → wpis odrzucony.
  P6 język: tylko pl i en (aplikacja: polski + angielski), skany (IA) tylko pl; ≥ 70% puli po polsku → inne usuwane,
     udział wykazany z remedium."""
import sys, os, json, glob
from collections import Counter

D, OUT, RAP = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
EVAL = set(l.split()[0] for l in open(os.path.join(HERE, "..", "dane", "ocena_bn.txt")) if l.strip())
zf = os.environ.get("ZEBRANE")
TRENING = set(l.strip() for l in open(zf) if l.strip()) if zf and os.path.exists(zf) else set()
# minimalna liczność kategorii (losowanie warstwowe przeglądu ciągłego: ≥ 2 dokumenty z każdej na przebieg, bez powtórek przez tydzień)
# rozkładówki: prawdziwych w otwartych źródłach prawie nie ma (przebieg 2: 2/600) — przegląd składa je z par stron
# prawdziwych skanów (różne pochylenie połówek, cień grzbietu), więc ich pulą są skany (skan_rzeczywisty ≥ 40)
CEL = {"skan_rzeczywisty": 40, "wzory": 30, "dwie_kolumny": 40, "ilustracje": 40, "tabele": 30,
       "literatura": 60, "ksiazka": 40, "artykul": 60}
SKAD = {"skan_rzeczywisty": "ia (Internet Archive)", "rozkladowka": "ia (skany rozkładówek) — lub skan_b.py ROZKLADOWKI",
        "wzory": "bn (artykuły ścisłe)", "dwie_kolumny": "bn (artykuły)", "ilustracje": "bn", "tabele": "bn",
        "literatura": "wl (Wolne Lektury)", "ksiazka": "bn (books)", "artykul": "bn (articles)"}

stare = [json.loads(l) for l in open(OUT)] if os.path.exists(OUT) else []
nowe, zam = [], Counter()
for f in sorted(glob.glob(f"{D}/**/*.jsonl", recursive=True)):
    nowe += [json.loads(l) for l in open(f) if l.strip()]
for f in sorted(glob.glob(f"{D}/**/zamowienie.txt", recursive=True)):
    zr, n = open(f).read().split(); zam[zr] += int(n)
R = {"zalozenia": {}, "nowych": len(nowe), "bylo": len(stare)}
bad = []

# P5
ok5 = lambda w: w.get("url") and w.get("sha1") and w.get("kategoria") and (w.get("cechy") or {}).get("stron", 0) > 0
odrz5 = [w.get("id") for w in nowe if not ok5(w)]
nowe = [w for w in nowe if ok5(w)]
R["zalozenia"]["P5_kompletnosc"] = {"ok": not odrz5, "odrzucone": odrz5[:20]}
if odrz5: bad.append("P5")
# P6 — strażnik zmiany wykrywania języka (p4 puli: 67 z 592 usuniętych, w tym polskie „Dziady” — za ostry próg): gdy
# odświeżenie przestawia > 5% dotychczas dobrych wpisów na niedozwolony język, zmiany nie stosujemy (stary język zostaje)
zly = lambda w: w.get("jezyk") not in ("pl", "en") or (w["zrodlo"] == "ia" and w.get("jezyk") != "pl")
st_ok = {w["id"]: w for w in stare if not zly(w)}
zmiana = [w["id"] for w in nowe if w["id"] in st_ok and zly(w)]
masowo = len(zmiana) > 0.05 * max(1, len(st_ok))
if masowo:
    for w in nowe:
        if w["id"] in st_ok and zly(w): w["jezyk_nowy"] = w["jezyk"]; w["jezyk"] = st_ok[w["id"]]["jezyk"]
zle6 = [w["id"] for w in stare + nowe if zly(w)]
stare = [w for w in stare if w["id"] not in zle6]; nowe = [w for w in nowe if w["id"] not in zle6]
# P2
wsz, ids, shas, dup = [], set(), set(), []
for w in nowe + stare:   # nowszy pomiar wygrywa (ZRODLO=odswiez: te same pliki z nowymi cechami)
    if w["id"] in ids or w["sha1"] in shas: dup.append(w["id"]); continue
    ids.add(w["id"]); shas.add(w["sha1"]); wsz.append(w)
R["zalozenia"]["P2_bez_duplikatow"] = {"ok": True, "usuniete_lub_zastapione": len(dup)}   # duplikaty z nakładających się przebiegów to norma
# P1
kol = [w["id"] for w in wsz if w.get("oai") and (w["oai"] in EVAL or w["oai"] in TRENING)]
wsz = [w for w in wsz if w["id"] not in kol]
R["zalozenia"]["P1_rozlacznosc"] = {"ok": not kol, "kolizje": kol,
                                     "remedium": "usunięte z puli (dokument był w ocenie lub treningu)" if kol else ""}
if kol: bad.append("P1")
# P4
dal = Counter("odswiez" if w.get("zrodlo_pomiaru") == "odswiez" else w["zrodlo"] for w in nowe)
p4 = {z: f"{dal[z]}/{n}" for z, n in zam.items()}
zle4 = [z for z, n in zam.items() if dal[z] < 0.5 * n]
R["zalozenia"]["P4_zrodla"] = {"ok": not zle4, "dostarczone": p4,
    "remedium": f"źródła {zle4}: sprawdź log (HTTP 403/429 = blokada, „zapisano” przed czasem = mało kandydatów) — "
                "zwiększ CZAS lub NSHARD w pula.conf" if zle4 else ""}
if zle4: bad.append("P4")
# P3
kat = Counter(w["kategoria"] for w in wsz)
wszk = Counter(k for w in wsz for k in w.get("kategorie", [w["kategoria"]]))
braki = {k: f"{wszk[k]}/{c}" for k, c in CEL.items() if wszk[k] < c}
R["zalozenia"]["P3_pokrycie_kategorii"] = {"ok": not braki, "braki": braki,
    "remedium": "; ".join(f"{k}: więcej z {SKAD[k]}" for k in braki)}
if braki: bad.append("P3")
pl = sum(w.get("jezyk") == "pl" for w in wsz) / max(1, len(wsz))
R["zalozenia"]["P6_jezyk"] = {"ok": pl >= 0.7 and not masowo, "usuniete": zle6[:30], "usunietych": len(zle6), "udzial_pl": round(pl, 2),
    "zmiana_jezyka": len(zmiana), "zmiana_wstrzymana": masowo,
    "remedium": ("" if pl >= 0.7 else "za mało polskich — w pula.conf mniej BN (artykuły po angielsku), więcej IA/WL; ")
                + (f"odświeżenie przestawiło {len(zmiana)} dobrych wpisów na inny język — wstrzymane; sprawdź pula.py jezyk_tekstu()" if masowo else "")}
if pl < 0.7 or masowo: bad.append("P6")
R["kategorie_glowne"] = dict(kat); R["kategorie_wszystkie"] = dict(wszk)
R["zrodla"] = dict(Counter(w["zrodlo"] for w in wsz)); R["jezyki"] = dict(Counter(w.get("jezyk", "?") for w in wsz))
R["stron"] = sum(w["cechy"]["stron"] for w in wsz); R["razem"] = len(wsz); R["naruszone"] = bad

wsz.sort(key=lambda w: w["id"])
with open(OUT, "w") as f:
    for w in wsz: f.write(json.dumps(w, ensure_ascii=False) + "\n")
with open(os.path.join(os.path.dirname(OUT), "pula_bn.txt"), "w") as f:
    f.write("".join(f"{w['oai']}\n" for w in wsz if w.get("oai")))
json.dump(R, open(RAP, "w"), ensure_ascii=False, indent=1)

S = os.environ.get("GITHUB_STEP_SUMMARY")
md = [f"## Pula zestawu akceptacyjnego: {len(wsz)} dokumentów, {R['stron']} stron (nowych {len(nowe)})", "",
      "| założenie | ok | szczegóły |", "|---|---|---|"]
for k, v in R["zalozenia"].items():
    md.append(f"| {k} | {'✅' if v['ok'] else '❌'} | {json.dumps({a: b for a, b in v.items() if a != 'ok'}, ensure_ascii=False)[:300]} |")
md += ["", "| kategoria | główna | wszystkie | cel |", "|---|---|---|---|"]
md += [f"| {k} | {kat[k]} | {wszk[k]} | {c} |" for k, c in CEL.items()]
md += ["", f"źródła: {R['zrodla']}, języki: {R['jezyki']}"]
print("\n".join(md))
if S: open(S, "a").write("\n".join(md) + "\n")
