#!/usr/bin/env python3
"""Etap C planu struktury: klasyfikator ról wierszy OCR (LightGBM) na danych etapu B.
  python3 trenuj_c.py <katalog z b_r*_s*.{jsonl.gz,raport.json,meta.jsonl}> <ocena_bn.txt> <katalog wyjścia>
Wejście: cechy wiersza (LineFeatures.kt) + cechy wiersza poprzedniego i następnego w kolejności czytania (te same
liczby policzy aplikacja: przesunięcie o jeden wiersz w obrębie dokumentu). Role: tekst, nag1–3, pagina, numer, spis,
lista, podpis (+ ilustracja, jeśli jest w danych); „brak” poza treningiem.
Podział PO DOKUMENTACH (test 15%, deterministycznie z ID) — wiersze jednej książki nigdy w obu częściach.
Strażnik C (kod wyjścia 1 + opis i remedium, gdy złamane):
  C1 rozłączność treningu i testu po dokumentach;  C2 tylko dokumenty czyste (raport „kompletny”, korekty z
  dane/korekty_b, udział „brak” w danych ≤ 15%);  C3 żaden OAI z zestawu oceny;  C4 każda rola ≥ 1000 wierszy
  treningu i ≥ 200 testu;  C5 krzywa uczenia 25/50/100% — wzrost makro-F1 w ostatnim kroku > 1 pkt → wykazane
  „więcej danych pomoże” (nie błąd, ale decyzja dla B);  C7 odporność na marginesy skanu: test z treścią przesuniętą
  i ściśniętą na stronie (jak skan z szerokim marginesem / połówka rozkładówki) — spadek F1 pagina+numer > 3 pkt = złamane.
Cechy (08.12): POCHODNE=1 dokłada 8 cech położenia względem obszaru treści strony (LineRoles.derive w aplikacji — ten
sam kod liczbowy), BEZ_ABS=1 usuwa położenie względem krawędzi obrazu (y0 y1 x0 x1 edge_top edge_bot): skan z szerokim
marginesem (SEP zeszyt 2: numery stron na 0,86–0,89 wysokości, cecha edge_bot ma próg 0,9) nie zmienia wtedy cech.
Lista cech wiersza → cechy.txt (aplikacja składa wektor po nazwach).
Wynik: model.txt (LightGBM), wyniki.json (miary na rolę, macierz pomyłek, krzywa, ważność cech), raport na stdout."""
import sys, os, json, glob, gzip, hashlib, collections, time
import numpy as np
import lightgbm as lgb

D, EVALF, O = sys.argv[1:4]
os.makedirs(O, exist_ok=True)
KOREKTY = os.environ.get("KOREKTY", "")
EVAL = set(l.split()[0] for l in open(EVALF) if l.strip())
t0 = time.time()

# ---- dokumenty czyste (C2) i rozłączność z oceną (C3)
rap = {os.path.basename(f): f for f in glob.glob(f"{D}/b_r*_s*.raport.json")}
if KOREKTY:
    for f in glob.glob(f"{KOREKTY}/*.raport.json"): rap[os.path.basename(f)] = f
stan, przeg = {}, set()
for f in rap.values():
    R = json.load(open(f))
    przeg |= {p["id"] for p in R.get("przeglad", [])}
    for ID, d in R["dokumenty"].items(): stan[ID] = d
meta = {}
for f in glob.glob(f"{D}/b_r*_s*.meta.jsonl"):
    for l in open(f):
        if l.strip(): m = json.loads(l); meta[m["id"]] = m
ok_doc = {ID for ID, d in stan.items() if d["stan"] == "kompletny" and ID not in przeg}
kolizje = sorted(ID for ID in ok_doc if meta.get(ID, {}).get("oai") in EVAL)

# ---- wczytanie (tylko pliki z raportem; dane bez raportu — np. próby r0 — pomijane); dokument od razu do numpy
# (lista list floatów dla ~9 mln wierszy nie mieści się w pamięci)
ROLE = ["tekst", "nag1", "nag2", "nag3", "pagina", "numer", "spis", "lista", "podpis", "ilustracja"]
DLN_T = os.environ.get("DLN_TRENING", "0") == "1"
POMIN = set(os.environ.get("POMIN_ROLE", "").split(","))   # np. ilustracja — dopóki nie ma jej we wszystkich dokumentach
ROLE = [r for r in ROLE if r not in POMIN]
RUNDY = os.environ.get("RUNDY")   # np. "1-8": tylko te rundy (odtworzenie C4 przy innym podziale)
def runda_ok(f):
    if not RUNDY: return True
    a, b = map(int, RUNDY.split("-")); r = int(os.path.basename(f).split("_")[1][1:]); return a <= r <= b
cur = collections.defaultdict(list)
ZRZUT_O2 = os.environ.get("ZRZUT_O2")
strony_pdf = {}
test_pdf = []
docs_y, docs_f, docs_p, docs_o = {}, {}, {}, {}
# 10.12 E1 test górnej granicy: ORAKUL=1 dokłada typografię wzorca z cyfrowego PDF (etykiety.py „ob” pogrubienie, „osz”
#    stopień/tekst; wiersz + sąsiedzi) — NIE dla aplikacji, tylko miara, ile dałaby cecha pogrubienia. ORAKUL_TYLKO=1: tylko
#    dokumenty z tymi polami (rundy od r23) — oba ramiona porównania (ORAKUL=0/1) na tych samych dokumentach
ORAKUL = os.environ.get("ORAKUL", "0") == "1"; ORAKUL_TYLKO = os.environ.get("ORAKUL_TYLKO", "0") == "1"
for f in sorted(glob.glob(f"{D}/b_r*_s*.jsonl.gz")):
    if os.path.basename(f).replace(".jsonl.gz", ".raport.json") not in rap or not runda_ok(f): continue
    cur.clear()
    for l in gzip.open(f, "rt"):
        d = json.loads(l)
        if d["k"] in ok_doc: cur[d["k"]].append((d["y"], d["f"], d.get("v", d["p"]), d.get("ob", np.nan), d.get("osz", np.nan), d["p"]))   # v: strona modelu (rozkładówka → 2 połówki)
    for k, v in cur.items():
        docs_y[k] = np.array([a[0] for a in v]); docs_f[k] = np.array([a[1] for a in v], dtype=np.float32); docs_p[k] = np.array([a[2] for a in v])
        if ZRZUT_O2: strony_pdf[k] = np.array([a[5] for a in v], dtype=np.int32)
        docs_o[k] = np.array([[a[3], a[4]] for a in v], dtype=np.float32)
brak_udz = {k: float((y == "brak").mean()) for k, y in docs_y.items()}
# 17.12 G2b: pary PDF+EPUB (wydanie struktura-p, meta profil „pary”) tylko w treningu; PARY=0 = ramię porównania bez nich
PARY = os.environ.get("PARY", "0") == "1"
PARY_JEZ = set(filter(None, os.environ.get("PARY_JEZ", "").split(",")))
# 18.12 diagnoza G2b: TEST_PARY=1 — test na odłożonych parach (15% par wg koszyka FOLD; reszta BN wraca do treningu), żeby
#   zobaczyć, czy model w ogóle uczy się z etykiet EPUB; TYLKO_PARY=1 — trening tylko na parach (walidacja BN bez zmian)
TEST_PARY = os.environ.get("TEST_PARY", "0") == "1"; TYLKO_PARY = os.environ.get("TYLKO_PARY", "0") == "1"
def jest_para(k): return meta.get(k, {}).get("profil") == "pary"   # 17.12: np. PARY_JEZ=pl — ramię bez angielskich par (G2c)
docs = sorted(k for k in docs_y if brak_udz[k] <= 0.15 and k not in kolizje and (not ORAKUL_TYLKO or not np.isnan(docs_o[k][:, 0]).all())
              and (PARY or TEST_PARY or meta.get(k, {}).get("profil") != "pary")
              and not (meta.get(k, {}).get("profil") == "pary" and PARY_JEZ and meta.get(k, {}).get("jezyk") not in PARY_JEZ))
print(f"pary PDF+EPUB w treningu: {sum(meta.get(k, {}).get('profil') == 'pary' for k in docs)} dok., w tym en "
      f"{sum(meta.get(k, {}).get('profil') == 'pary' and meta.get(k, {}).get('jezyk') == 'en' for k in docs)} (PARY={int(PARY)}, PARY_JEZ={','.join(sorted(PARY_JEZ)) or 'wszystkie'})", flush=True)
odrz_brak = sorted(k for k in docs_y if brak_udz[k] > 0.15)
BAZA = ["y0", "y1", "x0", "x1", "wid_reg", "h_body", "h_rank", "h_pct", "h_prev", "h_next",
        "gap_up", "gap_dn", "indent", "rgap", "center", "first_reg", "last_reg", "first_pg", "last_pg", "n_reg",
        "cols", "col", "chars", "words", "upper", "digits", "alpha", "starts_digit", "numbering", "num_depth",
        "roman", "bullet", "bullet_o", "lower_start", "ends_dot", "ends_colon", "ends_digit", "leader", "only_num", "caption",
        "rep_pages", "rep_edge", "edge_top", "edge_bot", "toc_sim", "toc_page", "pg_frac", "pg_lines", "same_x_prev", "same_x_next",
        "prev_ends_digit", "next_ends_digit", "prev_bullet", "next_bullet", "short_vs_reg", "allcaps_words", "x_left_reg", "dash_start"]
# 10.12 (audyt, E1): grubość kreski — rundy od r25 (harness z Stroke.kt); starsze dane bez tych kolumn → NaN. Do modelu tylko
#    z KRESKA=1 (aplikacja liczy je dopiero po wdrożeniu Stroke w ConvertService — inaczej dostałaby NaN zamiast wartości)
KRESKA_N = ["stroke_rel", "stroke_h", "ink_rel"]
NB0 = len(BAZA); BAZA = BAZA + KRESKA_N
for k in list(docs_f):
    a = docs_f[k]
    assert a.shape[1] in (NB0, len(BAZA)), f"cech w danych {a.shape[1]}, nazw {NB0}/{len(BAZA)} — LineFeatures.NAMES się zmieniło?"
    if a.shape[1] < len(BAZA): docs_f[k] = np.hstack([a, np.full((a.shape[0], len(BAZA) - a.shape[1]), np.nan, dtype=np.float32)])
NF0 = len(BAZA)
KRESKA = os.environ.get("KRESKA", "0") == "1"; KRESKA_TYLKO = os.environ.get("KRESKA_TYLKO", "0") == "1"
if KRESKA_TYLKO:   # porównanie kreska0/kreska na tych samych dokumentach (z pomiarem grubości kreski)
    docs = [k for k in docs if not np.isnan(docs_f[k][:, NB0]).all()]
POCH = ["r_y0", "r_y1", "r_x0", "r_x1", "gap_top_lh", "gap_bot_lh", "rank_top", "rank_bot"]
AUG = os.environ.get("AUG", "0") == "1"; AUG_FRAC = float(os.environ.get("AUG_FRAC", "1")); POCHODNE = os.environ.get("POCHODNE", "0") == "1"; BEZ_ABS = os.environ.get("BEZ_ABS", "0") == "1"
ABS = ["y0", "y1", "x0", "x1", "edge_top", "edge_bot"]
KEEP = [i for i, n in enumerate(BAZA) if not (BEZ_ABS and n in ABS) and (KRESKA or n not in KRESKA_N)]
cechy = [BAZA[i] for i in KEEP] + (POCH if POCHODNE else [])
NF = len(cechy)


def pochodne(F, P):
    """Położenie względem obszaru treści strony (ramka wszystkich wierszy strony) — LineRoles.derive (Kotlin) liczy to
    samo w double z tych samych wartości float32, bez zaokrągleń; wynik do float32."""
    D_ = np.zeros((len(F), 8), dtype=np.float64)
    for p in np.unique(P):
        ix = np.where(P == p)[0]
        y0 = F[ix, 0].astype(np.float64); y1 = F[ix, 1].astype(np.float64); x0 = F[ix, 2].astype(np.float64); x1 = F[ix, 3].astype(np.float64)
        top, bot, le, ri = y0.min(), y1.max(), x0.min(), x1.max()
        hh = max(bot - top, 1e-4); ww = max(ri - le, 1e-4); lh = np.maximum(y1 - y0, 1e-4)
        order = np.argsort(y0, kind="stable"); rank = np.empty(len(ix)); rank[order] = np.arange(len(ix))
        D_[ix, 0] = (y0 - top) / hh; D_[ix, 1] = (y1 - top) / hh; D_[ix, 2] = (x0 - le) / ww; D_[ix, 3] = (x1 - le) / ww
        D_[ix, 4] = np.minimum((y0 - top) / lh, 50.0); D_[ix, 5] = np.minimum((bot - y1) / lh, 50.0)
        D_[ix, 6] = np.minimum(rank, 5.0); D_[ix, 7] = np.minimum(len(ix) - 1 - rank, 5.0)
    return D_.astype(np.float32)


def margines(F, a=0.06, sy=0.82, ax=0.08, sx=0.84):
    """C7: ta sama strona na skanie z szerokim marginesem — treść ściśnięta do pasa 6–88% wysokości i 8–92% szerokości
    (cechy względne bez zmian; bezwzględne y/x i edge_top/edge_bot przeliczone jak w LineFeatures)."""
    G_ = F.copy()
    G_[:, 0] = a + sy * F[:, 0]; G_[:, 1] = a + sy * F[:, 1]; G_[:, 2] = ax + sx * F[:, 2]; G_[:, 3] = ax + sx * F[:, 3]
    G_[:, 42] = (G_[:, 0] < 0.1).astype(np.float32); G_[:, 43] = (G_[:, 1] > 0.9).astype(np.float32)
    return G_


def wektor(F, P):
    W_ = F[:, KEEP]
    return np.hstack([W_, pochodne(F, P)]) if POCHODNE else W_


def okno(V):
    z = np.zeros((1, V.shape[1]), dtype=np.float32)
    return np.hstack([V, np.vstack([z, V[:-1]]), np.vstack([V[1:], z])])
# Grupa = dokument źródłowy (OAI). 07.12: zbior_b.py wybierał te same OAI w kolejnych rundach pod nowymi ID (r15: 94%
# powtórek) — podział po ID wpuszczał tę samą książkę do treningu i testu. GRUPA=id odtwarza stary (zawyżony) podział.
GRUPA = os.environ.get("GRUPA", "oai")
def grp(k): return meta.get(k, {}).get("oai", k) if GRUPA == "oai" else k
# 10.12 FOLD (S2): obrót koszyków o 25·FOLD — FOLD=0 = dotychczasowy podział; FOLD 0/1/2 mają rozłączne testy i walidacje
#    (test [0,15)/[75,90)/[50,65), walidacja [15,25)/[90,100)/[65,75)) — średnia z 3 testów zmniejsza szum porównań (~±1 pkt)
FOLD = int(os.environ.get("FOLD", "0"))
def kosz(s): return (int(hashlib.md5(s.encode()).hexdigest(), 16) % 100 + 25 * FOLD) % 100
def h15(s): return kosz(s) < 15
# 10.12 E1: r23–r24 to prawie same dokumenty wyboru ukierunkowanego (profil) → test 3 dok. Przy ORAKUL_TYLKO=1 (porównanie
#    dwóch ramion na tych samych dokumentach) profil dopuszczony do testu/walidacji; zwykły trening bez zmian
TEST_PROFIL = os.environ.get("TEST_PROFIL", "1" if "1" in (os.environ.get("ORAKUL_TYLKO"), os.environ.get("KRESKA_TYLKO")) else "0") == "1"
def bez_profilu(k): return TEST_PROFIL or meta.get(k, {}).get("profil") is None
# w teście jedno wystąpienie na OAI (kolejne to te same strony z innym zniszczeniem — liczyłyby książkę wielokrotnie)
test_first = {}
for k in docs:
    # DocLayNet i dokumenty wyboru ukierunkowanego (meta „profil”, od r20 — Z9: nag3 ×4) nigdy w teście: test zostaje typowy
    # i porównywalny z wcześniejszymi modelami; w treningu są
    if TEST_PARY:
        if h15(grp(k)) and jest_para(k): test_first.setdefault(grp(k), k)
    elif h15(grp(k)) and not k.startswith("D") and bez_profilu(k): test_first.setdefault(grp(k), k)
TEST_DOCS = set(test_first.values())
# 10.12 walidacja z treningu (10% grup OAI, ten sam dobór co test): wczesne zatrzymanie (dotąd na teście — wynik testu
# lekko zawyżony) i przesunięcia decyzji na klasę pod makro-F1 (nag3: P 0,12 przy R 0,62 — 12,5 tys. wierszy tekstu jako nag3)
def hwal(s): return 15 <= kosz(s) < 25
wal_first = {}
for k in docs:
    if hwal(grp(k)) and not k.startswith("D") and bez_profilu(k): wal_first.setdefault(grp(k), k)
WAL_DOCS = set(wal_first.values())
XS, YS, GS, XM, PROBKA_P = [], [], [], [], []
# 10.12 SZYBKO=1 (S2): konfiguracja do eksperymentów — ~16 min zamiast ~70, wynik ~1 pkt niższy, ranking pomysłów; zwycięzcę
#    potwierdza trening pełny. Pomiar bench_c (CI 48461950681): tekst 12% = 3,32 s/it. wobec 6,78 przy 35%, F1 bez straty
SZYBKO = os.environ.get("SZYBKO", "0") == "1"
TEKST_PROBKA = float(os.environ.get("TEKST_PROBKA", "0.12"))   # „tekst” to ~88% wierszy: w treningu próbka z wagą 1/p
rs = np.random.RandomState(1)
# 09.12: kopie jednego OAI w treningu ≤ KOPII (r20–r21: ta sama książka w 4–19 przebiegach rundy — 54% stron r21; bez
# limitu 11 książek ważyłoby jak setki). Kolejne kopie to te same strony z innym zniszczeniem — 3 wystarczą jako augmentacja
# 10.12 trening r1–r22: limit 3 → makro-F1 0,7372, bez limitu 0,7398 (kopie z innym zniszczeniem działają jak augmentacja;
# powtórki w rundzie usuwa już Z11) — domyślnie bez limitu, C8 pokazuje rozkład kopii
KOPII = int(os.environ.get("KOPII", "999")); kopie = collections.Counter(); poza_kopie = 0
for gi, k in enumerate(docs):
    F = docs_f.pop(k); ya = docs_y.pop(k); pa = docs_p.pop(k)
    is_te = h15(grp(k))
    # DocLayNet (ID „D…”, plan D): tylko w treningu i tylko z DLN_TRENING=1 — test zostaje z Biblioteki Nauki, więc wynik
    # porównywalny z poprzednimi modelami (wariant z/bez DLN = ocena, czy obce dokumenty pomagają książkom)
    if k.startswith("D"):
        if not DLN_T: continue
        is_te = False
    if TEST_PARY and is_te and k not in TEST_DOCS: is_te = False   # przy teście na parach BN z koszyka testu → trening
    if not is_te and jest_para(k) and not PARY: continue            # PARY=0: pary tylko jako test (TEST_PARY)
    if not is_te and jest_para(k) and PARY_JEZ and meta[k].get("jezyk") not in PARY_JEZ: continue
    if is_te and k not in TEST_DOCS:
        # ukierunkowany z koszyka testu → trening, chyba że jego grupa OAI ma dokument w teście (ta sama książka w obu)
        if bez_profilu(k) or grp(k) in test_first: continue
        is_te = False
    is_wal = k in WAL_DOCS
    if TYLKO_PARY and not is_te and not is_wal and not jest_para(k): continue
    if not is_te and not is_wal and grp(k) in wal_first: continue   # kopia OAI z walidacji — nie do treningu
    if not is_te and not is_wal:
        kopie[grp(k)] += 1
        if kopie[grp(k)] > KOPII: poza_kopie += 1; continue
    Ok = okno(docs_o.pop(k))
    def ork(V): return np.hstack([V, Ok]) if ORAKUL else V
    full = ork(okno(wektor(F, pa)))
    y = np.array([ROLE.index(a) if a in ROLE else -1 for a in ya])
    keep = (y >= 0) & ((y != 0) | (rs.rand(len(y)) < TEKST_PROBKA) | is_te | is_wal)
    XS.append(full[keep]); YS.append(y[keep]); GS.append(np.full(keep.sum(), gi))
    if AUG and not is_te and not is_wal and rs.rand() < AUG_FRAC:   # AUG=1: druga kopia dokumentu z losowym marginesem (model uczy się niezależności od kadru skanu)
        a_, sy_ = rs.uniform(0.0, 0.12), rs.uniform(0.75, 1.0); ax_, sx_ = rs.uniform(0.0, 0.1), rs.uniform(0.8, 1.0)
        XS.append(ork(okno(wektor(margines(F, a_, min(sy_, 1 - a_), ax_, min(sx_, 1 - ax_)), pa)))[keep]); YS.append(y[keep]); GS.append(np.full(keep.sum(), gi))
    if is_te:
        if ZRZUT_O2: test_pdf.append(strony_pdf[k][keep])
        XM.append(ork(okno(wektor(margines(F), pa)))[keep])
        if len(PROBKA_P) < 3: PROBKA_P.append((pa, F))   # strażnik zgodności LineRoles.derive (pochodne.tsv)
X = np.vstack(XS); Y = np.concatenate(YS); G = np.concatenate(GS); del XS, YS, GS
XM = np.vstack(XM)
role_used = [r for i, r in enumerate(ROLE) if (Y == i).sum() > 0]
test_doc = {gi for gi, k in enumerate(docs) if k in TEST_DOCS}
te = np.isin(G, list(test_doc))
wal_doc = {gi for gi, k in enumerate(docs) if k in WAL_DOCS}
wa = np.isin(G, list(wal_doc)); tr = ~te & ~wa
n_oai = len({grp(k) for k in docs})
print(f"kopie OAI w treningu ≤ {KOPII}: pominięto {poza_kopie} dokumentów", flush=True)
print(f"konfiguracja: KRESKA {int(KRESKA)}/{int(KRESKA_TYLKO)}, ORAKUL {int(ORAKUL)}/{int(ORAKUL_TYLKO)}, FOLD {FOLD}, SZYBKO {int(SZYBKO)}, TEKST_PROBKA {TEKST_PROBKA}, ITER maks. {os.environ.get('ITER', '2000')}", flush=True)
print(f"dokumentów czystych {len(docs)} (unikalnych {GRUPA}: {n_oai}; test {len(test_doc)}), wierszy {len(Y)} (trening {tr.sum()}, walidacja {wa.sum()} w {len(wal_doc)} dok., test {te.sum()}), cech {X.shape[1]}, {time.time()-t0:.0f} s", flush=True)

if os.environ.get("ZRZUT"):   # 10.12: macierz cech do pomiarów szybkości/parametrów (bez ponownego czytania danych B)
    np.savez(os.environ["ZRZUT"], X=X, Y=Y, G=G, te=te, wa=wa, ROLE=np.array(ROLE), role_used=np.array(role_used)); print("zrzut", os.environ["ZRZUT"], flush=True)
    if os.environ.get("ZRZUT_STOP") == "1": sys.exit(0)
zal = {}
gtr = {grp(docs[g]) for g in set(G[tr].tolist())}; gte = {grp(docs[g]) for g in set(G[te].tolist())}
oai_tr = {meta.get(docs[g], {}).get("oai", docs[g]) for g in set(G[tr].tolist())}; oai_te = {meta.get(docs[g], {}).get("oai", docs[g]) for g in set(G[te].tolist())}
zal["C1_rozlacznosc_po_dokumentach"] = {"ok": not (oai_tr & oai_te), "grupa": GRUPA, "wspolne_oai_trening_test": len(oai_tr & oai_te),
    "remedium": "podział po OAI (GRUPA=oai) — ta sama książka w obu częściach zawyża wynik" if oai_tr & oai_te else ""}
zal["C2_tylko_czyste"] = {"ok": True, "odrzucone_brak_ponad_15": len(odrz_brak), "dok_niekompletne_lub_przeglad": len(stan) - len(ok_doc)}
n_dln = sum(1 for g in set(G[tr].tolist()) if docs[g].startswith("D"))
zal["C5_doclaynet"] = {"ok": not (set(G[te].tolist()) & {g for g, k in enumerate(docs) if k.startswith("D")}), "dokumentow_w_treningu": n_dln,
    "wlaczone": DLN_T, "remedium": ""}
# C8 (09.12): kopie jednego OAI w treningu ograniczone (widoczne: ile dokumentów odcięto) — powtórki rund to Z11 strażnika B
zal["C8_kopie_oai"] = {"ok": True, "limit": KOPII, "pominieto_dokumentow": poza_kopie,
    "najwiecej_kopii_przed_limitem": max(kopie.values()) if kopie else 0, "remedium": ""}
zal["C3_bez_ksiazek_oceny"] = {"ok": not kolizje, "kolizje": kolizje, "remedium": "usunięte z treningu; sprawdzić zbior_b.py" if kolizje else ""}
cnt_tr = {r: int((Y[tr] == ROLE.index(r)).sum()) for r in role_used}; cnt_te = {r: int((Y[te] == ROLE.index(r)).sum()) for r in role_used}
za_malo = [r for r in role_used if cnt_tr[r] < 1000 or cnt_te[r] < 200]
zal["C4_licznosc_rol"] = {"ok": not za_malo, "trening": cnt_tr, "test": cnt_te, "za_malo": za_malo,
                          "remedium": "więcej danych B dla tych ról (albo połączyć rolę)" if za_malo else ""}

# wagi: rzadkie role ważniejsze (pierwiastek odwrotnej częstości), żeby model nie zbywał ich „tekstem”
freq = np.bincount(Y[tr], minlength=len(ROLE)).astype(float)
freq[0] /= TEKST_PROBKA   # rzeczywista częstość tekstu
cw = np.where(freq > 0, (freq.max() / np.maximum(freq, 1)) ** 0.5, 0)
SW = cw.copy(); SW[0] = cw[0] / TEKST_PROBKA   # waga wiersza w treningu (tekst z próbki)
P = dict(objective="multiclass", num_class=len(ROLE), learning_rate=0.08, num_leaves=63, min_data_in_leaf=50,
         feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, verbose=-1, num_threads=os.cpu_count())
if SZYBKO: P.update(learning_rate=0.2, bagging_fraction=0.5, max_bin=63)


def makro(pred, yt):
    f = []
    for r in role_used:
        c = ROLE.index(r); tp = ((pred == c) & (yt == c)).sum(); fp = ((pred == c) & (yt != c)).sum(); fn_ = ((pred != c) & (yt == c)).sum()
        f.append(2 * tp / max(1, 2 * tp + fp + fn_))
    return float(np.mean(f))


# 10.12: zatrzymanie na makro-F1 walidacji (miara oceny), nie na ważonym logloss — logloss na nowych książkach rośnie
#    od ~24. iteracji (nadmierna pewność), choć F1 dalej rośnie (r22: 24 it., F1 0,7071 wobec 415 it., 0,7398)
def f_makro(preds, data):
    return "makro_F1", makro(np.asarray(preds).reshape(len(data.get_label()), -1).argmax(1), data.get_label().astype(int)), True


def train(idx, rounds=int(os.environ.get("ITER", "2000"))):
    ds = lgb.Dataset(X[idx], Y[idx], weight=SW[Y[idx]], free_raw_data=True)
    dv = lgb.Dataset(X[wa], Y[wa], reference=ds)   # 10.12: walidacja, nie test
    return lgb.train(dict(P, metric="None"), ds, rounds, valid_sets=[dv], feval=f_makro,
                     callbacks=[lgb.early_stopping(int(os.environ.get("CIERPLIWOSC", "80")), verbose=False)])


def evaluate(m):
    pr = m.predict(X[te], num_iteration=m.best_iteration).argmax(1); yt = Y[te]
    per = {}
    for r in role_used:
        c = ROLE.index(r); tp = int(((pr == c) & (yt == c)).sum()); fp = int(((pr == c) & (yt != c)).sum()); fn = int(((pr != c) & (yt == c)).sum())
        p = tp / (tp + fp) if tp + fp else 0.0; rc = tp / (tp + fn) if tp + fn else 0.0
        per[r] = {"P": round(p, 3), "R": round(rc, 3), "F1": round(2 * p * rc / (p + rc), 3) if p + rc else 0.0, "n": int((yt == c).sum())}
    macro = round(float(np.mean([per[r]["F1"] for r in role_used])), 4)
    return per, macro, pr


# krzywa uczenia po dokumentach treningowych
tr_docs = sorted(set(G[tr])); rng = np.random.RandomState(7); rng.shuffle(tr_docs)
curve = []
for frac in ((0.25, 0.5, 1.0) if os.environ.get("KRZYWA", "1") == "1" else (1.0,)):
    sel = set(tr_docs[:max(1, int(len(tr_docs) * frac))]); idx = np.where(tr & np.isin(G, list(sel)))[0]
    m = train(idx); per, macro, pr = evaluate(m)
    curve.append({"frac": frac, "dok": len(sel), "wierszy": int(len(idx)), "makro_F1": macro, "iteracje": m.best_iteration})
    print(f"krzywa {int(frac*100)}%: {len(sel)} dok., makro-F1 {macro}, iteracji {m.best_iteration}, {time.time()-t0:.0f} s", flush=True)
# 10.12: przy KRZYWA=0 jeden punkt — brak pomiaru, nie „wypłaszczona” (do 10.12 wniosek wypisywany bez pomiaru)
wzrost = round(100 * (curve[-1]["makro_F1"] - curve[-2]["makro_F1"]), 2) if len(curve) > 1 else None
zal["C5_krzywa_uczenia"] = {"ok": True, "krzywa": curve, "wzrost_ostatni_krok_pkt": wzrost,
                            "wniosek": "nie mierzono (KRZYWA=0)" if wzrost is None else
                                       "rośnie — więcej danych B pomoże" if wzrost > 1 else "wypłaszczona — dane nie są wąskim gardłem"}

cm = np.zeros((len(role_used), len(role_used)), dtype=int)
for a, b in zip(Y[te], pr):
    if ROLE[a] in role_used and ROLE[b] in role_used: cm[role_used.index(ROLE[a]), role_used.index(ROLE[b])] += 1
fn = [f"{n}" for n in range(NF)]
fnames = cechy + [f"p_{c}" for c in cechy] + [f"n_{c}" for c in cechy]
imp = sorted(zip(fnames, m.feature_importance("gain")), key=lambda x: -x[1])[:25]
# C9 (10.12) przesunięcia decyzji na klasę: argmax(surowe + δ), δ dobrane na walidacji pod makro-F1 (wzrost
#    współrzędnościowy, siatka −3…3), ocena na teście obok zwykłego argmax — aplikacja stosuje δ z przesuniecia.txt
delta = np.zeros(len(ROLE))
if os.environ.get("PRZESUN", "1") == "1" and wa.sum():
    rw = m.predict(X[wa], num_iteration=m.best_iteration, raw_score=True); yw = Y[wa]; best = makro(rw.argmax(1), yw)
    for _ in range(3):
        for r in role_used:
            c = ROLE.index(r); d0 = delta[c]
            for d in np.arange(-3, 3.01, 0.1):
                delta[c] = d; v = makro((rw + delta).argmax(1), yw)
                if v > best + 1e-6: best, d0 = v, d
            delta[c] = d0
rt = m.predict(X[te], num_iteration=m.best_iteration, raw_score=True)
m0, m1 = makro(rt.argmax(1), Y[te]), makro((rt + delta).argmax(1), Y[te])
pr_d = (rt + delta).argmax(1); per_d = {}
for r in role_used:
    c = ROLE.index(r); tp = int(((pr_d == c) & (Y[te] == c)).sum()); fp = int(((pr_d == c) & (Y[te] != c)).sum()); fn_ = int(((pr_d != c) & (Y[te] == c)).sum())
    per_d[r] = {"P": round(tp / max(1, tp + fp), 3), "R": round(tp / max(1, tp + fn_), 3), "F1": round(2 * tp / max(1, 2 * tp + fp + fn_), 3)}
zal["C9_przesuniecia"] = {"ok": m1 >= m0 - 0.002, "makro_F1_argmax": round(m0, 4), "makro_F1_przesuniete": round(m1, 4),
    "delta": {r: round(float(delta[ROLE.index(r)]), 2) for r in role_used}, "role_po": per_d,
    "remedium": "" if m1 >= m0 - 0.002 else "przesunięcia z walidacji nie przenoszą się na test — PRZESUN=0 (aplikacja: brak przesuniecia.txt)"}
for r in role_used: print(f"po δ {r:<9} P {per_d[r]['P']:.3f} R {per_d[r]['R']:.3f} F1 {per_d[r]['F1']:.3f}", flush=True)
print(f"przesunięcia: makro-F1 testu argmax {m0:.4f} → z δ {m1:.4f}; δ {zal['C9_przesuniecia']['delta']}", flush=True)
# C10 (10.12, audyt): miary celów ZALOZENIA — O2 nagłówki F1 (wykrycie, bez poziomu: p(nag1)+p(nag2)+p(nag3) ≥ próg dobrany
#    na walidacji) i O3 zgodność poziomów (wśród trafnie wykrytych). Dotąd tylko F1 nag1/2/3 osobno — mieszało O2 z O3;
#    r3 aug: wykrycie F1 0,627 (P 0,51, R 0,81 — 8,5 tys. wierszy tekstu jako nagłówek), poziom trafny 0,80
NAG = [ROLE.index(r) for r in ("nag1", "nag2", "nag3") if r in role_used]
if NAG and wa.sum():
    def f1n(ps, yt, th):
        pr = ps[:, NAG].sum(1) >= th; tr_ = np.isin(yt, NAG); tp = int((pr & tr_).sum())
        return 2 * tp / max(1, pr.sum() + tr_.sum()), tp / max(1, pr.sum()), tp / max(1, tr_.sum())
    pw = m.predict(X[wa], num_iteration=m.best_iteration); pt = m.predict(X[te], num_iteration=m.best_iteration)
    th = max(np.arange(0.1, 0.96, 0.025), key=lambda t: f1n(pw, Y[wa], t)[0])
    f_t, p_t, r_t = f1n(pt, Y[te], th); f_a, p_a, r_a = f1n(pt, Y[te], 0.5)
    if ZRZUT_O2:
        from niezgodne import zapisz
        if oai_te & oai_tr or EVAL & (oai_te | oai_tr):
            raise ValueError("Nierozłączne zbiory OAI")
        zapisz(ZRZUT_O2, pt, th, NAG, ROLE, Y[te], G[te], np.concatenate(test_pdf),
               docs, meta, X, np.flatnonzero(te), cechy, TEST_PARY)
    hit = (pt[:, NAG].sum(1) >= th) & np.isin(Y[te], NAG)
    lvl = float((np.array(NAG)[pt[hit][:, NAG].argmax(1)] == Y[te][hit]).mean()) if hit.any() else 0.0
    zal["C10_cele_O2_O3"] = {"ok": True, "O2_F1": round(f_t, 4), "O2_P": round(p_t, 4), "O2_R": round(r_t, 4), "prog": round(float(th), 3),
        "O2_F1_prog_0_5": round(f_a, 4), "O3_poziom_trafny": round(lvl, 4), "cel_O2": 0.90, "cel_O3": 0.85,
        "remedium": "" if f_t >= 0.9 else "O2 poniżej celu — audyt 10.12: pogrubienie (E1), definicja etykiet, poziomy z dokumentu"}
    print(f"cele: O2 nagłówki F1 {f_t:.4f} (P {p_t:.3f} R {r_t:.3f}, próg {th:.3f}; przy 0,5: {f_a:.4f}), O3 poziom trafny {lvl:.4f}", flush=True)
open(f"{O}/przesuniecia.txt", "w").write(",".join(repr(float(d)) for d in (delta if m1 >= m0 - 0.002 else np.zeros(len(ROLE)))) + "\n")
m.save_model(f"{O}/model.txt", num_iteration=m.best_iteration)
open(f"{O}/roles.txt", "w").write(",".join(ROLE) + "\n")
open(f"{O}/cechy.txt", "w").write(",".join(cechy) + "\n")
if POCHODNE:   # strażnik zgodności cech pochodnych: dokument, strona, 58 cech bazowych, 8 pochodnych (float32 dokładnie)
    with open(f"{O}/pochodne.tsv", "w") as pf:
        for di, (pa, F) in enumerate(PROBKA_P):
            Dd = pochodne(F, pa)
            for i in range(len(F)): pf.write(f"{di}\t{int(pa[i])}\t" + " ".join(repr(float(v)) for v in F[i][:NB0]) + "\t" + " ".join(repr(float(v)) for v in Dd[i]) + "\n")
# próbka do strażnika zgodności Python↔Kotlin (LineRoles.kt): cechy (float32 dokładnie), klasa i surowe wyniki Pythona
rsz = np.random.RandomState(3); ix = rsz.choice(np.where(te)[0], min(20000, int(te.sum())), replace=False)
raw = m.predict(X[ix], num_iteration=m.best_iteration, raw_score=True)
with open(f"{O}/zgodnosc.tsv", "w") as zf:
    for a, r in zip(ix, raw):
        zf.write(str(int(r.argmax())) + "\t" + " ".join(repr(float(v)) for v in r) + "\t" + " ".join("NaN" if np.isnan(v) else repr(float(v)) for v in X[a]) + "\n")   # Kotlin toDouble: „NaN”, nie „nan”
# usuwanie pagin/numerów: precyzja i pełność przy progach pewności (błąd = usunięty prawdziwy tekst)
pp = m.predict(X[te], num_iteration=m.best_iteration); yt = Y[te]
drop = [ROLE.index(r) for r in ("pagina", "numer") if r in ROLE]
progi = {}
for th in (0.0, 0.5, 0.7, 0.9):
    sel = np.isin(pp.argmax(1), drop) & (pp.max(1) >= th); tru = np.isin(yt, drop)
    progi[str(th)] = {"P": round(float((sel & tru).sum() / max(1, sel.sum())), 4), "R": round(float((sel & tru).sum() / max(1, tru.sum())), 4),
                      "usuniete_nie_pagina": int((sel & ~tru).sum()), "z_tego_tekst": int((sel & (yt == 0)).sum())}
zal["C6_usuwanie_pagin"] = {"ok": True, "progi": progi}
# C11 (27.12, KonwerterPDF #299): przy jakiej pewności można oddać modelowi listy i nagłówki. Dotąd aplikacja używa modelu tylko do pagin.
#    Dla każdego progu precyzja i pełność na wierszach testu oraz odsetek dokumentów, w których precyzja też wynosi co najmniej 0,95
#    (średnia po wierszach ukrywa pojedyncze książki, w których model się myli). „mylone” = z czym najczęściej przy progu 0,9.
CELE11 = {"lista": ["lista"], "naglowek": ["nag1", "nag2", "nag3"], "podpis": ["podpis"], "spis": ["spis"]}; c11 = {}
for nazwa, rs in CELE11.items():
    ci = [ROLE.index(r) for r in rs if r in role_used]
    if not ci: continue
    s11 = pp[:, ci].sum(1); t11 = np.isin(yt, ci); g11 = G[te]; c11[nazwa] = {}
    for th in (0.5, 0.7, 0.8, 0.9, 0.95, 0.98):
        z11 = s11 >= th; tp = int((z11 & t11).sum())
        dok = [float(t11[z11 & (g11 == d)].mean()) for d in np.unique(g11[z11]) if int((z11 & (g11 == d)).sum()) >= 10]
        c11[nazwa][str(th)] = {"P": round(tp / max(1, int(z11.sum())), 4), "R": round(tp / max(1, int(t11.sum())), 4), "wierszy": int(z11.sum()),
                               "dok": len(dok), "dok_P95": round(float(np.mean([x >= 0.95 for x in dok])), 3) if dok else None}
    zle = np.bincount(yt[(s11 >= 0.9) & ~t11], minlength=len(ROLE)); c11[nazwa]["mylone"] = {ROLE[i]: int(zle[i]) for i in zle.argsort()[::-1][:4] if zle[i]}
    print("cele: C11 " + nazwa + " " + "; ".join(f"{t}: P {v['P']:.3f} R {v['R']:.3f} dok {v['dok_P95']}" for t, v in c11[nazwa].items() if t != "mylone") + f"; mylone {c11[nazwa]['mylone']}", flush=True)
zal["C11_progi_rol"] = {"ok": True, "progi": c11}
# C7: odporność na marginesy skanu (F1 pagina+numer na teście przesuniętym wobec zwykłego)
def f1_pn(pred):
    out = {}
    for r in ("pagina", "numer"):
        if r not in ROLE: continue
        c = ROLE.index(r); tp = int(((pred == c) & (yt == c)).sum()); fp = int(((pred == c) & (yt != c)).sum()); fn_ = int(((pred != c) & (yt == c)).sum())
        out[r] = round(2 * tp / max(1, 2 * tp + fp + fn_), 4)
    return out
f_n = f1_pn(pp.argmax(1)); f_m = f1_pn(m.predict(XM, num_iteration=m.best_iteration).argmax(1))
spadek = round(100 * max(f_n[r] - f_m[r] for r in f_n), 2)
zal["C7_marginesy"] = {"ok": spadek <= 3, "F1_zwykle": f_n, "F1_margines": f_m, "spadek_maks_pkt": spadek,
                       "remedium": "cechy względem obszaru treści (POCHODNE=1, BEZ_ABS=1)" if spadek > 3 else ""}
bad = [k for k, v in zal.items() if not v["ok"]]
W = {"role": ROLE, "role_uzyte": role_used, "miary": per, "makro_F1": macro, "macierz": cm.tolist(), "zalozenia": zal,
     "waznosc": [[n, round(float(g), 1)] for n, g in imp], "wynik": "OK" if not bad else "ZŁAMANE: " + ", ".join(bad)}
json.dump(W, open(f"{O}/wyniki.json", "w"), ensure_ascii=False, indent=1)
print(f"\nstrażnik C: {W['wynik']}")
for k, v in zal.items(): print(f"  {k}: {'✅' if v['ok'] else '❌'} {json.dumps({a: b for a, b in v.items() if a != 'ok'}, ensure_ascii=False)[:250]}")
print("\nrola        P      R      F1     n")
for r in role_used: print(f"{r:10s} {per[r]['P']:.3f}  {per[r]['R']:.3f}  {per[r]['F1']:.3f}  {per[r]['n']}")
print("makro-F1", macro); print("macierz (wiersze = prawda):", role_used); [print(" ", r, list(c)) for r, c in zip(role_used, cm)]
print("ważność:", ", ".join(f"{n}" for n, _ in imp[:15]))
sys.exit(1 if bad else 0)
