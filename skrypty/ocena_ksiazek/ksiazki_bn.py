#!/usr/bin/env python3
"""Zestaw OCENY struktury: CAŁE książki z Biblioteki Nauki (otwarty dostęp, OAI-PMH; harvest z k5_pobierz.py).
Nigdy do treningu (etap B bierze innych wydawców — lista w meta.json, pole „wydawca”).
Wybór: PDF z warstwą tekstu (≥ 60% stron z ≥ 600 znakami), 40–MAXSTR stron, ≤ 2 książki tego samego wydawcy,
kolejność deterministyczna dla danego SHARD/NSHARD (ten sam zestaw przy każdej ocenie).
  OUT=bn SHARD=0 NSHARD=8 N=10 python3 ksiazki_bn.py   →  bn/docs/<ID>/<ID>.pdf + meta.json"""
import os, sys, re, json, random, hashlib, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CZAS", "60")
import k5_pobierz as K
import pypdf

OUT = os.environ.get("OUT", "bn"); N = int(os.environ.get("N", "10")); MAXS = int(os.environ.get("MAXSTR", "220"))
SHARD = int(os.environ.get("SHARD", "0")); NSH = int(os.environ.get("NSHARD", "8"))


def main():
    os.makedirs(f"{OUT}/docs", exist_ok=True)
    K.SHARD, K.NSH = SHARD, NSH
    cands = K.harvest("books", N * 12)
    cands.sort(key=lambda c: hashlib.md5(c["id"].encode()).hexdigest())
    per_src = {}; made = 0
    for c in cands:
        if made >= N: break
        s = c["src"] or c["id"]
        if per_src.get(s, 0) >= 2: continue
        url = next((u for u in c["urls"] if ".pdf" in u.lower()), c["urls"][0])
        r = K.get(url)
        if r is None or not r.content.startswith(b"%PDF") or len(r.content) > 80_000_000: continue
        try:
            d = pypdf.PdfReader(io.BytesIO(r.content)); n = len(d.pages)
        except Exception: continue
        if not 40 <= n <= MAXS: K.log("pomijam (stron)", n, c["title"][:50]); continue
        probe = sorted(random.Random(n).sample(range(n), min(12, n)))
        try: chars = [len((d.pages[i].extract_text() or "").strip()) for i in probe]
        except Exception: continue
        if sum(x >= 600 for x in chars) < 0.6 * len(probe): K.log("pomijam (mało tekstu)", c["title"][:50]); continue
        t = " ".join((d.pages[i].extract_text() or "") for i in probe[:6]).lower()
        lang = "pl" if len(re.findall(r"[ąęłńśźżó]", t)) > 0.008 * max(1, len(t)) else "en"
        per_src[s] = per_src.get(s, 0) + 1; made += 1
        ID = f"B{SHARD}{made:02d}_{lang}"
        os.makedirs(f"{OUT}/docs/{ID}", exist_ok=True)
        open(f"{OUT}/docs/{ID}/{ID}.pdf", "wb").write(r.content)
        json.dump(dict(id=ID, jezyk=lang, stron=n, tytul=c["title"], licencja=c["lic"], oai=c["id"], zrodlo=url, wydawca=c["src"]),
                  open(f"{OUT}/docs/{ID}/meta.json", "w"), ensure_ascii=False)
        K.log(made, ID, n, "str.", c["title"][:70])
    K.log("gotowe książek:", made)


if __name__ == "__main__":
    main()
