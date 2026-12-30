#!/usr/bin/env python3
"""Kandydaci współczesnych dokumentów „dobor” spoza Biblioteki Nauki (same metadane): zrodla_dobor2.py plos|zenart|zenodo <wyj.jsonl>
plos: artykuły PLOS, lata 2006–2025, do dwóch na rok. zenart: artykuły z Zenodo, cc-by-4.0, po jednym z czasopisma. zenodo: książki Language Science Press, cc-by-4.0.
Potem czyste_zrodla.py sprawdz (licencja w pliku, W6, lista prywatna, język, sumy)."""
import collections, json, random, re, sys
from czyste_zrodla import get
co, wyj = sys.argv[1:]; R = random.Random(3012); K = []; bez = lambda t: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", t or "")).strip()
if co == "plos":
    P = {"PLoS ONE": "plosone", "PLOS ONE": "plosone", "PLoS Biology": "plosbiology", "PLOS Biology": "plosbiology", "PLoS Medicine": "plosmedicine", "PLOS Medicine": "plosmedicine", "PLoS Computational Biology": "ploscompbiol", "PLOS Computational Biology": "ploscompbiol",
         "PLoS Genetics": "plosgenetics", "PLOS Genetics": "plosgenetics", "PLoS Pathogens": "plospathogens", "PLOS Pathogens": "plospathogens", "PLoS Neglected Tropical Diseases": "plosntds", "PLOS Neglected Tropical Diseases": "plosntds"}
    for rok in range(2006, 2026):
        r = get("https://api.plos.org/search", params=dict(q="*:*", fq=f'doc_type:full AND article_type:"Research Article" AND publication_date:[{rok}-01-01T00:00:00Z TO {rok}-12-31T23:59:59Z]', fl="id,title_display,author_display,journal", rows=60, start=R.randrange(300), wt="json"))
        L = r.json()["response"]["docs"] if r is not None else []; R.shuffle(L); ma = set()
        for d in L:
            c = P.get(d.get("journal"))
            if not c or c in ma or len(ma) >= 2 or not d.get("author_display"): continue
            ma.add(c); K.append(dict(id="PLOS-" + d["id"].split("/")[-1], zrodlo="PLOS", rodzaj="artykuł", adres=f"https://journals.plos.org/{c}/article/file?id={d['id']}&type=printable", licencja="https://creativecommons.org/licenses/by/4.0/",
                                        autor="; ".join(d["author_display"])[:400], tytul=bez(d["title_display"])[:300], jezyk="en", rok=rok, tom=d["journal"]))
        print(rok, len(L), len(ma))
elif co == "zenart":
    cz = collections.Counter()
    for s in range(1, 13):
        r = get("https://zenodo.org/api/records", params=dict(q='metadata.license.id:"cc-by-4.0" AND language:eng AND journal.title:*', type="publication", subtype="article", size=25, page=s, sort="newest" if s % 2 else "bestmatch"))
        for d in (r.json()["hits"]["hits"] if r is not None else []):
            m = d["metadata"]; F = [f for f in d.get("files", []) if f["key"].lower().endswith(".pdf")]; j = (m.get("journal") or {}).get("title", "")
            if (m.get("license") or {}).get("id") != "cc-by-4.0" or len(F) != 1 or F[0]["size"] > 20e6 or not j or cz[j]: continue
            cz[j] += 1; K.append(dict(id=f"ZENODO-{d['id']}", zrodlo="Zenodo", rodzaj="artykuł", adres=f"https://zenodo.org/api/records/{d['id']}/files/{F[0]['key']}/content", licencja="https://creativecommons.org/licenses/by/4.0/",
                          autor="; ".join(a["name"] for a in m["creators"])[:400], tytul=bez(m["title"])[:300], jezyk="en", rok=int(m["publication_date"][:4]), tom=j[:120]))
        print("strona", s, "kandydatów", len(K))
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
