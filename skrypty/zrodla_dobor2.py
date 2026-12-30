#!/usr/bin/env python3
"""Kandydaci współczesnych dokumentów „dobor” spoza Biblioteki Nauki (same metadane): zrodla_dobor2.py plos|zenart|zenodo|crart|crksiazki|hal|nasa|arxiv <wyj.jsonl>
plos: artykuły PLOS, lata 2006–2025, do dwóch na rok. zenart: artykuły z Zenodo, cc-by-4.0, po jednym z czasopisma. zenodo: książki Language Science Press, cc-by-4.0.
Potem czyste_zrodla.py sprawdz (licencja w pliku, W6, lista prywatna, język, sumy)."""
import collections, json, random, re, sys, time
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
elif co in ("crart", "crksiazki"):                             # Crossref: licencja i adres pliku od wydawcy; najwyżej dwie pozycje z wydawnictwa (książki: trzy)
    cz = collections.Counter(); naj = 2 if co == "crart" else 3; BY = re.compile(r"https?://creativecommons\.org/licenses/by/[1-4]\.0/?(?:legalcode)?$")
    TY = [("journal-article", a, b) for a, b in ((1990, 2005), (2006, 2011), (2012, 2015), (2016, 2018), (2019, 2021), (2022, 2024), (2025, 2026))] if co == "crart" else [(t, a, b) for t in ("monograph", "book", "book-chapter", "report", "edited-book", "proceedings-article") for a, b in ((1990, 2018), (2019, 2026))]
    for t, a, b in TY:
        for lic in ("https://creativecommons.org/licenses/by/4.0/", "http://creativecommons.org/licenses/by/4.0/", "https://creativecommons.org/licenses/by/3.0/", "http://creativecommons.org/licenses/by/3.0/", "https://creativecommons.org/licenses/by/4.0"):
            r = get("https://api.crossref.org/works", params=dict(filter=f"type:{t},license.url:{lic},full-text.type:application/pdf,from-pub-date:{a},until-pub-date:{b}", sample=100)); time.sleep(1); n = 0
            for d in (r.json()["message"]["items"] if r is not None else []):
                L = d.get("license") or []; u = next((x["URL"] for x in d.get("link") or [] if x.get("content-type") == "application/pdf"), ""); w = d.get("publisher", ""); au = d.get("author") or d.get("editor") or []
                if not u.startswith("http") or not L or not all(BY.match(x["URL"]) for x in L) or d.get("language", "en") != "en" or not au or not d.get("title") or cz[w] >= naj * 2: continue
                cz[w] += 1; n += 1
                K.append(dict(id="DOI-" + re.sub(r"[^A-Za-z0-9]+", "-", d["DOI"]).strip("-")[:60], zrodlo="Crossref", rodzaj="artykuł" if co == "crart" else "książka", adres=u, licencja=L[0]["URL"].replace("legalcode", ""), autor="; ".join(" ".join(filter(None, (x.get("given"), x.get("family") or x.get("name")))) for x in au)[:400],
                              tytul=bez(d["title"][0])[:300], jezyk="en", rok=(d.get("issued", {}).get("date-parts") or [[None]])[0][0], tom=((d.get("container-title") or [""])[0])[:120], wydawca=w[:120], doi=d["DOI"]))
            print(t, a, lic[-8:], n)
elif co == "hal":
    cz = collections.Counter()
    for t in ("ART", "OUV", "COUV", "COMM", "THESE", "REPORT"):
        r = get("https://api.archives-ouvertes.fr/search/", params=dict(q='licence_s:("http://creativecommons.org/licenses/by/" OR "https://creativecommons.org/licenses/by/4.0/")', fq=["language_s:en", "submitType_s:file", f"docType_s:{t}"], fl="docid,halId_s,title_s,authFullName_s,licence_s,fileMain_s,producedDateY_i,publisher_s,journalTitle_s", rows=80, sort=f"random_{R.randrange(999)} asc", wt="json"))
        try: L = r.json()["response"]["docs"]
        except Exception: L = []
        for d in L:
            j = d.get("journalTitle_s") or (d.get("publisher_s") or [t])[0]
            if not d.get("fileMain_s") or not d.get("authFullName_s") or cz[j] >= 2: continue
            cz[j] += 1; lic = d["licence_s"].rstrip("/"); lic += "/" if lic[-1].isdigit() else "/4.0/"
            K.append(dict(id="HAL-" + d["halId_s"], zrodlo="HAL", rodzaj=t, adres=d["fileMain_s"], licencja=lic, autor="; ".join(d["authFullName_s"])[:400], tytul=bez(d["title_s"][0])[:300], jezyk="en", rok=d.get("producedDateY_i"), tom=j[:120]))
        print(t, len(L), len(K))
elif co == "nasa":                                            # prace rządu USA: tylko wpisy z oznaczeniem GOV_PUBLIC_USE_PERMITTED i bez cudzych materiałów
    for a, b in ((1960, 1975), (1976, 1990), (1991, 2000), (2001, 2010), (2011, 2020), (2021, 2026)):
        r = get("https://ntrs.nasa.gov/api/citations/search", params={"q": "report", "published.gte": f"{a}-01-01", "published.lte": f"{b}-12-31", "page.size": 100, "page.from": R.randrange(500), "stiType": "TECHNICAL_PUBLICATION"}); n = 0
        for d in (r.json().get("results", []) if r is not None else []):
            c = d.get("copyright") or {}; F = [x for x in d.get("downloads", []) if x.get("mimetype") == "application/pdf"]; au = [((x.get("meta") or {}).get("author") or {}).get("name") for x in d.get("authorAffiliations", [])]
            if c.get("determinationType") != "GOV_PUBLIC_USE_PERMITTED" or c.get("containsThirdPartyMaterial") or not F or not any(au) or n >= 12: continue
            n += 1; K.append(dict(id=f"NASA-{d['id']}", zrodlo="NASA NTRS", rodzaj="raport", adres="https://ntrs.nasa.gov" + F[0]["links"]["pdf"], licencja="public domain", podstawa="NTRS: GOV_PUBLIC_USE_PERMITTED", autor="; ".join(filter(None, au))[:400], tytul=bez(d["title"])[:300], jezyk="en", rok=int((d.get("distributionDate") or d.get("publications", [{}])[0].get("publicationDate") or str(a))[:4]), tom="NASA"))
        print(a, n)
elif co == "arxiv":                                           # licencja z OAI arXivRaw; plik z export.arxiv.org, serwera dla programów
    import xml.etree.ElementTree as ET
    for y in (2010, 2013, 2016, 2019, 2022, 2025):
        r = get("https://export.arxiv.org/oai2", params={"verb": "ListRecords", "metadataPrefix": "arXiv", "from": f"{y}-0{R.randrange(2, 9)}-10", "until": f"{y}-12-31"}); time.sleep(5)
        if r is None: print(y, "brak"); continue
        q = "{http://arxiv.org/OAI/arXiv/}"; g = collections.Counter(); L = list(ET.fromstring(r.content).iter(q + "arXiv")); R.shuffle(L)
        for d in L:
            t = lambda k: (d.findtext(q + k) or "").strip(); c = t("categories").split(" ")[0].split(".")[0]
            if not re.match(r"https?://creativecommons\.org/licenses/by/[34]\.0/$", t("license")) or g[c] >= 2: continue
            g[c] += 1; K.append(dict(id="ARXIV-" + t("id").replace("/", "-"), zrodlo="arXiv", rodzaj="artykuł", adres="https://export.arxiv.org/pdf/" + t("id"), licencja=t("license"), autor="; ".join(" ".join(filter(None, (a.findtext(q + "forenames"), a.findtext(q + "keyname")))) for a in d.iter(q + "author"))[:400], tytul=bez(t("title"))[:300], jezyk="en", rok=int(t("created")[:4]), tom="arXiv " + c))
        print(y, len(L), len(K))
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
