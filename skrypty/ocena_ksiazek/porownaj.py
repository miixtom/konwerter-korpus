#!/usr/bin/env python3
"""Porównanie oceny całych książek z punktem odniesienia i cele ZALOZENIA.md (KonwerterPDF):
  python3 porownaj.py <stare.tsv> <nowe.tsv> [katalog wyników z */struktura.json i pdf.json] > raport.md
O1 = odsetek spełnionych progów O2–O7 (decyzja Q1, 10.12), osobno tor cyfrowy i „jako skan”.
W3 = kompletność: strony wyniku = strony PDF (100%, nie 90%); każda książka bez wyniku albo z brakiem stron jest wypisana.
Ta sama książka w obu ocenach tylko przy zgodnej liczbie stron wyniku (±2%) — inaczej „inny dokument” (zmiana doboru BN).
Kod wyjścia 1: naruszenie W3 albo regresja średniej (−1 pkt) na wspólnych książkach."""
import sys, os, json

PROGI = [("O2 nagłówki F1", "nag_F1", ">=", 0.90), ("O3 poziomy", "poziom", ">=", 0.85),
         ("O4 linki spisu", "nav_link", ">=", 0.90), ("O5 paginy w wyniku", "PAG", "<=", 0.01),
         ("O6 listy F1", "listy_F1", ">=", 0.90), ("O7 tekst BOW F1", "bow_F1", "bez spadku", None)]
WYZEJ_LEPIEJ = {"nag_F1": 1, "poziom": 1, "nav_link": 1, "PAG": -1, "listy_F1": 1, "podpisy_F1": 1, "kolejnosc": 1, "bow_F1": 1}


def wczytaj(p):
    rows = {}
    lines = open(p, encoding="utf-8").read().splitlines()
    head = lines[0].split("\t")
    for l in lines[1:]:
        c = l.split("\t")
        if not c or c[0].startswith("ŚREDNIA"): continue
        d = {}
        for k, v in zip(head[1:], c[1:]):
            try: d[k] = float(v)
            except ValueError: d[k] = None if v in ("—", "") else v
        pg = d.get("paginy") if isinstance(d.get("paginy"), float) else d.get("paginy_wyj")
        d["PAG"] = pg if isinstance(pg, float) else None
        rows[c[0]] = d
    return rows


def sr(vals):
    v = [x for x in vals if isinstance(x, float)]
    return (sum(v) / len(v), len(v)) if v else (None, 0)


def f(x, n=3):
    return "—" if x is None else f"{x:.{n}f}".replace(".", ",")


def main():
    stare, nowe = wczytaj(sys.argv[1]), wczytaj(sys.argv[2])
    wyn = sys.argv[3] if len(sys.argv) > 3 else None
    out = ["# Ocena całych książek BN — " + os.path.basename(sys.argv[2]) + " vs " + os.path.basename(sys.argv[1]), ""]
    zle = []
    # W3: kompletność (stron wyniku vs stron PDF) + książki bez wyniku
    if wyn:
        for root, dirs, files in os.walk(wyn):
            if "pdf.json" not in files: continue
            ID = os.path.basename(root)
            n = json.load(open(os.path.join(root, "pdf.json"))).get("stron_pdf")
            if "struktura.json" not in files:
                st = json.load(open(os.path.join(root, "status.json"))) if "status.json" in files else {}
                zle.append(f"{ID}: brak wyniku (status {st.get('rc', '?')})"); continue
            s = json.load(open(os.path.join(root, "struktura.json"))).get("stron")
            if n and (s or 0) < n: zle.append(f"{ID}: stron wyniku {s} z {n} PDF ({100 * (s or 0) / n:.0f}%)")
    wsp, inne = [], []
    for k in sorted(set(stare) & set(nowe)):
        a, b = stare[k].get("stron"), nowe[k].get("stron")
        (wsp if a and b and abs(a - b) <= 0.02 * max(a, b) else inne).append(k)
    out.append(f"Książek: stara ocena {len(stare)}, nowa {len(nowe)}, wspólnych (ta sama liczba stron ±2%) {len(wsp)}"
               + (f", inny dokument pod tą samą nazwą {len(inne)}" if inne else "") + ".")
    out.append("")
    # O1 i progi O2–O7 na nowej ocenie
    out += ["## Cele ZALOZENIA (nowa wersja, wszystkie jej książki)", "",
            "| cel | tor | średnia | książek ze spełnionym progiem |", "|---|---|---|---|"]
    o1 = {}
    for tor, sel in (("cyfrowy", lambda i: not i.endswith("_skan")), ("skan", lambda i: i.endswith("_skan"))):
        ok = tot = 0
        for nm, col, op, prog in PROGI:
            spel = n = 0
            for ID, d in nowe.items():
                if not sel(ID): continue
                v = d.get(col)
                if not isinstance(v, float): continue
                if prog is None:
                    s0 = stare.get(ID, {}).get(col) if ID in wsp else None
                    if not isinstance(s0, float): continue
                    good = v >= s0 - 0.005
                else: good = v >= prog if op == ">=" else v <= prog
                n += 1; spel += good
            ok += spel; tot += n
            m, _ = sr([d.get(col) for i, d in nowe.items() if sel(i)])
            out.append(f"| {nm} ({op} {f(prog, 2) if prog is not None else 'wzgl. 1.43'}) | {tor} | {f(m)} | {spel}/{n} |")
        o1[tor] = (ok, tot)
    out.append("")
    for tor, (ok, tot) in o1.items():
        out.append(f"**O1 {tor}: {100 * ok / tot:.0f}% spełnionych progów** ({ok}/{tot}; cel ≥ 95%)" if tot else f"O1 {tor}: brak danych")
    out.append("")
    # porównanie na wspólnych książkach
    out += ["## Zmiana na tych samych książkach (średnie)", "", "| miara | tor | stara | nowa | zmiana |", "|---|---|---|---|---|"]
    regres = []
    for tor, sel in (("cyfrowy", lambda i: not i.endswith("_skan")), ("skan", lambda i: i.endswith("_skan"))):
        ks = [k for k in wsp if sel(k)]
        for col, kier in WYZEJ_LEPIEJ.items():
            a, n1 = sr([stare[k].get(col) for k in ks]); b, n2 = sr([nowe[k].get(col) for k in ks if isinstance(stare[k].get(col), float)])
            if a is None or b is None: continue
            dz = (b - a) * kier
            if dz < -0.01: regres.append(f"{col} {tor}: {f(a)} → {f(b)}")
            out.append(f"| {col} | {tor} ({len(ks)}) | {f(a)} | {f(b)} | {'+' if dz >= 0 else '−'}{f(abs(b - a))} {'✅' if dz > 0.005 else ('⚠' if dz < -0.01 else '=')} |")
    out.append("")
    out.append("## Strażnik")
    out.append("- W3 kompletność: " + ("✅ wszystkie książki kompletne" if not zle else f"❌ {len(zle)} książek:\n  - " + "\n  - ".join(zle)))
    out.append("- Regresja (−1 pkt średniej): " + ("✅ brak" if not regres else "❌ " + "; ".join(regres)))
    print("\n".join(out))
    sys.exit(1 if zle or regres else 0)


if __name__ == "__main__":
    main()
