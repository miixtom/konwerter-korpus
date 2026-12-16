#!/usr/bin/env python3
"""G1 (KonwerterPDF PLAN-przelom.md, 16.12): czym są nagłówki aplikacji spoza wzorca i czy miarka poziomów jest uczciwa.
  python3 g1.py <katalog z */struktura.json> > g1.md
Tylko tor cyfrowy (bez _skan). Wejście: pole „g1” z ocena_struktury.py."""
import os, sys, json, random
from collections import Counter

rows = []
for root, dirs, files in os.walk(sys.argv[1]):
    if "struktura.json" in files and not os.path.basename(root).endswith("_skan"):
        d = json.load(open(os.path.join(root, "struktura.json")))
        if "g1" in d: rows.append((os.path.basename(root), d))
bledy = sum(1 for root, _, f in os.walk(sys.argv[1]) if "struktura.json" in f and "g1_blad" in json.load(open(os.path.join(root, "struktura.json"))))
out = [f"# G1 — diagnostyka miarki nagłówków ({len(rows)} książek cyfrowych; błędy diagnostyki: {bledy})", ""]
if not rows:
    print("\n".join(out + ["⚠ brak danych g1 — sprawdź, czy ocena_struktury.py z G1 był w przebiegu"])); sys.exit(1)

fp = [(ID, f) for ID, d in rows for f in d["g1"]["fp"]]
fp_n = sum(d["g1"]["fp_n"] for _, d in rows); wyj = sum(d.get("nag_wyj") or 0 for _, d in rows)
fn_n = sum(d["g1"]["fn_n"] for _, d in rows); wz = sum(d.get("nag_wzorzec") or 0 for _, d in rows)
out += [f"Nagłówki aplikacji spoza wzorca: **{fp_n}/{wyj}** ({fp_n / max(wyj, 1):.0%}); pozycje wzorca bez nagłówka w EPUB: **{fn_n}/{wz}**.", ""]

def kat(f, body):
    r = f["wz_rola"]
    if r is None: return "brak odpowiednika w wierszach wzorca"
    if r == "tekst":
        big = f["wz_sz"] and body and f["wz_sz"] > body + 0.5
        if f["num"]: return "wzorzec: tekst, ale numerowany (np. 2.1) — prawdopodobny podrozdział"
        if f["wz_b"] or big: return "wzorzec: tekst, ale pogrubiony/większy — możliwy podrozdział"
        return "wzorzec: zwykły tekst — prawdopodobnie fałszywy nagłówek"
    return f"wzorzec: {r}"

body = {ID: d["g1"].get("body_sz") for ID, d in rows}
k = Counter(kat(f, body[ID]) for ID, f in fp)
out += ["## Nagłówki spoza wzorca — do czego wzorzec przypisał ten wiersz (próbka ≤ 60/ks.)", "", "| kategoria | liczba | udział |", "|---|---|---|"]
out += [f"| {c} | {n} | {n / max(len(fp), 1):.0%} |" for c, n in k.most_common()]
out += ["", "Poziom h w EPUB tych nagłówków: " + ", ".join(f"h{h}: {n}" for h, n in sorted(Counter(f["h"] for _, f in fp).items())), ""]

mac = Counter(); sh = Counter(); nsh = 0
for _, d in rows:
    for kk, v in d["g1"]["poziom_macierz"].items(): mac[kk] += v
    if d["g1"]["poziom_przesuniecie"]:
        nsh += 1; best = max(d["g1"]["poziom_przesuniecie"].items(), key=lambda x: (x[1], -abs(int(x[0]))))
        sh[int(best[0])] += 1
abs0 = sum(d["g1"]["poziom_przesuniecie"].get("0", d["g1"]["poziom_przesuniecie"].get(0, 0)) for _, d in rows if d["g1"]["poziom_przesuniecie"]) / max(nsh, 1)
bestm = sum(max(d["g1"]["poziom_przesuniecie"].values()) for _, d in rows if d["g1"]["poziom_przesuniecie"]) / max(nsh, 1)
out += ["## Poziomy: macierz wzorzec>EPUB (dopasowane nagłówki)", "", "| wzorzec \\ EPUB | h1 | h2 | h3+ |", "|---|---|---|---|"]
for a in (1, 2, 3): out.append(f"| {a} | " + " | ".join(str(mac.get(f"{a}>{b}", 0)) for b in (1, 2, 3)) + " |")
out += ["", f"Zgodność poziomu bez przesunięcia: **{abs0:.3f}**; z najlepszym stałym przesunięciem na książkę: **{bestm:.3f}**.",
        "Najlepsze przesunięcie (książek): " + ", ".join(f"{s:+d}: {n}" for s, n in sorted(sh.items())), ""]

random.seed(16)
out += ["## Przykłady (losowe 40)", "", "| książka | str. | h | wzorzec | tekst |", "|---|---|---|---|---|"]
for ID, f in random.sample(fp, min(40, len(fp))):
    out.append(f"| {ID} | {f['p']} | {f['h']} | {f['wz_rola'] or '—'}{' num' if f['num'] else ''}{' b' if f['wz_b'] else ''} | {f['t'].replace('|', '/')} |")
fns = [(ID, f) for ID, d in rows for f in d["g1"]["fn"]]
out += ["", "## Pominięte pozycje wzorca (losowe 15)", "", "| książka | str. | poziom | tytuł |", "|---|---|---|---|"]
for ID, f in random.sample(fns, min(15, len(fns))): out.append(f"| {ID} | {f['p']} | {f['lvl']} | {f['t'].replace('|', '/')} |")
print("\n".join(out))
