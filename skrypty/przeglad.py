#!/usr/bin/env python3
"""Przegląd znanych rozwiązań (zamiast wymyślać koło): dla każdego tematu z przeglad.txt — najnowsze prace arXiv
i najpopularniejsze aktywne repozytoria GitHub; zapisuje TYLKO pozycje dotąd niewidziane (dane/przeglad/widziane.txt),
żeby audyt czytał krótki przyrost, nie całość.  python3 przeglad.py przeglad.txt dane/przeglad
Strażnik: temat bez odpowiedzi źródła → wiersz BŁĄD w nowe.md i kod wyjścia 1 (nic nie przepada po cichu)."""
import sys, os, json, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
SEEN = f"{OUT}/widziane.txt"; seen = set(open(SEEN).read().split()) if os.path.exists(SEEN) else set()
TOK = os.environ.get("GH_TOKEN", "")
def get(url, hdr={}):
    for i in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "przeglad-korpus", **hdr}), timeout=60).read()
        except Exception as e:
            err = e; time.sleep(5 * (i + 1))
    raise err
out, bledy, nowe_ids = [], [], []
for l in open(SRC, encoding="utf-8"):
    if l.startswith("#") or not l.strip(): continue
    temat, qa, qg = (l.rstrip("\n").split("\t") + ["", ""])[:3]
    sek = []
    try:
        x = ET.fromstring(get("http://export.arxiv.org/api/query?" + urllib.parse.urlencode(
            {"search_query": qa, "sortBy": "submittedDate", "sortOrder": "descending", "max_results": 8})))
        ns = {"a": "http://www.w3.org/2005/Atom"}
        for e in x.findall("a:entry", ns):
            i = e.find("a:id", ns).text.strip().split("/abs/")[-1].split("v")[0]
            if "arxiv:" + i in seen: continue
            t = " ".join(e.find("a:title", ns).text.split()); d = e.find("a:published", ns).text[:10]
            sek.append(f"- arXiv {d}: [{t}](https://arxiv.org/abs/{i})"); nowe_ids.append("arxiv:" + i)
        time.sleep(3)   # zasady API arXiv: ≤ 1 zapytanie / 3 s
    except Exception as e: bledy.append(f"{temat}: arXiv {type(e).__name__}")
    try:
        r = json.loads(get("https://api.github.com/search/repositories?" + urllib.parse.urlencode(
            {"q": qg + " stars:>=30 pushed:>=" + time.strftime("%Y-%m-%d", time.gmtime(time.time() - 365 * 86400)),
             "sort": "stars", "per_page": 8}), {"Authorization": f"Bearer {TOK}"} if TOK else {}))
        for it in r.get("items", []):
            k = "gh:" + it["full_name"]
            if k in seen: continue
            sek.append(f"- GitHub ★{it['stargazers_count']}: [{it['full_name']}]({it['html_url']}) — {(it.get('description') or '')[:140]}")
            nowe_ids.append(k)
        time.sleep(7)   # wyszukiwarka GitHub: 10 zapytań / min
    except Exception as e: bledy.append(f"{temat}: GitHub {type(e).__name__}")
    if sek: out += [f"\n## {temat}"] + sek
hdr = f"# Przegląd {time.strftime('%Y-%m-%d')} — nowe pozycje: {len(nowe_ids)}\n"
if bledy: hdr += "\n**BŁĄD (strażnik): źródła bez odpowiedzi — powtórzyć przegląd:** " + "; ".join(bledy) + "\n"
open(f"{OUT}/nowe.md", "w").write(hdr + "\n".join(out) + "\n")
with open(SEEN, "a") as f: f.write("".join(k + "\n" for k in nowe_ids))
print(hdr); sys.exit(1 if bledy else 0)
