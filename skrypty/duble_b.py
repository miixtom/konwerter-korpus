#!/usr/bin/env python3
"""Z11 (09.12): rozłączność przebiegów jednej rundy — żaden dokument (OAI) nie jest wybrany w dwóch przebiegach.
r20–r21: okna losowego startu OAI zbiegały się na tych samych wolnych książkach (11 książek w 4–19 przebiegach, 61% stron
r21 to powtórki) — Z5 porównuje tylko z poprzednimi rundami, więc nikt tego nie wykazał.
  python3 duble_b.py <katalog raportów (b_rN_sS.meta.jsonl)> <runda>   → kod 1 i tabela, gdy są powtórki"""
import sys, glob, json, re, collections
D, N = sys.argv[1], int(sys.argv[2])
c = collections.defaultdict(list); st = {}; razem = 0
for f in glob.glob(f"{D}/b_r{N}_s*.meta.jsonl"):
    s = int(re.search(r"_s(\d+)\.", f).group(1))
    for l in open(f):
        if not l.strip(): continue
        m = json.loads(l); razem += m.get("stron", 0) or 0
        c[m["oai"]].append(s); st[m["oai"]] = m.get("stron", 0) or 0
d = {k: v for k, v in c.items() if len(v) > 1}
nadm = sum((len(v) - 1) * st[k] for k, v in d.items())
if not d:
    print(f"### Z11 ✅ runda {N}: przebiegi rozłączne ({len(c)} dokumentów, {razem} stron)"); sys.exit(0)
print(f"### Z11 ❌ runda {N}: {len(d)} dokumentów w kilku przebiegach — nadmiarowe {nadm}/{razem} stron "
      f"({100 * nadm / max(1, razem):.0f}%). Remedium: podział kandydatów md5(OAI) % NSHARD (k5_pobierz.harvest) / DocLayNet: "
      "pliki rozłączne (dln_b.py); w treningu kopie jednego OAI ograniczone (trenuj_c)")
print("\n| OAI | stron | przebiegi |\n|---|---|---|")
for k, v in sorted(d.items(), key=lambda kv: -len(kv[1]) * st[kv[0]])[:12]: print(f"| {k} | {st[k]} | {sorted(v)} |")
sys.exit(1)
