#!/usr/bin/env python3
"""Strażnik założeń etapu B (reguła ogólna: każde odstępstwo od założeń — nawet o kilka procent — jest WIDOCZNE
i ma przypisane remedium; nic nie przechodzi po cichu).
  python3 straznik_b.py <katalog b> <katalog wyj> <raport.json>   → kod wyjścia 1, gdy którekolwiek założenie złamane
Założenia i remedia:
  Z1 całe dokumenty: każdy wybrany dokument ma wiersze OCR z KAŻDEJ strony → inaczej poza danymi + kolejka następnej
     rundy (zbior_b.py KOLEJKA bierze go najpierw, w całości); błąd przygotowania (wzorzec/skan) → odrzucony z powodem.
  Z2 rozłączność z oceną: żaden OAI z dane/ocena_bn.txt w danych → inaczej przebieg nieważny (dane usuwane).
  Z3 plan wykonany: wybrano NK książek i NA artykułów → braki wykazane (remedium: większy CZAS pobierania / NSHARD).
  Z5 nowe dokumenty: żaden wybór spoza kolejki nie powtarza OAI z poprzednich rund (lista zebrane.txt z planu).
  Z4 etykiety z oryginału: wierszy bez dopasowania („brak”) ≤ 15% dokumentu (tekst w grafice oryginału — obraz/wektor
     bez warstwy tekstu — to rola „ilustracja”, nie brak; runda 5: 81/84 niedopasowanych wierszy próby Kolei) → inaczej stan „do_przegladu”: poza
     treningiem, wraca w kolejce do ponownego etykietowania (drugi raz > 15% → odrzucony z powodem).
Raport: JSON + tabela w podsumowaniu przebiegu (GITHUB_STEP_SUMMARY)."""
import statistics, sys, os, json, re, ast, glob

B, O, OUT = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
EVAL = set(l.split()[0] for l in open(os.path.join(HERE, "..", "dane", "ocena_bn.txt")) if l.strip())
_pf = os.path.join(HERE, "..", "dane", "pula_bn.txt")   # pula akceptacyjna — też rozłączna z treningiem (Z2)
if os.path.exists(_pf): EVAL |= set(l.split()[0] for l in open(_pf) if l.strip())
NK, NA = int(os.environ.get("NK", "0")), int(os.environ.get("NA", "0"))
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
        if m: et[m.group(1)] = (int(m.group(3)), ast.literal_eval(m.group(5)), ast.literal_eval(m.group(4)).get("brak", 0))

R = {"zalozenia": {}, "kolejka": [], "odrzucone": [], "przeglad": [], "dokumenty": {}}
bad = []
# Z0 narzędzia: etap_b.sh nie znalazł plików paczki narzedzia-b → nic nie przetworzono, dokumenty wracają do kolejki
_bn = os.path.join(O, "brak_narzedzi.txt")
if os.path.exists(_bn):
    R["zalozenia"]["Z0_narzedzia"] = {"ok": False, "brak": open(_bn).read().split(),
        "remedium": "przebuduj paczkę: KonwerterPDF tests/korpus/struktura/pakuj_b.sh (tar -h, kontrola kompletu) i wypchnij narzedzia-b"}
    bad.append("Z0")
# Z1
niekompl = []
for ID, m in sorted(metas.items()):
    N, L = komp.get(ID, (m["stron"], 0))
    st = "kompletny" if L >= N and ID in et else "niekompletny"
    R["dokumenty"][ID] = {"oai": m["oai"], "stron": N, "stron_ocr": L, "stan": st, "z_kolejki": m.get("z_kolejki", False)}
    if st == "kompletny": continue
    if not os.path.exists(_bn) and (not os.path.exists(f"{O}/sk/docs/{ID}/{ID}.pdf") or not os.path.exists(f"{O}/wz/{ID}.json")):
        R["odrzucone"].append({"id": ID, "oai": m["oai"], "powod": "błąd przygotowania (wzorzec albo skan)"})
    elif m.get("rodzaj") == "doclaynet":   # strony DocLayNet nie wracają w kolejce — następny przebieg bierze inny plik
        R["odrzucone"].append({"id": ID, "oai": m["oai"], "powod": f"DocLayNet niekompletny ({L}/{N} str.) — nie ponawiamy"})
    elif m.get("proba", 1) >= 3:
        R["odrzucone"].append({"id": ID, "oai": m["oai"], "powod": f"trzeci raz niekompletny ({L}/{N} str.) — za długi na przebieg"})
    else:
        R["kolejka"].append({k: m[k] for k in ("oai", "zrodlo", "rodzaj", "stron", "jezyk", "tytul", "licencja", "wydawca", "shard", "proba") if k in m})
    niekompl.append(f"{ID} {L}/{N}")
R["zalozenia"]["Z1_cale_dokumenty"] = {"ok": not niekompl, "niekompletne": niekompl,
    "remedium": "poza danymi; do kolejki następnej rundy (w całości, przed nowymi; DocLayNet — bez ponowienia)" if niekompl else ""}
if niekompl: bad.append("Z1")
# Z2
kol = sorted(m["oai"] for m in metas.values() if m["oai"] in EVAL)
R["zalozenia"]["Z2_rozlacznosc_z_ocena"] = {"ok": not kol, "kolizje": kol, "remedium": "dane przebiegu usunięte" if kol else ""}
if kol:
    bad.append("Z2")
    for f in glob.glob(f"{O}/dane.jsonl.gz") + glob.glob(f"{O}/dane.e6.jsonl.gz"): os.remove(f)   # 15.12: także etykiety E6
# Z3
nk = sum(1 for m in metas.values() if m["rodzaj"] == "books" and not m.get("z_kolejki"))
na = sum(1 for m in metas.values() if m["rodzaj"] == "articles" and not m.get("z_kolejki"))
PL = json.load(open(f"{B}/plan.json")) if os.path.exists(f"{B}/plan.json") else {"nk_cel": NK, "na_cel": NA, "kolejka_stron": 0}
NKc, NAc = PL["nk_cel"], PL["na_cel"]
# 09.12 (r20: książki 1–4 przy budżecie wypełnionym w 92–100%): cel liczby dokumentów jest orientacyjny, wiążący jest budżet
#    stron — plan spełniony także, gdy strony przebiegu ≥ 90% BUDZET
st_przeb = sum(m["stron"] for m in metas.values() if m.get("rodzaj") != "doclaynet")
z3 = (nk >= NKc and na >= NAc) or st_przeb >= 0.9 * PL.get("budzet", 10**9)
# 08.12 (r18): źródło czytane od początku listy = wyczerpane (same zebrane) — inne remedium niż limit czasu/budżetu
oai = PL.get("oai", [])
poczatek = [o["kind"] for o in oai if o.get("start") != "losowy"]
rem3 = ("" if z3 else ("pobieranie zaczęło od początku listy OAI (" + ", ".join(poczatek) + ") — źródło tam wyczerpane: OAI_START=losowy w b.conf; "
        "jeśli ustawione — serwer odrzucił token startingId (dziennik: START OAI) → zbiory OAI (set) albo inne źródło")
        if poczatek else "mniej dokumentów w budżecie stron albo w czasie pobierania — przyczynę podaje „odrzuty” (główny powód → "
                         "pdf_niepobrany: serwer/CI; budzet_stron: BUDZET; limit_czasu: CZAS/OKNO; wydawca_oceny/limit_3_na_zrodlo: większe okno n_want·15; "
                         "mało kandydatów książek przy rozłącznym podziale (09.12: ~11 wolnych książek BN na rundę) → inne źródło książek)")
R["zalozenia"]["Z3_plan_wyboru"] = {"ok": z3, "ksiazki": f"{nk}/{NKc}", "artykuly": f"{na}/{NAc}", "stron": f"{st_przeb}/{PL.get('budzet')}", "kolejka_stron": PL["kolejka_stron"],
    "start_oai": {o["kind"]: o.get("startingId") if o.get("start") == "losowy" else "początek" for o in oai},
    "odrzuty": PL.get("odrzuty", {}), "remedium": rem3}
if not z3: bad.append("Z3")
# Z4
for ID, (n, br, b) in et.items():
    # liczba z roli „brak” (nie z sumy przyczyn — runda 3: przyczyny „inne_*” wypadły z sumy i Z4 nic nie wykazał)
    if n and b / n > 0.15:
        R["przeglad"].append({"id": ID, "brak_proc": round(100 * b / n, 1), "przyczyny": br})
        if ID in R["dokumenty"]: R["dokumenty"][ID]["stan"] = "do_przegladu"   # nie trenuje; wraca do kolejki (kolejka_b.py)
R["zalozenia"]["Z4_etykiety"] = {"ok": not R["przeglad"], "do_przegladu": R["przeglad"],
    "remedium": "poza danymi treningowymi; dokument wraca w kolejce do ponownego etykietowania — gdy znów > 15%, odrzucony z powodem" if R["przeglad"] else ""}
if R["przeglad"]: bad.append("Z4")
# Z5 nowe dokumenty są nowe: wybór spoza kolejki nie może powtarzać OAI z poprzednich rund (07.12: r8–r15 powtarzały
#    60–94% — podział trening/test po ID przepuszczał tę samą książkę do testu, zawyżając wynik C4)
zf = os.environ.get("ZEBRANE")
ZEB = set(l.strip() for l in open(zf) if l.strip()) if zf and os.path.exists(zf) else None
pow_ = sorted(ID for ID, m in metas.items() if not m.get("z_kolejki") and ZEB is not None and m["oai"] in ZEB)
R["zalozenia"]["Z5_nowe_dokumenty"] = {"ok": ZEB is not None and not pow_, "powtorzone": pow_, "lista_zebranych": ZEB is not None,
    "remedium": ("brak zebrane.txt — plan musi go przekazać (kolejka_b.py)" if ZEB is None else
                 "powtórki z poprzednich rund — trening łączy je po OAI (jedno wystąpienie w teście); sprawdzić ZEBRANE w zbior_b.py") if (ZEB is None or pow_) else ""}
if ZEB is None or pow_: bad.append("Z5")
# Z7 (09.12) zniszczenia Augraphy wykonane: udział stron, na których potok odrzucono (błąd/zmiana rozmiaru) ≤ 10%
aug_all, aug_bad = 0, []
for f in glob.glob(f"{O}/sk/docs/*/*.json"):
    try: sm = json.load(open(f))
    except Exception: continue
    for pg, pp in sm.items():
        if "augraphy" in pp:
            aug_all += 1
            if isinstance(pp["augraphy"], str): aug_bad.append(f"{os.path.basename(f)[:-5]}:{pg} {pp['augraphy']}")
z7 = aug_all == 0 or len(aug_bad) <= 0.1 * aug_all
R["zalozenia"]["Z7_augraphy"] = {"ok": z7, "stron_augraphy": aug_all, "odrzucone": aug_bad[:10], "ile_odrzuconych": len(aug_bad),
    "remedium": "" if z7 else "potok Augraphy odrzucany — sprawdź wersję augraphy w CI (pip) i powód w <skan>.json; strony poszły z własnym zniszczeniem"}
if not z7: bad.append("Z7")
# Z8 (09.12, plan D) DocLayNet: zaplanowane strony pobrane (≥ 90% DLN z b.conf) i ramki klas pokrywają wiersze pdfminera
#    (sonda 2: mediana 1,000) — dokument z pokryciem < 0,8 (inny układ współrzędnych/obrócona strona) poza danymi
DLN = int(os.environ.get("DLN", "0") or 0)
dl = {ID: m for ID, m in metas.items() if m.get("rodzaj") == "doclaynet"}
if DLN or dl:
    st8 = sum(m["stron"] for m in dl.values()); pok = {}
    for ID in dl:
        try: pok[ID] = json.load(open(f"{O}/wz/{ID}.json")).get("dln_pokrycie", 0)
        except Exception: pass
    slabe = sorted(ID for ID, v in pok.items() if v < 0.8)
    for ID in slabe:
        if ID in R["dokumenty"]: R["dokumenty"][ID]["stan"] = "do_przegladu"
    z8 = st8 >= 0.9 * DLN and not slabe
    R["zalozenia"]["Z8_doclaynet"] = {"ok": z8, "stron": f"{st8}/{DLN}", "dokumentow": len(dl),
        "pokrycie_mediana": round(statistics.median(pok.values()), 3) if pok else None, "slabe_pokrycie": slabe,
        "remedium": "" if z8 else ("mniej stron: dziennik kroku zbioru (DocLayNet: …) — pobieranie z huggingface.co albo plik z mniejszą liczbą stron; " if st8 < 0.9 * DLN else "")
                    + ("dokumenty ze słabym pokryciem poza danymi — " + ("strony bez warstwy tekstu (0 wierszy pdfminera; dln_b.py pomija strony bez pdf_cells)"
                       if all(json.load(open(f"{O}/wz/{i}.json")).get("dln_wierszy", 1) == 0 for i in slabe if os.path.exists(f"{O}/wz/{i}.json"))
                       else "sprawdź układ współrzędnych (dln_b.py, sonda 2)") if slabe else "")}
    if not z8: bad.append("Z8")
# Z10 (09.12, 1.48.2) błędy stron harnessu: wyjątek analizy strony (aplikacja czyta wtedy stronę dawnym trybem —
#    gorszy układ, użytkownik nie widzi przyczyny). r19–r21: ArrayIndexOutOfBounds w ~15% dokumentów. Każdy błąd widoczny.
bst = []
if os.path.exists(f"{O}/bledy_stron.tsv"):
    for ln in open(f"{O}/bledy_stron.tsv"):
        c = ln.rstrip("\n").split("\t")
        if len(c) >= 2 and c[1].isdigit(): bst.append((c[0], int(c[1]), c[2] if len(c) > 2 else ""))
z10 = not bst
R["zalozenia"]["Z10_bledy_stron"] = {"ok": z10, "dokumentow": len(bst), "stron": sum(n for _, n, _ in bst),
    "wyjatki": sorted({w for _, _, w in bst})[:4], "przyklady": [i for i, _, _ in bst[:5]],
    "remedium": "" if z10 else "stos w dzienniku kroku etapu („BŁĘDY STRON”) → poprawka w ScanLayout (granice), test w TestV148, nowa paczka narzedzia-b; dokumenty wracają w kolejce (Z1)"}
if not z10: bad.append("Z10")
R["wynik"] = "OK" if not bad else "ZŁAMANE: " + ", ".join(bad)
json.dump(R, open(OUT, "w"), ensure_ascii=False, indent=1)
lines = [f"### Strażnik założeń: {R['wynik']}", "", "| założenie | stan | szczegóły | remedium |", "|---|---|---|---|"]
for k, v in R["zalozenia"].items():
    det = {kk: vv for kk, vv in v.items() if kk not in ("ok", "remedium")}
    lines.append(f"| {k} | {'✅' if v['ok'] else '❌'} | {json.dumps(det, ensure_ascii=False)[:300]} | {v['remedium']} |")
txt = "\n".join(lines) + "\n"
print(txt)
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(txt)
sys.exit(1 if bad else 0)
