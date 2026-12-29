#!/usr/bin/env python3
"""Etap B planu struktury: CAŁE książki i artykuły z Biblioteki Nauki (otwarty dostęp) do treningu klasyfikatora ról
wierszy. Rozłączne z zestawem OCENY: pomija identyfikatory OAI z dane/ocena_bn.txt i wydawców tych książek
(dc:publisher z GetRecord). Wybór: PDF z warstwą tekstu (≥ 60% próbnych stron z ≥ 400 znakami), książki 30–MAXK stron,
artykuły 4–MAXA stron, ≤ 3 pozycje tego samego wydawcy/czasopisma na przebieg, kolejność deterministyczna (SHARD/NSHARD).
  OUT=b SHARD=0 NSHARD=20 NK=6 NA=20 python3 zbior_b.py  →  b/docs/<ID>/<ID>.pdf + meta.json"""
from collections import Counter
import os, sys, re, io, html, json, random, hashlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CZAS", "60")
import k5_pobierz as K
import cechy_b, licencje, rozlacznosc
import pypdf

OUT = os.environ.get("OUT", "b"); NK = int(os.environ.get("NK", "6")); NA = int(os.environ.get("NA", "20"))
MAXK = int(os.environ.get("MAXK", "260")); MAXA = int(os.environ.get("MAXA", "60"))
BUDZET = int(os.environ.get("BUDZET", "1000"))   # stron na przebieg: tyle harness zdąży CAŁYCH (runda 1: ≈ 14 s/str.)
BUDZET_A = int(os.environ.get("BUDZET_A", "250"))  # z tego dla artykułów (pobierane NAJPIERW — runda 1: książki zjadły
                                                  # czas pobierania i budżet, artykułów 0/30 w każdym przebiegu)
SHARD = int(os.environ.get("SHARD", "0")); NSH = int(os.environ.get("NSHARD", "20")); RUNDA = os.environ.get("RUNDA", "1")
HERE = os.path.dirname(os.path.abspath(__file__))
EVAL = set(l.split()[0] for l in open(os.path.join(HERE, "..", "dane", "ocena_bn.txt")) if l.strip())
# 07.12: pula zestawu akceptacyjnego (pula.py → dane/pula_bn.txt) też poza treningiem — mierzymy na niewidzianych
_pf = os.path.join(HERE, "..", "dane", "pula_bn.txt")
PULA = set(l.split()[0] for l in open(_pf) if l.strip()) if os.path.exists(_pf) else set()   # bez wykluczania wydawców
WYKL = EVAL | PULA


def publisher(oai, kind="books"):
    r = K.get(f"https://bibliotekanauki.pl/api/oai/{kind}", params={"verb": "GetRecord", "identifier": oai, "metadataPrefix": "oai_dc"})
    m = re.search(r"<dc:publisher[^>]*>([^<]+)</dc:publisher>", r.text) if r is not None else None
    return m.group(1).strip().lower() if m else ""


def autor_zrodla(oai, kind="books"):
    """Autorzy z rekordu źródła: wpisy kolejki sprzed 29.12 nie mają pola autor, a CC BY bez autora odpada."""
    r = K.get(f"https://bibliotekanauki.pl/api/oai/{kind}", params={"verb": "GetRecord", "identifier": oai, "metadataPrefix": "oai_dc"})
    a = re.findall(r"<dc:creator[^>]*>([^<]+)</dc:creator>", r.text) if r is not None else []
    return "; ".join(x for x in (html.unescape(y).strip() for y in a) if x)


ODRZ = {}


def main():
    os.makedirs(f"{OUT}/docs", exist_ok=True)
    K.SHARD, K.NSH = SHARD, NSH
    K.SKIP = EVAL | PULA
    # 07.12: dokumenty z poprzednich rund (kolejka_b.py → zebrane.txt) pomijane już przy przeglądaniu OAI, więc okno
    # kandydatów sięga dalej zamiast wybierać te same książki (r15: 94% powtórek); kolejka idzie osobno, niżej
    zf = os.environ.get("ZEBRANE")
    ZEBRANE = set(l.strip() for l in open(zf) if l.strip()) if zf and os.path.exists(zf) else set()
    K.SKIP |= ZEBRANE; K.log("pomijam zebrane wcześniej:", len(ZEBRANE))
    ev_pub = {p for p in (publisher(o) for o in sorted(EVAL)) if p}
    K.log("wydawcy zestawu oceny:", len(ev_pub))
    used = 0; done_ids = set()
    rej = licencje.Rejestr(f"{OUT}/zrodla.jsonl"); ocena = rozlacznosc.ocena()
    def save(kind, content, n, lang, meta):
        nonlocal used
        kol = rozlacznosc.kolizja(dict(id=meta["oai"], adres=meta["zrodlo"], tytul=meta.get("tytul"), **licencje.sumy(content)), ocena)
        if kol: K.log("odrzucony (W6, zestaw oceny):", meta["oai"], kol); return False
        if not rej.dodaj(meta["zrodlo"], meta.get("licencja"), meta.get("autor"), meta.get("tytul"), content, id=meta["oai"], dok=meta["id"]):
            K.log("odrzucony (licencja):", meta["oai"], dict(rej.odrzucone)); return False
        meta.update(licencje.sumy(content))
        ID = meta["id"]; os.makedirs(f"{OUT}/docs/{ID}", exist_ok=True)
        open(f"{OUT}/docs/{ID}/{ID}.pdf", "wb").write(content)
        json.dump(meta, open(f"{OUT}/docs/{ID}/meta.json", "w"), ensure_ascii=False); used += n; done_ids.add(meta["oai"]); return True
    # 1) kolejka: dokumenty niedokończone w poprzednich rundach (raporty strażnika) — najpierw, w całości
    kq = os.environ.get("KOLEJKA")
    if kq and os.path.exists(kq):
        for i, ln in enumerate(open(kq)):
            q = json.loads(ln)
            if q.get("shard") != SHARD or q.get("rodzaj") == "doclaynet" or q["oai"] in WYKL or used + q["stron"] > BUDZET: continue
            r = K.get(q["zrodlo"])
            if r is None or not r.content.startswith(b"%PDF"): K.log("kolejka: nie pobrano", q["oai"]); continue
            m = dict(q); m["z_kolejki"] = True
            if not (m.get("autor") or "").strip(): m["autor"] = autor_zrodla(q["oai"], q["rodzaj"])
            m["id"] = f"T{RUNDA}{SHARD:02d}0q{i:02d}_{q.get('jezyk', 'pl')}"   # „0q” — harness bierze je pierwsze
            if save(q["rodzaj"], r.content, q["stron"], q.get("jezyk", "pl"), m): K.log("kolejka:", m["id"], q["stron"], "str.")
    # kolejka ma pierwszeństwo; cele nowych dokumentów maleją proporcjonalnie do zajętego budżetu (zapis w plan.json —
    # strażnik Z3 rozlicza wobec celu po kolejce, a nie po cichu)
    wolne = max(0.0, 1 - used / BUDZET); na_cel, nk_cel = round(NA * wolne), round(NK * wolne)
    json.dump({"NK": NK, "NA": NA, "nk_cel": nk_cel, "na_cel": na_cel, "kolejka_stron": used, "budzet": BUDZET}, open(f"{OUT}/plan.json", "w"))
    for kind, n_want, lo, hi, cap in (("articles", na_cel, 4, MAXA, min(BUDZET, used + BUDZET_A * wolne)), ("books", nk_cel, 30, MAXK, BUDZET)):
        # własne okno zbierania na rodzaj (runda 3: kolejka + artykuły zjadły wspólne okno → książek 0 w 18/20 przebiegów)
        K.T_END = time.time() + min(1800, 24 * int(os.environ.get("CZAS", "60"))) + int(os.environ.get("OKNO", "900"))
        cands = K.harvest(kind, n_want * 15, ev_pub if kind == "books" else frozenset()) if n_want > 0 else []
        odrz = Counter()   # 09.12: powody odrzucenia kandydatów → plan.json → strażnik Z3 (r19: 0 książek bez śladu dlaczego)
        cands.sort(key=lambda c: hashlib.md5((RUNDA + c["id"]).encode()).hexdigest())
        per_src = {}; made = 0; pula_k = []
        # 09.12 wybór ukierunkowany (plan D; idea active learning/OLALA): najpierw do NADMIAR × cel kandydatów spełniających
        # warunki (strony, tekst, budżet pojedynczo), potem zapis wg profilu (cechy_b: role słabe w modelu — CELE w b.conf),
        # do budżetu stron. NADMIAR=1 = stary wybór (kolejność losowa)
        nadmiar = float(os.environ.get("NADMIAR", "1"))
        for c in cands:
            if len(pula_k) >= max(n_want, round(n_want * nadmiar)): break
            if time.time() > K.T_END: odrz["limit_czasu"] += 1; break
            if c["id"] in WYKL or c["id"] in done_ids: odrz["wykluczony_lub_zebrany"] += 1; continue
            pub = (c.get("pub") or publisher(c["id"], kind)) if kind == "books" else (c["src"] or "").lower()
            if kind == "books" and pub and pub in ev_pub: odrz["wydawca_oceny"] += 1; continue
            s = pub or c["src"] or c["id"]
            if per_src.get(s, 0) >= 3: odrz["limit_3_na_zrodlo"] += 1; continue
            url = next((u for u in c["urls"] if ".pdf" in u.lower()), c["urls"][0])
            r = K.get(url)
            if r is None or not r.content.startswith(b"%PDF"): odrz["pdf_niepobrany" if r is None else "nie_pdf"] += 1; continue
            if len(r.content) > 80_000_000: odrz["pdf_ponad_80MB"] += 1; continue
            try:
                d = pypdf.PdfReader(io.BytesIO(r.content)); n = len(d.pages)
            except Exception: odrz["pdf_uszkodzony"] += 1; continue
            if not lo <= n <= hi: odrz[f"stron_poza_{lo}-{hi}"] += 1; continue
            if used + n > cap: odrz["budzet_stron"] += 1; continue   # nie zaczynać, czego nie skończymy
            probe = sorted(random.Random(n).sample(range(n), min(10, n)))
            try: chars = [len((d.pages[i].extract_text() or "").strip()) for i in probe]
            except Exception: odrz["tekst_blad"] += 1; continue
            if sum(x >= 400 for x in chars) < 0.6 * len(probe): odrz["bez_warstwy_tekstu"] += 1; continue
            t = " ".join((d.pages[i].extract_text() or "") for i in probe[:6]).lower()
            lang = "pl" if len(re.findall(r"[ąęłńśźżó]", t)) > 0.008 * max(1, len(t)) else "en"
            per_src[s] = per_src.get(s, 0) + 1
            pr = None
            if nadmiar > 1:
                try: pr = cechy_b.profil(r.content)
                except Exception: pr = None
            pula_k.append((cechy_b.wynik(pr) if pr else 0.0, len(pula_k), c, r.content, n, lang, url, pub, pr))
        # zapis: najwyższy wynik profilu najpierw (przy NADMIAR=1 kolejność pobrania), do celu i budżetu stron
        for sc, _, c, content, n, lang, url, pub, pr in sorted(pula_k, key=lambda x: (-x[0], x[1])):
            if made >= n_want: break
            if used + n > cap: continue
            ID = f"T{RUNDA}{SHARD:02d}{kind[0]}{made + 1:02d}_{lang}"
            if not save(kind, content, n, lang, dict(id=ID, rodzaj=kind, jezyk=lang, stron=n, tytul=c["title"], licencja=c["lic"], autor="; ".join(c["aut"]), oai=c["id"], zrodlo=url,
                                              wydawca=pub or c["src"], shard=SHARD, profil=pr, wynik_profilu=sc)): continue
            made += 1
            K.log(made, ID, n, "str.", f"profil {sc}", c["title"][:60])
        if nadmiar > 1: K.log(kind, "kandydatów z profilem:", len(pula_k), "wyniki:", sorted(round(x[0], 2) for x in pula_k)[::-1][:20])
        K.log(kind, "gotowe:", made, "| stron w przebiegu:", used, "/", BUDZET, "| kandydatów:", len(cands), "| odrzuty:", dict(odrz))
        ODRZ[kind] = dict(odrz, kandydatow=len(cands))
        if made < n_want: K.log(f"UWAGA {kind}: {made}/{n_want} — strażnik (Z3) wykaże brak")
    # 08.12: skąd zaczęło się pobieranie (losowe miejsce listy OAI czy początek) — strażnik Z3 rozróżnia wyczerpane źródło
    pl = json.load(open(f"{OUT}/plan.json")); pl["oai"] = K.HARVEST_INFO; pl["odrzuty"] = ODRZ; json.dump(pl, open(f"{OUT}/plan.json", "w"))


if __name__ == "__main__":
    main()
