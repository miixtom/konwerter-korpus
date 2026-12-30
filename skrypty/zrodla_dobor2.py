#!/usr/bin/env python3
"""Kandydaci współczesnych dokumentów „dobor” spoza Biblioteki Nauki (same metadane): zrodla_dobor2.py epmc|zenodo <wyj.jsonl>
epmc: Europe PMC, artykuły z licencją „cc by”, po jednym z czasopisma, lata 2006–2025. zenodo: książki Language Science Press, cc-by-4.0.
Potem czyste_zrodla.py sprawdz (licencja w pliku, W6, lista prywatna, język, sumy)."""
import collections, json, random, re, sys
from czyste_zrodla import get
co, wyj = sys.argv[1:]; R = random.Random(3012); K = []; bez = lambda t: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", t or "")).strip()
if co == "epmc":
    cz = collections.Counter()
    for rok in range(2006, 2026):
        r = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search", params=dict(query=f'LICENSE:"cc by" AND OPEN_ACCESS:Y AND HAS_PDF:Y AND LANG:eng AND PUB_YEAR:{rok}', resultType="core", format="json", pageSize=100))
        L = r.json()["resultList"]["result"] if r is not None else []; R.shuffle(L); n = 0
        for d in L:
            j = (d.get("journalInfo") or {}).get("journal", {}).get("title", "")
            if n >= 4 or not j or cz[j] or (d.get("license") or "").lower() != "cc by" or not d.get("pmcid") or not d.get("authorString"): continue
            cz[j] += 1; n += 1
            K.append(dict(id="EPMC-" + d["pmcid"], zrodlo="Europe PMC", rodzaj="artykuł", adres=f"https://europepmc.org/articles/{d['pmcid']}?pdf=render", licencja="cc by", autor=d["authorString"][:400], tytul=bez(d["title"])[:300], jezyk="en", rok=rok, tom=j[:120]))
        print(rok, len(L), n)
else:
    for s in range(1, 5):
        r = get("https://zenodo.org/api/records", params=dict(communities="langscipress", type="publication", subtype="book", size=25, page=s, sort="newest"))
        for d in (r.json()["hits"]["hits"] if r is not None else []):
            m = d["metadata"]; F = [f for f in d.get("files", []) if f["key"].lower().endswith(".pdf")]
            if (m.get("license") or {}).get("id") != "cc-by-4.0" or len(F) != 1 or F[0]["size"] > 40e6 or m.get("language", "eng") != "eng": continue
            K.append(dict(id=f"ZENODO-{d['id']}", zrodlo="Zenodo", rodzaj="książka", adres=f"https://zenodo.org/api/records/{d['id']}/files/{F[0]['key']}/content", licencja="https://creativecommons.org/licenses/by/4.0/",
                          autor="; ".join(a["name"] for a in m["creators"])[:400], tytul=bez(m["title"])[:300], jezyk="en", rok=int(m["publication_date"][:4]), wydawca="Language Science Press"))
        print("strona", s, "kandydatów", len(K))
R.shuffle(K); ty = set()
with open(wyj, "w", encoding="utf-8") as h:
    for d in K:
        if d["tytul"] not in ty: ty.add(d["tytul"]); h.write(json.dumps(d, ensure_ascii=False) + "\n")
print("kandydatów:", len(ty))
