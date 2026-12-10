#!/usr/bin/env python3
"""Scalenie pomiaru (shardy pomiar.sh) + STRAŻNIK pomiaru (M0–M5) + dziennik trendu + lista do naprawy.
  WERSJE="145 146" PRZEBIEG=1 NA_KAT=6 python3 pomiar_scal.py <katalog części> plan.jsonl dane/pomiar
Wyniki: dane/pomiar/p<PRZEBIEG>.jsonl (miary, bez treści), dane/pomiar/trend.jsonl (średnie: przebieg × wersja × kategoria
× tryb — dopisywane), dane/pomiar/lista_do_naprawy.md, dane/pomiar/raport_p<PRZEBIEG>.json; podsumowanie w przebiegu.
Założenia (każde złamanie wykazane z remedium, przebieg czerwony):
  M0 narzędzia: komplet harnessów i modeli każdej wersji w paczce narzedzia-p.
  M1 kompletność: każde zadanie planu (dokument × tryb × wersja) ma wynik, a skan — wszystkie strony planu (stron_wyn =
     stron_plan); brak pobrania/sha1 wykazany osobno (źródło), reszta = limit czasu albo awaria harnessu.
  M2 błędy: rc ≠ 0, brak EPUB, pusty wynik (0 słów) przy niepustym wzorcu, błąd miary → lista do naprawy.
  M3 regresja nowej wersji względem poprzedniej (te same dokumenty i tryby): średnia miary głównej kategorii × trybu
     gorsza o > 1 pkt proc. albo dokument gorszy o > 5 pkt proc. → lista do naprawy (z poprawami obok).
  M4 czas: s/stronę nowej wersji > 1,25 × poprzedniej (kategoria × tryb, tylko skany — tam czas ma znaczenie) → wykazane.
  M5 reprezentatywność: każda kategoria z ≥ 0,8 × NA_KAT dokumentów zmierzonych w nowej wersji."""
import sys, os, json, glob, statistics, datetime
from collections import defaultdict

D, PLAN, OUT = sys.argv[1:4]
WER = os.environ["WERSJE"].split(); NOWA = WER[-1]; STARA = WER[-2] if len(WER) > 1 else None
PR = int(os.environ.get("PRZEBIEG", "1")); NA = int(os.environ.get("NA_KAT", "6"))
os.makedirs(OUT, exist_ok=True)
plan = [json.loads(l) for l in open(PLAN)]
wyn, braki, narz = [], {}, []
for f in glob.glob(f"{D}/**/wyniki.jsonl", recursive=True): wyn += [json.loads(l) for l in open(f) if l.strip()]
for f in glob.glob(f"{D}/**/braki.tsv", recursive=True):
    for l in open(f):
        if l.strip(): i, why = l.rstrip("\n").split("\t", 1); braki[i] = why
for f in glob.glob(f"{D}/**/brak_narzedzi.txt", recursive=True): narz.append(open(f).read().strip())
key = lambda r: (r["id"], r["tryb"], r["wersja"])
W = {}
for r in wyn:   # wiersz z wynikiem wygrywa z wierszem „brak” (ponowiona próba tego samego zadania)
    if key(r) not in W or W[key(r)].get("rc") == "brak": W[key(r)] = r
wyn = list(W.values())
braki = {i: b for i, b in braki.items() if not any(k[0] == i and r.get("rc") != "brak" for k, r in W.items())}
# miara główna trybu: z prawdą (cyfrowy, skan) — zgodność tekstu; prawdziwy skan — słownik (po polsku), inaczej pewność OCR
GL = {"cyfrowy": "tekst_f1", "skan": "tekst_f1", "skan_rz": "slownik"}
MIARY = ["tekst_f1", "tekst_p", "tekst_r", "nag_r", "nag_p", "slownik", "conf", "s_str", "ned", "teds", "teds_s"]
R = {"przebieg": PR, "wersje": WER, "data": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"), "zalozenia": {}}
bad, lista = [], []

R["zalozenia"]["M0_narzedzia"] = {"ok": not narz, "braki": sorted(set(narz)),
    "remedium": "przepakuj narzedzia-p.* na gałęzi narzedzia-b (pakuj_p.sh) z harnessami i modelami ról każdej wersji z WERSJE" if narz else ""}
if narz: bad.append("M0")
# M1
brak1, niepelne, nie_skan = [], [], []
for p in plan:
    for t in p["tryby"]:
        for v in WER:
            r = W.get((p["id"], t, v))
            if p["id"] in braki: continue
            if r is None or r.get("rc") == "brak": brak1.append(f"{p['id']}/{t}/{v}")
            elif t != "cyfrowy" and r.get("stron_wyn", 0) < r.get("stron_skan", r.get("stron_plan", p["stron_plan"])):   # strony skanu (rozkładówki: mniej obrazów; 10.12: wg klasyfikacji aplikacji)
                niepelne.append(f"{p['id']}/{t}/{v}: {r.get('stron_wyn', 0)}/{r.get('stron_skan', r.get('stron_plan', p['stron_plan']))}")
            if t != "cyfrowy" and r and r.get("nie_skan"): nie_skan.append(f"{p['id']}/{t}/{v}: {r['nie_skan']}")
R["zalozenia"]["M1_kompletnosc"] = {"ok": not brak1 and not niepelne and not braki, "bez_wyniku": brak1[:40], "ile_bez_wyniku": len(brak1),
    "niepelne_strony": niepelne[:40], "zrodlo": braki,
    "strony_nie_skan": nie_skan[:20],   # informacyjnie: strony skanu, które aplikacja czyta warstwą tekstu (obrazów/słów)
    "remedium": ("bez wyniku/niepełne: zwiększ MIN w pomiar.conf albo NSHARD (limit czasu), sprawdź dziennik shardu (awaria harnessu); "
                 "źródło: dokument niedostępny/zmieniony — pula_scal usunie go przy odświeżeniu puli (ODSWIEZ)")
                if (brak1 or niepelne or braki) else ""}
if brak1 or niepelne or braki: bad.append("M1")
# M2
for r in wyn:
    why = None
    if r.get("rc") == "blad_miary": why = "błąd miary: " + r.get("blad", "")
    elif r.get("rc") not in (0, "brak"): why = f"harness rc={r.get('rc')}"
    elif r.get("rc") == 0 and not r.get("epub"): why = "brak EPUB"
    elif r.get("rc") == 0 and r.get("slow_wyn", 0) == 0 and r.get("slow_ref", 1) > 0: why = "pusty wynik"
    if why: lista.append({"rodzaj": "M2 błąd", "wersja": r["wersja"], "dok": r["id"], "kategoria": r["kategoria"], "tryb": r["tryb"], "co": why})
m2 = [x for x in lista if x["wersja"] == NOWA]
R["zalozenia"]["M2_bledy"] = {"ok": not m2, "ile": len(m2), "remedium": "lista do naprawy — odtwórz lokalnie (harness, ten dokument i tryb)" if m2 else ""}
if m2: bad.append("M2")
# M7 język: „pl” z puli, a w trybie cyfrowym < 50% słów w słowniku form polskich → język źle rozpoznany (p1: artykuł rosyjski);
# dokument poza średnimi i porównaniem wersji (OCR pol+eng na obcym alfabecie to szum), wykazany z remedium
zly_jez = sorted({r["id"] for r in wyn if r["tryb"] == "cyfrowy" and r.get("jezyk") == "pl" and r.get("slownik") is not None and r["slownik"] < 0.5})
R["zalozenia"]["M7_jezyk"] = {"ok": not zly_jez, "dokumenty": zly_jez,
    "remedium": "język źle rozpoznany w puli — pula.py jezyk(); odśwież pulę (pula.conf ODSWIEZ), P6 usunie" if zly_jez else ""}
if zly_jez: bad.append("M7")
# średnie
grp = defaultdict(list)
for r in wyn:
    if r.get("rc") == 0 and r["id"] not in zly_jez: grp[(r["wersja"], r["kategoria"], r["tryb"])].append(r)
sr = lambda rs, m: (round(statistics.mean(x[m] for x in rs if x.get(m) is not None), 4) if any(x.get(m) is not None for x in rs) else None)
trend = []
for (v, k, t), rs in sorted(grp.items()):
    trend.append({"przebieg": PR, "data": R["data"], "wersja": v, "kategoria": k, "tryb": t, "dok": len(rs),
                  **{m: sr(rs, m) for m in MIARY}, "tab_wyn/ref": f"{sum(x.get('tab_wyn', 0) for x in rs)}/{sum(x.get('tab_ref', 0) for x in rs)}",
                  "il_wyn/ref": f"{sum(x.get('il_wyn', 0) for x in rs)}/{sum(x.get('il_ref', 0) for x in rs)}"})
R["srednie"] = trend
# M3, M4 — pary dokumentów (te same id i tryb w obu wersjach)
reg, pop, wolniej = [], [], []
if STARA:
    for (v, k, t), rs in grp.items():
        if v != NOWA: continue
        m = GL[t]; par = [(W.get((x["id"], t, STARA)), x) for x in rs]
        par = [(a, b) for a, b in par if a and a.get("rc") == 0 and a.get(m) is not None and b.get(m) is not None]
        if not par: continue
        d = statistics.mean(b[m] - a[m] for a, b in par)
        if d < -0.01: reg.append(f"{k}/{t}: {m} {d * 100:+.1f} pkt ({len(par)} dok.)")
        for a, b in par:
            dd = b[m] - a[m]
            if dd < -0.05: lista.append({"rodzaj": "M3 regresja", "wersja": NOWA, "dok": b["id"], "kategoria": k, "tryb": t,
                                         "co": f"{m} {a[m]:.3f} → {b[m]:.3f}"})
            elif dd > 0.05: pop.append(f"{b['id']} {k}/{t}: {m} {a[m]:.3f} → {b[m]:.3f}")
        if t != "cyfrowy":
            sa = [a["s_str"] for a, b in par if a.get("s_str")]; sb = [b["s_str"] for a, b in par if b.get("s_str")]
            if sa and sb and statistics.mean(sb) > 1.25 * statistics.mean(sa):
                wolniej.append(f"{k}/{t}: {statistics.mean(sa):.1f} → {statistics.mean(sb):.1f} s/str.")
m3 = [x for x in lista if x["rodzaj"] == "M3 regresja"]
R["zalozenia"]["M3_regresja"] = {"ok": not reg and not m3, "kategorie": reg, "dokumenty": len(m3), "poprawy": pop[:30],
    "remedium": "lista do naprawy: porównaj wynik obu wersji na dokumencie (harness), znajdź zmianę, która pogorszyła" if (reg or m3) else ""}
if reg or m3: bad.append("M3")
R["zalozenia"]["M4_czas"] = {"ok": not wolniej, "wolniej": wolniej,
    "remedium": "profil czasu stron ([czas] w skan0.log) w obu wersjach — co nowego kosztuje" if wolniej else ""}
if wolniej: bad.append("M4")
for x in wolniej: lista.append({"rodzaj": "M4 czas", "wersja": NOWA, "dok": "-", "kategoria": x.split("/")[0], "tryb": x.split("/")[1].split(":")[0], "co": x})
# M8 nagłówki (pomiar p4: M3 patrzył tylko na tekst F1 — spadek nag_r literatury/skan 0,684 → 0,577 przeszedł bez echa):
# średnia par dokumentów z nagłówkami we wzorcu; kategoria −2 pkt R albo P → naruszone, dokumenty ±0,1 na liście
m8, m8p = [], []
if STARA:
    for (v, k, t), rs in grp.items():
        if v != NOWA: continue
        for m in ("nag_r", "nag_p"):
            par = [(W.get((x["id"], t, STARA)), x) for x in rs if x.get("nag_ref", 0) > 0]
            par = [(a, b) for a, b in par if a and a.get("rc") == 0 and a.get(m) is not None and b.get(m) is not None]
            if not par: continue
            d = statistics.mean(b[m] - a[m] for a, b in par)
            if d < -0.02: m8.append(f"{k}/{t}: {m} {d * 100:+.1f} pkt ({len(par)} dok.)")
            for a, b in par:
                dd = b[m] - a[m]
                if dd <= -0.1: lista.append({"rodzaj": "M8 nagłówki", "wersja": NOWA, "dok": b["id"], "kategoria": k, "tryb": t,
                                             "co": f"{m} {a[m]:.3f} → {b[m]:.3f} (nag. wyn {a.get('nag_wyn')} → {b.get('nag_wyn')}, wzorzec {b.get('nag_ref')})"})
                elif dd >= 0.1: m8p.append(f"{b['id']} {k}/{t}: {m} {a[m]:.3f} → {b[m]:.3f}")
R["zalozenia"]["M8_naglowki"] = {"ok": not m8, "kategorie": m8, "dokumenty": sum(1 for x in lista if x["rodzaj"] == "M8 nagłówki"), "poprawy": m8p[:30],
    "remedium": "lista do naprawy (M8): porównaj nagłówki obu wersji na dokumencie (harness, spis.tsv/EPUB) — łączenie/dzielenie tytułów, progi stopnia pisma" if m8 else ""}
if m8: bad.append("M8")
# M9 kolejność czytania i tabele (09.12, miary OmniDocBench: ned, teds): jak M8 — kategoria −2 pkt → naruszone
m9, m9p = [], []
if STARA:
    for (v, k, t), rs in grp.items():
        if v != NOWA: continue
        for m in ("ned", "teds"):
            par = [(W.get((x["id"], t, STARA)), x) for x in rs]
            par = [(a, b) for a, b in par if a and a.get("rc") == 0 and a.get(m) is not None and b.get(m) is not None]
            if not par: continue
            d = statistics.mean(b[m] - a[m] for a, b in par)
            if d < -0.02: m9.append(f"{k}/{t}: {m} {d * 100:+.1f} pkt ({len(par)} dok.)")
            for a, b in par:
                dd = b[m] - a[m]
                if dd <= -0.1: lista.append({"rodzaj": "M9 " + m, "wersja": NOWA, "dok": b["id"], "kategoria": k, "tryb": t, "co": f"{m} {a[m]:.3f} → {b[m]:.3f}"})
                elif dd >= 0.1: m9p.append(f"{b['id']} {k}/{t}: {m} {a[m]:.3f} → {b[m]:.3f}")
R["zalozenia"]["M9_kolejnosc_tabele"] = {"ok": not m9, "kategorie": m9, "poprawy": m9p[:30],
    "remedium": "lista do naprawy (M9): ned — kolejność kolumn/akapitów/przypisów w EPUB; teds — wykrycie i komórki tabel (harness, ten dokument)" if m9 else ""}
if m9: bad.append("M9")
# M5
kz = defaultdict(set)
for r in wyn:
    if r["wersja"] == NOWA and r.get("rc") == 0: kz[r["kategoria"]].add(r["id"])
kp = sorted(set(p["kategoria"] for p in plan))
m5 = {k: f"{len(kz[k])}/{NA}" for k in kp if len(kz[k]) < 0.8 * NA}
R["zalozenia"]["M5_reprezentatywnosc"] = {"ok": not m5, "braki": m5,
    "remedium": "za mało zmierzonych w kategorii — usuń przyczyny M1/M2 albo zwiększ NA_KAT" if m5 else ""}
if m5: bad.append("M5")
# M6 rozłączność z treningiem (plan_info.json z kroku planu)
pi = next(iter(glob.glob(f"{D}/**/plan_info.json", recursive=True)), None)
pi = json.load(open(pi)) if pi else {"trening_znany": False, "wykluczone_z_treningu": []}
R["zalozenia"]["M6_rozlacznosc_z_treningiem"] = {"ok": pi["trening_znany"], "wykluczone": pi["wykluczone_z_treningu"],
    "remedium": "" if pi["trening_znany"] else "plan bez listy treningu B (zebrane.txt) — sprawdź krok planu pomiar.yml (wydanie struktura-b)"}
if not pi["trening_znany"]: bad.append("M6")
R["naruszone"] = bad; R["lista_do_naprawy"] = len(lista)

with open(f"{OUT}/p{PR}.jsonl", "w") as f:
    for r in sorted(wyn, key=key): f.write(json.dumps(r, ensure_ascii=False) + "\n")
old = [json.loads(l) for l in open(f"{OUT}/trend.jsonl")] if os.path.exists(f"{OUT}/trend.jsonl") else []
old = [x for x in old if x["przebieg"] != PR]   # ponowiony przebieg zastępuje swoje wiersze
with open(f"{OUT}/trend.jsonl", "w") as f:
    for x in old + trend: f.write(json.dumps(x, ensure_ascii=False) + "\n")
json.dump(R, open(f"{OUT}/raport_p{PR}.json", "w"), ensure_ascii=False, indent=1)
f1 = lambda x: "–" if x is None else f"{x:.3f}"
md = [f"## Pomiar skuteczności — przebieg {PR}, wersje {' → '.join(WER)} ({R['data']} UTC)", "",
      "| założenie | ok | szczegóły |", "|---|---|---|"]
for k, v in R["zalozenia"].items():
    md.append(f"| {k} | {'✅' if v['ok'] else '❌'} | {json.dumps({a: b for a, b in v.items() if a != 'ok' and b}, ensure_ascii=False)[:400]} |")
md += ["", "| kategoria | tryb | wersja | dok. | tekst F1 | kolejność NED | nagłówki R/P | tabele TEDS (struktura) | słownik | conf | s/str | tabele wyn/ref | ilustracje wyn/ref |",
       "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for x in sorted(trend, key=lambda x: (x["kategoria"], x["tryb"], x["wersja"])):
    md.append(f"| {x['kategoria']} | {x['tryb']} | {x['wersja']} | {x['dok']} | {f1(x['tekst_f1'])} | {f1(x.get('ned'))} | {f1(x['nag_r'])}/{f1(x['nag_p'])} | "
              f"{f1(x.get('teds'))} ({f1(x.get('teds_s'))}) | "
              f"{f1(x['slownik'])} | {f1(x['conf'])} | {x['s_str'] or '–'} | {x['tab_wyn/ref']} | {x['il_wyn/ref']} |")
L = [f"# Lista do naprawy — pomiar przebieg {PR} (wersja {NOWA}{' vs ' + STARA if STARA else ''}, {R['data']} UTC)", "",
     f"Naruszone: {', '.join(bad) or 'brak'}. Pozycji: {len(lista)}.", "", "| rodzaj | dokument | kategoria | tryb | co |", "|---|---|---|---|---|"]
L += [f"| {x['rodzaj']} | {x['dok']} | {x['kategoria']} | {x['tryb']} | {x['co']} |" for x in lista if x["wersja"] == NOWA]
if pop: L += ["", "## Poprawy (> 5 pkt)", ""] + [f"- {p}" for p in pop]
open(f"{OUT}/lista_do_naprawy.md", "w").write("\n".join(L) + "\n")
print("\n".join(md))
S = os.environ.get("GITHUB_STEP_SUMMARY")
if S: open(S, "a").write("\n".join(md + [""] + L) + "\n")
sys.exit(1 if bad else 0)
