#!/usr/bin/env python3
"""Strażnik Z9 (09.12, przegląd planu D): rozkład ról w danych rundy względem poprzednich rund.
Wybór ukierunkowany (cechy_b, NADMIAR, CELE) i DocLayNet celowo zmieniają proporcje — ale bez kontroli mogą przekrzywić
dane od typowej książki (np. same tabele i wzory). Porównanie udziałów ról w dokumentach kompletnych (raporty strażnika):
bieżąca runda vs okno poprzednich rund, osobno Biblioteka Nauki i DocLayNet (ID „D…”).
  python3 rozklad_b.py <katalog raportów> <RUNDA> <katalog danych: b_r*_s*.jsonl.gz>
Próg: rola z udziałem ≥ 0,5% zmienia udział > 2,5× albo < 0,4×, albo tekst o > 15 p.p. → ❌ z remedium (nie zatrzymuje
łańcucha — przekrzywienie jest decyzją do podjęcia, nie awarią)."""
import sys, os, re, glob, gzip, json
from collections import Counter

RAP, RUNDA, DAT = sys.argv[1], int(sys.argv[2]), sys.argv[3]
ROLE = ["tekst", "nag1", "nag2", "nag3", "pagina", "numer", "spis", "lista", "podpis", "ilustracja"]
ok = set()
for f in glob.glob(f"{RAP}/*.raport.json"):
    R = json.load(open(f)); pr = {p["id"] for p in R.get("przeglad", [])}
    ok |= {ID for ID, d in R["dokumenty"].items() if d["stan"] == "kompletny" and ID not in pr}
RX = re.compile(r'"k":\s*"([^"]+)".*?"y":\s*"([^"]+)"')
cur, cur_d, ref = Counter(), Counter(), Counter(); rundy = set()
for f in sorted(glob.glob(f"{DAT}/b_r*_s*.jsonl.gz")):
    if ".e6." in f: continue   # 15.12: drugi zestaw etykiet (E6) tych samych wierszy — nie liczyć podwójnie
    n = int(re.search(r"b_r(\d+)_s", f).group(1))
    if n > RUNDA or n < RUNDA - 5: continue
    for ln in gzip.open(f, "rt"):
        m = RX.search(ln)
        if not m or m.group(1) not in ok or m.group(2) not in ROLE: continue
        k, y = m.groups()
        if n == RUNDA: (cur_d if k.startswith("D") else cur)[y] += 1
        elif not k.startswith("D"): ref[y] += 1; rundy.add(n)

def udz(c):
    s = sum(c.values()); return {r: c[r] / s for r in ROLE} if s else {}
U, UR, UD = udz(cur), udz(ref), udz(cur_d)
zle = []
if U and UR:
    for r in ROLE:
        a, b = U[r], UR[r]
        if r == "tekst":
            if abs(a - b) > 0.15: zle.append(f"tekst {100*b:.1f}% → {100*a:.1f}%")
        elif max(a, b) >= 0.005 and (b == 0 or a / b > 2.5 or a / b < 0.4): zle.append(f"{r} {100*b:.2f}% → {100*a:.2f}%")
print(f"| rola | poprz. rundy {sorted(rundy)} (BN) | runda {RUNDA} (BN) | runda {RUNDA} (DocLayNet) |\n|---|---|---|---|")
for r in ROLE:
    print(f"| {r} | {100*UR.get(r,0):.2f}% | {100*U.get(r,0):.2f}% | {100*UD.get(r,0):.2f}% |")
print(f"wierszy: poprz. {sum(ref.values())}, BN {sum(cur.values())}, DocLayNet {sum(cur_d.values())}")
if not U or not UR:
    print(f"### Z9 ⚠️ rozkład ról: brak danych do porównania (bieżące {sum(cur.values())}, poprzednie {sum(ref.values())} wierszy)")
elif zle:
    print("### Z9 ❌ rozkład ról przekrzywiony: " + "; ".join(zle) + " — remedium: jeśli niezamierzone, obniż wagi CELE / NADMIAR "
          "w b.conf (cele.txt w artefakcie kolejka pokazuje wagi); trening C z wagami klas i tak równoważy, ale test BN musi zostać typowy")
else:
    print(f"### Z9 ✅ rozkład ról zgodny z rundami {sorted(rundy)} (żadna rola > 2,5× / < 0,4×, tekst ± 15 p.p.)")
