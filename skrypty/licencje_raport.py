#!/usr/bin/env python3
"""Łączy wyniki licencje_archiwa.py: ile dokumentów i linii według licencji. Bez treści.  licencje_raport.py <katalog json> <wyjście>"""
import collections as C, glob, json, os, random, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import licencje as L
WE, WY = sys.argv[1:3]; os.makedirs(WY, exist_ok=True)
F = [json.load(open(f)) for f in glob.glob(f"{WE}/**/*.json", recursive=True)]
pdf = lambda d: re.sub(r"^(N.*_(?:pl|en))[abc]$", r"\1", d)          # K5: jeden PDF daje do 3 dokumentów a/b/c


def nazwa(l):
    if l is None: return "pole puste"
    k, p = L.ocen(l); m = re.match(r"\s*(CC BY[-A-Z]*)", l)
    return k or (m[1] if m else p)


def oai(num, kind="articles"):
    u = f"https://bibliotekanauki.pl/api/oai/{kind}?verb=GetRecord&metadataPrefix=oai_dc&identifier=oai:bibliotekanauki.pl:{num}"
    for _ in range(3):
        try: t = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "open-access-survey/1.0"}), timeout=60).read().decode(); break
        except Exception: time.sleep(5); t = ""
    r = re.findall(r"<dc:rights[^>]*>([^<]*)", t); ty = re.findall(r"<dc:title[^>]*>([^<]*)", t)
    return (" ".join(r) or None), ty


M = {}
for f in F:
    for d, (o, l, j) in f["meta"].items(): M[pdf(d)] = (o, l)
out = {"linie": {}, "tabele": {}, "role": {}}
G = C.defaultdict(lambda: [C.Counter(), C.Counter(), set()])
for f in F:
    for d, (tr, te) in f["linie"].items():
        a = f["archiwum"].split(".")[0]; a = re.sub(r"(_r\d+)?_\d+$", "", a) if a.startswith("linie") else a + "/" + re.match("Nu|[A-Za-z]+", d)[0]   
        # Nu: jedna grupa, bez skrótów nazw w publicznym repo
        g = G[a + ("/pl" if "_pl" in d else "/en")]; z = nazwa(M[pdf(d)][1]) if pdf(d) in M else "nieznana"
        if tr and pdf(d) not in g[2]: g[0][z] += 1; g[2].add(pdf(d))
        g[1][z] += tr
for k, g in sorted(G.items()): out["linie"][k] = dict(zrodel=dict(g[0].most_common()), linii=dict(g[1].most_common()))
# tabele: archiwa listopadowe po dokumentach kontrolnych, grudniowe (dane-bn*) mają numer OAI w nazwie → próba losowa zapytań
T = C.defaultdict(C.Counter); bn = C.Counter()
for f in F:
    for d, n in f["tabele"].items():
        m = re.match(r"bn_\d+-(\d+)-", d)
        if m: bn[m[1]] += n
        else: T[re.sub(r"(_r\d+)?_?\d*$", "", f["archiwum"].split(".")[0])]["sztuczne" if d == "SYNT" else nazwa(M[pdf(d)][1]) if pdf(d) in M else "nieznana"] += n
out["tabele"] = {k: dict(v.most_common()) for k, v in T.items()}
if bn:
    pr = random.Random(1).sample(sorted(bn), min(600, len(bn))); c = C.Counter(); ct = C.Counter()
    for x in pr:
        l, _ = oai(x)
        if l is None: l, _ = oai(x, "books")
        c[nazwa(l)] += 1; ct[nazwa(l)] += bn[x]
    out["tabele_bn_grudzien"] = dict(publikacji=len(bn), tabel=sum(bn.values()), proba=len(pr), proba_publikacji=dict(c.most_common()), proba_tabel=dict(ct.most_common()))
W = C.Counter()
for f in F:
    for d, n in f["wiersze"].items(): W[d] += n
if W: json.dump(W, open(f"{WY}/role_wiersze.json", "w"))
sprawdz = [f for f in F if f["archiwum"].startswith("test_")]
k8 = sorted({o for f in sprawdz for o, _, _ in f["meta"].values() if o})
if k8: open(f"{WY}/k8.txt", "w").write("\n".join(k8) + "\n")
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dane"); ty = set()
for f in ("ocena_bn.txt", "k5/bn.tsv"):
    for n in set(re.findall(r"oai:bibliotekanauki\.pl:(\d+)", open(f"{D}/{f}").read())):
        for k in ("books", "articles"):
            t = oai(n, k)[1]
            if t: ty |= set(t); break
open(f"{WY}/tytuly_oceny.txt", "w").write("\n".join(sorted(ty)) + "\n")
json.dump(out, open(f"{WY}/archiwa.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(out, ensure_ascii=False)); print("k8", len(k8), "tytułów oceny", len(ty), "dok. ról", len(W))
