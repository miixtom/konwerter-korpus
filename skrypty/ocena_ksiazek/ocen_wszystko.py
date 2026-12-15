#!/usr/bin/env python3
"""Ocena struktury wszystkich książek przebiegu: python3 ocen_wszystko.py <katalog przebiegu (…/run/WER)> <katalog wzorców json> [wyjście.tsv]
ID z końcówką _skan (książka cyfrowa wyrenderowana jako skan) używa wzorca książki bazowej. Ręczny spis: wzorce/<ID bazowe>.tsv
(obok skryptu) — gdy jest, ma pierwszeństwo przed zakładkami (skany bez warstwy tekstu). Wynik: TSV (książka w wierszu + ŚREDNIA).
Strażnik założeń (reguła ogólna, PLAN-struktura.md): książka bez wyniku albo ze stronami wyniku < 90% stron PDF
(np. 03.12: 1 strona z 562 po OOM gfx.py) nie wchodzi po cichu do średniej: jest wypisana
jako NIEKOMPLETNA z remedium (powtórzyć przebieg tej książki po usunięciu przyczyny), a kod wyjścia = 1."""
import os, sys, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
run, wzd = sys.argv[1], sys.argv[2]; out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(run, "struktura.tsv")
rows = []; zle = []
def stron_pdf(ID, base):
    wzj = os.path.join(wzd, base + ".json")
    if os.path.exists(wzj): return len(json.load(open(wzj)).get("strony_wiersze", [])) or None
    pdf = os.path.join(os.environ.get("KDOCS", ""), ID, ID + ".pdf")
    if os.path.exists(pdf):
        o = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
        return next((int(l.split()[1]) for l in o.splitlines() if l.startswith("Pages:")), None)
for ID in sorted(os.listdir(run)):
    if not os.path.isdir(os.path.join(run, ID)): continue
    ep = os.path.join(run, ID, "wynik.epub")
    if not os.path.exists(ep): zle.append(f"{ID}: brak wyniku (przebieg przerwany albo błąd)"); continue
    base = ID[:-5] if ID.endswith("_skan") else ID
    wz = os.path.join(wzd, base + ".json"); man = os.path.join(HERE, "wzorce", base + ".tsv")
    cmd = [sys.executable, os.path.join(HERE, "ocena_struktury.py"), ep, wz if os.path.exists(wz) else "-"] + ([man] if os.path.exists(man) else [])
    r = subprocess.run(cmd, capture_output=True, text=True)
    try: d = json.loads(r.stdout)
    except Exception: print(ID, "BŁĄD", r.stderr[-300:]); continue
    json.dump(d, open(os.path.join(run, ID, "struktura.json"), "w"), ensure_ascii=False)
    n = stron_pdf(ID, base)
    if n and (d.get("stron") or 0) < 0.9 * n: zle.append(f"{ID}: stron wyniku {d.get('stron')} z {n} PDF"); continue
    rows.append((ID, d))
sys.path.insert(0, HERE)
from zestawienie import table
open(out, "w").write(table(rows)); print(open(out).read())
if zle:
    print("STRAŻNIK: NIEKOMPLETNE — poza średnią:\n  " + "\n  ".join(zle) +
          "\nREMEDIUM: usunąć przyczynę (log przebieg.log / skan0.log książki), powtórzyć run_k.py <WER> <ID> i ocenę.")
    sys.exit(1)
