#!/usr/bin/env python3
"""Książki do raportu: python3 raport_pobierz.py <zestaw.tsv> <katalog> <część> <ile części> [ID,ID…]
Adres PDF z rekordu OAI Biblioteki Nauki, zgodność pliku z sumą SHA-256 w zestawie. Książka bez zgodnego pliku nie jest liczona
(raport pokaże ją jako brak). Zestaw zawiera wyłącznie książki robocze (dev); zamrożonego testu tu nie ma."""
import csv, hashlib, os, re, sys, time, urllib.parse
import xml.etree.ElementTree as ET
import requests

S = requests.Session(); S.headers["User-Agent"] = "konwerter-korpus/1.0 (open access quality test)"
OAI = "https://bibliotekanauki.pl/api/oai/books"


def pobierz(url, **kw):
    for a in range(5):
        try:
            r = S.get(url, timeout=120, **kw)
            if r.status_code == 200: return r
        except requests.RequestException: pass
        time.sleep(8 * (a + 1))
    return None


def adresy(oai):
    r = pobierz(OAI, params={"verb": "GetRecord", "metadataPrefix": "oai_openaire", "identifier": oai})
    if r is None: return []
    v = [x.strip() for e in ET.fromstring(r.content).iter() for x in [e.text or "", *e.attrib.values()]]
    v = [x for x in v if x.startswith("http") and (".pdf" in x.lower() or "/files/" in x or "download" in x.lower())]
    return sorted(dict.fromkeys(v), key=lambda u: ".pdf" not in u.lower())


def main():
    zestaw, kat, cz, ile = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); tylko = set(filter(None, (sys.argv[5] if len(sys.argv) > 5 else "").split(",")))
    w = [r for r in csv.DictReader(open(zestaw, encoding="utf-8"), delimiter="\t") if not tylko or r["id"] in tylko]
    if tylko - {r["id"] for r in w}: sys.exit("BŁĄD: książka spoza zestawu roboczego: " + ", ".join(sorted(tylko - {r["id"] for r in w})))
    w.sort(key=lambda r: -int(r["stron"]))      # najdłuższe rozłożone po równo między części
    for r in w[cz::ile]:
        ok = False
        for u in adresy(r["oai"]):
            p = pobierz(u)
            if p is not None and hashlib.sha256(p.content).hexdigest() == r["sha256"]:
                os.makedirs(f"{kat}/{r['id']}", exist_ok=True); open(f"{kat}/{r['id']}/{r['id']}.pdf", "wb").write(p.content); ok = True; break
        print(r["id"], "ok" if ok else "BRAK zgodnego pliku", flush=True)


if __name__ == "__main__": main()
