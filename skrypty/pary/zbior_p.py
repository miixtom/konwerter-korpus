#!/usr/bin/env python3
"""G2b: pary PDF + EPUB jednego zadania CI (shard) z listy kandydatów zbierz.py → <OUT>/docs/<ID>/{<ID>.pdf,<ID>.epub,meta.json}
(ten sam układ co zbior_b.py — etap_b.sh działa bez zmian, wzorzec bierze z EPUB, gdy jest <ID>.epub).
  KANDYDACI=kandydaci.jsonl ROLA=trening|ocena SHARD=s NSHARD=n BUDZET=<stron> UDZIAL_PL=0.5 ZEBRANE=zebrane.txt OUT=p python3 zbior_p.py
Warunki pary (odrzuty liczone w plan.json): PDF z warstwą tekstu (próbka stron, ≥ 300 znaków na stronę w ≥ 2/3 próbki —
skan bez tekstu nie da geometrii wierszy), EPUB = ZIP z OPF, stron MINSTR..MAXSTR, plik ≤ MAXMB. Kolejność: najpierw polskie
do udziału UDZIAL_PL budżetu stron, potem reszta (stała kolejność md5 — ponowienie przebiegu bierze te same pary)."""
import os, sys, io, json, time, hashlib, zipfile, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbierz import get, log
import pdfplumber

E = os.environ
SH, NSH = int(E.get("SHARD", "0")), int(E.get("NSHARD", "1")); OUT = E.get("OUT", "p")
BUDZET = int(E.get("BUDZET", "800")); UPL = float(E.get("UDZIAL_PL", "0.5")); ROLA = E.get("ROLA", "trening")
MINSTR, MAXSTR, MAXMB = int(E.get("MINSTR", "8")), int(E.get("MAXSTR", "400")), float(E.get("MAXMB", "80"))
T_END = time.time() + 60 * float(E.get("CZAS", "50"))
zf = E.get("ZEBRANE"); ZEBRANE = set(l.strip() for l in open(zf) if l.strip()) if zf and os.path.exists(zf) else set()
MAXN = int(E.get("MAXN", "100000"))


def shard_of(ID): return int(hashlib.md5(("p" + ID).encode()).hexdigest(), 16) % NSH


def tekst_pdf(content):
    """(stron, czy warstwa tekstu) z próbki ≤ 6 stron; None — plik nieczytelny."""
    try:
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            n = len(pdf.pages)
            if n == 0: return None
            idx = sorted({min(n - 1, int(n * f)) for f in (0.2, 0.35, 0.5, 0.65, 0.8, 0.9)})
            ok = sum(len(pdf.pages[i].chars) >= 300 for i in idx)
            return n, ok * 3 >= 2 * len(idx)
    except Exception:
        return None


def epub_ok(content):
    try:
        z = zipfile.ZipFile(io.BytesIO(content))
        return any(n.endswith(".opf") for n in z.namelist())
    except Exception:
        return False


MAXZNAKI = int(E.get("MAXZNAKI", "650000"))   # ≈ 300–400 str. A5 — dłuższe książki pomijane przed składem
def zloz(k, used, odrz):
    """Para ze źródła z samym EPUB (Standard Ebooks): EPUB ze strony książki → PDF składany renderuj.py (ziarno = md5 ID)."""
    import re
    from renderuj import renderuj
    url = k["epub"]
    if not url.endswith(".epub"):
        s = get(url, host_gap=2.0)
        if s is None: odrz["strona książki nie pobrana"] += 1; return 0
        linki = re.findall(r'href="([^"]+?\.epub)(?:\?[^"]*)?"', s.text)
        linki = [l for l in linki if "kepub" not in l] 
        if not linki: odrz["brak linku EPUB"] += 1; return 0
        l = next((l for l in linki if "advanced" not in l), linki[0])
        url = l if l.startswith("http") else "https://standardebooks.org" + l
    e = get(url, host_gap=2.0)
    if e is None or not epub_ok(e.content): odrz["epub nie pobrano/uszkodzony"] += 1; return 0
    try:
        z = zipfile.ZipFile(io.BytesIO(e.content))
        znaki = sum(z.getinfo(n).file_size for n in z.namelist() if n.endswith((".xhtml", ".html")))
    except Exception: odrz["epub nieczytelny"] += 1; return 0
    if znaki > MAXZNAKI * 1.6: odrz["epub za długi"] += 1; return 0
    ID = k["id"]; d = f"{OUT}/docs/{ID}"; os.makedirs(d, exist_ok=True)
    ziarno = int(hashlib.md5(ID.encode()).hexdigest()[:8], 16)
    try: p = renderuj(e.content, f"{d}/{ID}.pdf", ziarno, k.get("tytul", ""))
    except Exception as ex:
        odrz[f"skład: {type(ex).__name__}"] += 1; import shutil; shutil.rmtree(d, ignore_errors=True); return 0
    stron = p["stron"]
    if not MINSTR <= stron <= MAXSTR or sum(used.values()) + stron > BUDZET * 1.1:
        odrz["stron poza zakresem/budżet"] += 1; import shutil; shutil.rmtree(d, ignore_errors=True); return 0
    open(f"{d}/{ID}.epub", "wb").write(e.content)
    meta = dict(id=ID, oai=ID, rodzaj="para", zrodlo=k["zrodlo"], jezyk=k["jezyk"], licencja=k["licencja"], stron=stron,
                tytul=k["tytul"], pdf="skład WeasyPrint z EPUB", epub=url, rola=ROLA, profil="pary", sklad=p)
    json.dump(meta, open(f"{d}/meta.json", "w"), ensure_ascii=False)
    log(f"{ID} [{k['zrodlo']} {k['jezyk']} {k['licencja']}, skład {p['format']} {p['kroj']} {p['stopien']} pt] {stron} str.")
    return stron


def main():
    K = [json.loads(l) for l in open(E["KANDYDACI"]) if l.strip()]
    K = [k for k in K if k["rola"] == ROLA and shard_of(k["id"]) == SH and k["id"] not in ZEBRANE]
    K.sort(key=lambda k: hashlib.md5(k["id"].encode()).hexdigest())
    pl = [k for k in K if k["jezyk"] == "pl"]; inne = [k for k in K if k["jezyk"] != "pl"]
    log(f"shard {SH}/{NSH}, rola {ROLA}: kandydatów {len(K)} (pl {len(pl)}), budżet {BUDZET} str., udział pl {UPL}")
    used = {"pl": 0, "inne": 0}; odrz = collections.Counter(); n = 0
    os.makedirs(f"{OUT}/docs", exist_ok=True)
    for grupa, lista, cel in (("pl", pl, BUDZET * UPL), ("inne", inne, BUDZET), ("pl", pl, BUDZET)):
        for k in lista:
            if time.time() > T_END or n >= MAXN: break
            if sum(used.values()) >= BUDZET or used[grupa] >= cel: break
            if os.path.exists(f"{OUT}/docs/{k['id']}/meta.json"): continue
            if k["pdf"].startswith("render:"):
                r = zloz(k, used, odrz)
                if r: n += 1; used[grupa] += r
                continue
            p = get(k["pdf"], host_gap=1.0)
            if p is None or not p.content.startswith(b"%PDF"): odrz["pdf nie pobrano"] += 1; continue
            if len(p.content) > MAXMB * 1e6: odrz["pdf za duży"] += 1; continue
            t = tekst_pdf(p.content)
            if t is None: odrz["pdf nieczytelny"] += 1; continue
            stron, warstwa = t
            if not warstwa: odrz["pdf bez warstwy tekstu"] += 1; continue
            if not MINSTR <= stron <= MAXSTR: odrz["stron poza zakresem"] += 1; continue
            if sum(used.values()) + stron > BUDZET * 1.1: odrz["ponad budżet"] += 1; continue
            e = get(k["epub"], host_gap=1.0)
            if e is None or not epub_ok(e.content): odrz["epub nie pobrano/uszkodzony"] += 1; continue
            ID = k["id"]; d = f"{OUT}/docs/{ID}"; os.makedirs(d, exist_ok=True)
            open(f"{d}/{ID}.pdf", "wb").write(p.content); open(f"{d}/{ID}.epub", "wb").write(e.content)
            meta = dict(id=ID, oai=ID, rodzaj="para", zrodlo=k["zrodlo"], jezyk=k["jezyk"], licencja=k["licencja"], stron=stron,
                        tytul=k["tytul"], pdf=k["pdf"], epub=k["epub"], rola=ROLA,
                        profil="pary")   # trenuj_c.py: dokument z profilem tylko w treningu — test C zostaje typowy (BN), porównywalny

            json.dump(meta, open(f"{d}/meta.json", "w"), ensure_ascii=False)
            used[grupa] += stron; n += 1
            log(f"{n}. {ID} [{k['zrodlo']} {k['jezyk']} {k['licencja']}] {stron} str.")
    plan = dict(shard=SH, rola=ROLA, par=n, stron=used, budzet=BUDZET, odrzuty=dict(odrz))
    json.dump(plan, open(f"{OUT}/plan.json", "w"), ensure_ascii=False)
    log("plan:", json.dumps(plan, ensure_ascii=False))


if __name__ == "__main__":
    main()
