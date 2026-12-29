#!/usr/bin/env python3
"""Czyta ROZSZYFROWANE archiwum (tar ze standardowego wejścia) i zapisuje same liczby i identyfikatory, bez treści.
  … | python3 licencje_archiwa.py <nazwa archiwum> <wynik.json>
linie_*/stare_linie_*: dokument → [linie trening, linie test];  tabele_*, dane-bn*: dokument → liczba tabel;
test_*: dokument → [identyfikator w źródle, licencja, język] z meta.json (tylko dokumenty kontrolne, ok. 10%);
b_r*.dane.tar: dokument → liczba wierszy."""
import collections, gzip, json, os, re, sys, tarfile

nazwa, wyj = sys.argv[1:3]
linie = collections.defaultdict(lambda: [0, 0]); tabele = collections.Counter(); meta = {}; wiersze = collections.Counter(); inne = collections.Counter()
with tarfile.open(fileobj=sys.stdin.buffer, mode="r|*") as t:
    for m in t:
        if not m.isfile(): continue
        n = m.name; b = os.path.basename(n)
        if n.endswith(".gt.txt") and "linie" in n:
            linie[re.sub(r"_\d+_\d+\.gt\.txt$", "", b)]["/test/" in n] += 1
        elif b == "meta.json":
            j = json.load(t.extractfile(m)); meta[j.get("id") or os.path.basename(os.path.dirname(n))] = [j.get("oai") or j.get("indeks") or "", j.get("licencja"), j.get("jezyk")]
        elif n.endswith(".jsonl.gz"):
            for l in gzip.open(t.extractfile(m), "rt"):
                k = re.search(r'"k": ?"([^"]+)"', l); wiersze[k[1] if k else "?"] += 1
        elif n.endswith(".json") and not n.endswith(("raport.json", "strony.json")):
            tabele["SYNT" if "/synt/" in n or b.startswith("synt_") else re.sub(r"[_-]s\d+[_-]t\d+\.json$", "", b)] += 1
        else: inne[os.path.splitext(b)[1]] += 1
json.dump(dict(archiwum=nazwa, linie=linie, tabele=tabele, meta=meta, wiersze=wiersze, inne=inne), open(wyj, "w"), ensure_ascii=False)
print(nazwa, "| dok. z liniami", len(linie), "linie", sum(a for a, _ in linie.values()), sum(b for _, b in linie.values()),
      "| tabel", sum(tabele.values()), "| meta", len(meta), "| wierszy", sum(wiersze.values()))
