#!/usr/bin/env python3
"""Jakość etykiet nagłówków z reguł wzorzec.py względem ręcznych ramek DocLayNet (PLAN 14.12, krok po E4).

Pytanie: ile z sufitu O2 (orakul 0,77) to szum etykiet reguł na dokumentach BEZ zakładek (artykuły, raporty)?
Wzorzec: ramki Title/Section-header DocLayNet (dln_b.py wzorzec). Etykiety: wzorzec.main (reguły typografii) na tym
samym PDF-ie i tych samych wierszach pdfminera (lines_of, WZ_FIGURY=1).

  python3 etykiety_dln.py <katalog docs/> <wynik.md> <katalog z wzorzec.py> [wynik.json]

Dopasowanie nagłówków na stronie: pionowe nakładanie ≥ 50% niższego wiersza i jakiekolwiek nakładanie poziome
(wiersze wielowierszowe scalane w obu źródłach różnie — dopasowanie geometryczne, nie po tekście). Każdy wzorcowy
nagłówek dopasowany najwyżej raz. Wynik: P/R/F1 „nag” ogółem i per kategoria DocLayNet, zgodność poziomu na parach,
czym są fałszywe nagłówki reguł (rola wg ramek) i czym reguły oznaczyły pominięte nagłówki, typografia pominiętych.
Bez sieci; nic nie zapisuje poza wynikami i plikami JSON w katalogach dokumentów."""
import sys, os, json, io, contextlib
from collections import Counter, defaultdict

os.environ["WZ_FIGURY"] = "1"


def zachodzi(a, b):
    """Ten sam wiersz/nagłówek: pionowo ≥ 50% niższego, poziomo > 0."""
    v = min(a["bot"], b["bot"]) - max(a["top"], b["top"])
    h = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])
    return h > 0 and v >= 0.5 * min(a["bot"] - a["top"], b["bot"] - b["top"])


def porownaj(reg, dln, body):
    """Zwraca liczniki dla jednego dokumentu (listy stron wierszy z obu źródeł)."""
    s = Counter(); fp_rola = Counter(); fn_rola = Counter(); fn_typ = Counter(); lvl = Counter()
    przyklady = defaultdict(list)
    for R, G in zip(reg, dln):
        rn = [l for l in R if l.get("role") == "nag"]
        gn = [l for l in G if l.get("role") == "nag"]
        uzyte = set()
        for r in rn:
            k = next((i for i, g in enumerate(gn) if i not in uzyte and zachodzi(r, g)), None)
            if k is None:
                s["fp"] += 1
                inna = next((g for g in G if zachodzi(r, g)), None)
                rola = inna["role"] if inna else "brak wiersza"
                fp_rola[rola] += 1
                if len(przyklady["fp:" + rola]) < 3: przyklady["fp:" + rola].append(r["t"][:70])
            else:
                uzyte.add(k); s["tp"] += 1
                g = gn[k]
                if "lvl" in r and "lvl" in g: lvl["zgodny" if r["lvl"] == g["lvl"] else "inny"] += 1
        for i, g in enumerate(gn):
            if i in uzyte: continue
            s["fn"] += 1
            inna = next((r for r in R if zachodzi(r, g)), None)
            rola = inna["role"] if inna else "brak wiersza"
            fn_rola[rola] += 1
            if len(przyklady["fn:" + rola]) < 3: przyklady["fn:" + rola].append(g["t"][:70])
            sz, b = g.get("sz", body), g.get("b", False)
            fn_typ["większy stopień" if sz >= body * 1.12 else ("pogrubiony" if b else "jak tekst (bez sygnału typografii)")] += 1
    return s, fp_rola, fn_rola, fn_typ, lvl, przyklady


def prf(s):
    p = s["tp"] / max(1, s["tp"] + s["fp"]); r = s["tp"] / max(1, s["tp"] + s["fn"])
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def main(docs, dst, sdir, dst_json=None):
    # kolejność: wzorzec.py z sdir ma pierwszeństwo przed kopią w skrypty/ (dln_b.wzorzec importuje ten sam moduł)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, sdir)
    import wzorzec as WZ
    print(f"wzorzec.py: {WZ.__file__}")
    import dln_b
    razem = Counter(); kat = defaultdict(Counter); FP = Counter(); FN = Counter(); FT = Counter(); LV = Counter()
    PRZ = defaultdict(list); bledy = []; n_dok = n_str = 0
    for ID in sorted(os.listdir(docs)):
        d = os.path.join(docs, ID)
        pdf = os.path.join(d, ID + ".pdf")
        if not os.path.isfile(pdf): continue
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                dln_b.wzorzec(d, os.path.join(d, "dln_wz.json"), sdir)
                WZ.main(pdf, os.path.join(d, "reg_wz.json"))
        except (Exception, SystemExit) as e:
            bledy.append(f"{ID}: {type(e).__name__} {str(e)[:120]}"); continue
        G = json.load(open(os.path.join(d, "dln_wz.json"))); R = json.load(open(os.path.join(d, "reg_wz.json")))
        meta = json.load(open(os.path.join(d, "meta.json"))) if os.path.exists(os.path.join(d, "meta.json")) else {}
        k = meta.get("dln_kategoria", "?")
        s, fp, fn, ft, lv, prz = porownaj(R["strony_wiersze"], G["strony_wiersze"], R.get("body", 10.0))
        razem += s; kat[k] += s; FP += fp; FN += fn; FT += ft; LV += lv
        for kk, v in prz.items():
            PRZ[kk] += v[:max(0, 3 - len(PRZ[kk]))]
        n_dok += 1; n_str += R["strony"]
    p, r, f = prf(razem)
    L = [f"# Etykiety nagłówków reguł (wzorzec.py) vs ramki DocLayNet", "",
         f"Dokumentów {n_dok}, stron {n_str}; nagłówków wzorcowych {razem['tp'] + razem['fn']}, z reguł {razem['tp'] + razem['fp']}.",
         f"**Ogółem: P {p:.3f} • R {r:.3f} • F1 {f:.3f}** (TP {razem['tp']}, FP {razem['fp']}, FN {razem['fn']})", "",
         "| Kategoria DocLayNet | P | R | F1 | wzorc. nagł. |", "|---|---|---|---|---|"]
    for k, s in sorted(kat.items(), key=lambda x: -(x[1]["tp"] + x[1]["fn"])):
        pk, rk, fk = prf(s)
        L.append(f"| {k} | {pk:.3f} | {rk:.3f} | {fk:.3f} | {s['tp'] + s['fn']} |")
    tl = sum(LV.values())
    L += ["", f"Poziom na dopasowanych parach: zgodny {LV['zgodny']}/{tl} ({LV['zgodny'] / max(1, tl):.1%}) "
          "— poziom DocLayNet też z rangi stopnia (dln_b.py), więc to zgodność dwóch heurystyk, nie prawda.", "",
          "**Fałszywe nagłówki reguł — rola wg ramek DocLayNet:** " + ", ".join(f"{k} {v}" for k, v in FP.most_common()),
          "", "**Pominięte nagłówki — jak oznaczyły je reguły:** " + ", ".join(f"{k} {v}" for k, v in FN.most_common()),
          "", "**Typografia pominiętych:** " + ", ".join(f"{k} {v}" for k, v in FT.most_common()), "", "Przykłady (≤ 3):"]
    for kk in sorted(PRZ):
        L.append(f"- {kk}: " + " | ".join(PRZ[kk]))
    if bledy:
        L += ["", f"Pominięte dokumenty z błędem: {len(bledy)}"] + [f"- {b}" for b in bledy[:10]]
    open(dst, "w", encoding="utf-8").write("\n".join(L) + "\n")
    if dst_json:
        json.dump({"dok": n_dok, "stron": n_str, "razem": razem, "kategorie": kat, "fp_rola": FP, "fn_rola": FN,
                   "fn_typografia": FT, "poziom": LV, "bledy": bledy}, open(dst_json, "w"), ensure_ascii=False, indent=1)
    print("\n".join(L[:6]))
    return 0 if n_dok else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
