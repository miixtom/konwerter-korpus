#!/usr/bin/env python3
"""Profil dokumentu do wyboru ukierunkowanego (etap B, plan D 08.12): ile w nim ról, których model się słabo uczy.
Idea przejęta z active learning (OLALA, rejestr ZNANE-ROZWIAZANIA.md): dane tam, gdzie model słaby — tu przed pobraniem
całości do harnessu, z samej warstwy tekstu PDF (tanio, ~1–3 s/dokument).
  profil(content) → {poziomy, spis, lista, dwie_kolumny, tabele, wzory, ilustracje, ...} (wartości 0..1) albo None
  wynik(profil, cele) → liczba; cele z b.conf CELE="nag3=3,spis=2,lista=2,dwie_kolumny=1,tabele=1,wzory=1,ilustracje=1"
    nag3 ← poziomy (≥ 3 stopnie pisma nagłówków w krótkich wierszach), spis ← strona spisu treści, lista ← udział wierszy
    z punktorem/numerem; pozostałe — cechy pula.py (udział stron próbki).
Uruchomienie testowe: python3 cechy_b.py plik.pdf"""
import io, os, re, sys, random
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdfplumber
import pula

LISTA = re.compile(r"^\s*([•▪◦●■□–—\-*·]|\(?[0-9]{1,2}[.)]|\(?[a-z][.)])\s+\S")
SPIS = re.compile(r"(\.{3,}|…|\s{3,})\s*\d{1,4}\s*$")
DOMYSLNE = "nag3=3,spis=2,lista=2,dwie_kolumny=1,tabele=1,wzory=1,ilustracje=1"


def profil(content, max_stron=10):
    base = pula.cechy(content)
    if not base: return None
    try: pdf = pdfplumber.open(io.BytesIO(content))
    except Exception: return None
    rozm, linie, lis, spis = Counter(), 0, 0, 0
    with pdf:
        n = len(pdf.pages)
        # spis zwykle na początku — pierwsze 6 stron zawsze, reszta losowo
        idx = sorted(set(range(min(6, n))) | set(random.Random(n + 1).sample(range(n), min(max_stron, n))))
        nag = Counter()
        for i in idx:
            try:
                ws = pdf.pages[i].extract_words(extra_attrs=["size"], keep_blank_chars=False)
            except Exception:
                continue
            rows = {}
            for w in ws: rows.setdefault(round(w["top"] / 3), []).append(w)
            ss = 0
            for r in rows.values():
                t = " ".join(w["text"] for w in sorted(r, key=lambda w: w["x0"])); sz = round(max(w["size"] for w in r), 1)
                rozm[sz] += len(t); linie += 1; lis += bool(LISTA.match(t))
                if SPIS.search(t) and len(t) > 8: ss += 1
                if len(t) <= 80: nag[sz] += 1
            spis += ss >= 5
    if not rozm: return None
    body = rozm.most_common(1)[0][0]
    poziomy = sorted({s for s, c in nag.items() if s >= body * 1.08 and c >= 2})   # stopnie pisma krótkich wierszy
    p = {k: base.get(k, 0) for k in ("dwie_kolumny", "tabele", "ilustracje")}
    p["wzory"] = 1.0 if base.get("kroje_mat") else min(1.0, base.get("wzory", 0) / 0.01)   # udział znaków matematycznych
    p.update(poziomy=len(poziomy), nag3=min(1.0, max(0, len(poziomy) - 1) / 3), spis=1.0 if spis else 0.0,
             lista=min(1.0, 5 * lis / max(1, linie)), stron=base.get("stron", 0))
    return p


def cele(s=None):
    out = {}
    for kv in (s or os.environ.get("CELE") or DOMYSLNE).split(","):
        if "=" in kv: k, v = kv.split("="); out[k.strip()] = float(v)
    return out


def wynik(p, c=None):
    c = c or cele()
    return round(sum(w * float(p.get(k, 0) or 0) for k, w in c.items()), 3) if p else 0.0


if __name__ == "__main__":
    pr = profil(open(sys.argv[1], "rb").read()); print(pr, wynik(pr))
