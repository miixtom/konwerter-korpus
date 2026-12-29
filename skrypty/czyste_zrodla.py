import sys,requests
S=requests.Session(); S.headers["User-Agent"]="open-access-survey/1.0"
for u,n in (("https://library.oapen.org/robots.txt",1500),("https://directory.doabooks.org/robots.txt",800),("https://library.oapen.org/oai/request?verb=Identify",900),
  ("https://library.oapen.org/oai/request?verb=ListMetadataFormats",1200),("https://library.oapen.org/oai/request?verb=ListRecords&metadataPrefix=oai_dc",3500),("https://library.oapen.org/oai/request?verb=ListRecords&metadataPrefix=xoai",9000),
  ("https://library.oapen.org/rest/search?query=dc.rights:by&expand=metadata,bitstreams&limit=1",2500),("https://library.oapen.org/download-export?format=csv",3000),
  ("https://www.gutenberg.org/robots.txt",800),("https://www.gutenberg.org/policy/robot_access.html",3500),("https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv",600),
  ("https://wolnelektury.pl/robots.txt",600),("https://wolnelektury.pl/api/books/studnia-i-wahadlo/",2500),("https://wolnelektury.pl/info/zasady-wykorzystania/",200),
  ("https://pl.wikisource.org/robots.txt",300),("https://bibliotekanauki.pl/robots.txt",300)):
    try:
        r=S.get(u,timeout=90,stream=True); t=next(r.iter_content(200000),b"").decode("utf-8","replace")
        print("\n=====",r.status_code,r.headers.get("content-type"),r.headers.get("content-length"),u); print(t[:n])
    except Exception as e: print("\n===== BŁĄD",u,str(e)[:150])
