#!/usr/bin/env python3
"""G2 (KonwerterPDF PLAN-przelom.md, 16.12, G2a-1b + G2a-2 krok 3): grupy stylów nagłówków i symulacja reguł poziomów
na danych z przebiegu oceny — bez zmiany aplikacji.  python3 g2.py <katalog z */struktura.json> > g2.md
Wejście: pole „g2” z ocena_struktury.py. Tylko tor cyfrowy (bez _skan).
Styl wiersza pochodzi ze wzorca (pdfminer), nie z aplikacji (PDFBox) — stopnie mogą się różnić o ułamek punktu (≈).
Miarki poziomów: v1 = poziom wzorca wprost (jak „poziom” w raporcie); v2 = poziom wzorca liczony od najwyższego poziomu
książki, który ma ≥ 2 pozycje (pomija korzeń zakładek = tytuł książki; PLAN-przelom „Miarka v2”)."""
import os, sys, json, re
from collections import Counter, defaultdict

H, WZ, DOP, SZ, B, CAPS, NUM, ZG, ROLA, P, T = range(11)
rows = []
for root, dirs, files in os.walk(sys.argv[1]):
    if "struktura.json" in files and not os.path.basename(root).endswith("_skan"):
        d = json.load(open(os.path.join(root, "struktura.json")))
        if "g2" in d: rows.append((os.path.basename(root), d))
rows.sort()
bledy = sum(1 for root, _, f in os.walk(sys.argv[1]) if "struktura.json" in f and "g2_blad" in json.load(open(os.path.join(root, "struktura.json"))))
out = [f"# G2 — grupy stylów nagłówków i symulacja reguł poziomów ({len(rows)} książek cyfrowych; błędy diagnostyki: {bledy})", ""]
if not rows:
    print("\n".join(out + ["⚠ brak danych g2 — sprawdź, czy ocena_struktury.py z G2 był w przebiegu"])); sys.exit(1)

def top_of(levels):
    """Najwyższy (najmniejszy) poziom z ≥ 2 pozycjami; brak → najmniejszy obecny."""
    c = Counter(levels)
    for l in sorted(c):
        if c[l] >= 2: return l
    return min(c) if c else 1

NUMD = re.compile(r"^\s*(?:(?:rozdział|część|chapter|part)\s+)?(\d{1,2}(?:\.\d{1,2}){0,3})\.?\s+\S", re.I)
def num_depth(t):
    m = NUMD.match(t)
    return m.group(1).count(".") + 1 if m else None

def key(n):
    return (round(n[SZ] * 2) / 2, n[B], n[CAPS]) if n[SZ] else None

def style_rank(nag, body):
    """Ranga grupy stylu w książce: większy stopień wyżej, przy równym — pogrubiony, potem wersaliki.
    Grupy o 1 wystąpieniu nie dostają własnej rangi (biorą rangę najbliższej grupy o stopniu ≤ swojemu)."""
    c = Counter(key(n) for n in nag if key(n))
    ks = sorted((k for k in c if c[k] >= 2), key=lambda k: (-k[0], -k[1], -k[2]))
    rank = {k: i + 1 for i, k in enumerate(ks)}
    def r(n):
        k = key(n)
        if not k: return None
        if k in rank: return rank[k]
        lower = [kk for kk in ks if (kk[0], kk[1], kk[2]) <= (k[0], k[1], k[2])]
        return rank[lower[0]] if lower else len(ks) + 1
    return r

RULES = ["R0 obecna aplikacja", "R1 zakładki: głębokość od najwyższego poziomu z ≥ 2 pozycjami", "R2 zakładki: głębokość wprost",
         "R3 ranga stylu", "R4 ranga stylu + numeracja 1./1.1/1.1.1", "R5 zakładki (R1), reszta R4", "R6 zakładki (R1), reszta obecna",
         "R7 zakładki (R1), reszta: poziom zakładek tej grupy stylu, inaczej R3"]
agg = {r: {"v1": [0, 0], "v2": [0, 0], "ks_v1": [], "ks_v2": []} for r in RULES}
per_book = []
src = defaultdict(list)
ratio = defaultdict(list)   # poziom v2 wzorca → stosunek stopnia nagłówka do tekstu
bold_share = defaultdict(Counter)
g1b = Counter(); g1b_ex = []
prof = Counter(); zak_books = 0
for ID, d in rows:
    g = d["g2"]; nag = g["nag"]; body = g.get("body") or 10.0
    zg = {int(k): v for k, v in (g.get("zak_gl") or {}).items()}
    if zg:
        zak_books += 1
        z1 = zg.get(1, 0)
        prof["korzeń = 1 pozycja (tytuł książki?)" if z1 == 1 else "poziom 1 ≥ 2 pozycje" if z1 >= 2 else "brak poziomu 1"] += 1
    topz = top_of([l for l, c in zg.items() for _ in range(c)]) if zg else 1
    mt = [n for n in nag if n[DOP] == 2 and n[WZ]]
    topw = topz if (g.get("wzorzec") == "zakładki" and zg) else top_of([n[WZ] for n in mt]) if mt else 1
    rk = style_rank(nag, body)
    nds = [num_depth(n[T]) for n in nag if num_depth(n[T])]
    topn = min(nds) if nds else 1
    def pred(rule, n):
        h = min(3, n[H])
        if rule.startswith("R0"): return h
        if rule.startswith("R1"): return max(1, min(3, n[ZG] - topz + 1)) if n[ZG] else h
        if rule.startswith("R2"): return min(3, n[ZG]) if n[ZG] else h
        if rule.startswith("R3") or rule.startswith("R4") or rule.startswith("R5"):
            if rule.startswith("R5") and n[ZG]: return max(1, min(3, n[ZG] - topz + 1))
            if not rule.startswith("R3"):
                nd = num_depth(n[T])
                if nd: return max(1, min(3, nd - topn + 1))
            r = rk(n)
            return min(3, r) if r else h
        if rule.startswith("R6"): return max(1, min(3, n[ZG] - topz + 1)) if n[ZG] else h
        if rule.startswith("R7"):
            if n[ZG]: return max(1, min(3, n[ZG] - topz + 1))
            k = key(n)
            if k and k in grp_lvl: return grp_lvl[k]
            r = rk(n)
            return min(3, r) if r else h
    gl = defaultdict(Counter)
    for n in nag:
        if n[ZG] and key(n): gl[key(n)][max(1, min(3, n[ZG] - topz + 1))] += 1
    grp_lvl = {k: c.most_common(1)[0][0] for k, c in gl.items()}
    rb = {}
    for rule in RULES:
        a1 = sum(1 for n in mt if pred(rule, n) == min(3, n[WZ])); a2 = sum(1 for n in mt if pred(rule, n) == max(1, min(3, n[WZ] - topw + 1)))
        A = agg[rule]; A["v1"][0] += a1; A["v1"][1] += len(mt); A["v2"][0] += a2; A["v2"][1] += len(mt)
        if mt:
            A["ks_v1"].append(a1 / len(mt)); A["ks_v2"].append(a2 / len(mt)); rb[rule] = (a1 / len(mt), a2 / len(mt))
            src[(g.get("wzorzec"), rule)].append(a1 / len(mt))
    per_book.append((ID, g.get("wzorzec"), len(nag), len(mt), body, zg, rb))
    for n in mt:
        if n[SZ]:
            lv = max(1, min(3, n[WZ] - topw + 1)); ratio[min(lv, 3)].append(n[SZ] / body); bold_share[min(lv, 3)][n[B]] += 1
    # G2a-1b: nagłówek stylem tekstu książki (stopień ±0,25 pt od tekstu, bez pogrubienia, wersalików i numeracji)
    for n in nag:
        if not n[SZ]: g1b["bez stylu (brak wiersza wzorca)"] += 1; continue
        txt = abs(n[SZ] - body) <= 0.25 and not n[B] and not n[CAPS] and not n[NUM]
        small = n[SZ] < body - 0.25 and not n[B] and not n[CAPS] and not n[NUM]
        cat = "styl tekstu" if txt else "mniejszy niż tekst, bez wyróżnienia" if small else "wyróżniony"
        g1b[(cat, "dobry" if n[DOP] else "nadmiarowy")] += 1
        if (txt or small) and n[DOP] and len(g1b_ex) < 400: g1b_ex.append((ID, n, body))

def pc(v): return f"{v:.3f}" if v is not None else "—"
out += [f"Książki z zakładkami: {zak_books}/{len(rows)}; profil poziomu 1 zakładek: " + ", ".join(f"{k}: {v}" for k, v in prof.most_common()), "",
        "## Symulacja reguł poziomu (dopasowane nagłówki; średnia książek / łącznie)", "",
        "| reguła | v1 śr. książek | v1 łącznie | v2 śr. książek | v2 łącznie |", "|---|---|---|---|---|"]
for rule in RULES:
    A = agg[rule]
    m = lambda xs: sum(xs) / len(xs) if xs else None
    out.append(f"| {rule} | {pc(m(A['ks_v1']))} | {pc(A['v1'][0] / max(A['v1'][1], 1))} | {pc(m(A['ks_v2']))} | {pc(A['v2'][0] / max(A['v2'][1], 1))} |")

srcs = sorted({s_ for s_, _ in src})
out += ["", "v1 śr. książek wg źródła wzorca:", "", "| reguła | " + " | ".join(f"{s_} ({len(src[(s_, RULES[0])])} ks.)" for s_ in srcs) + " |", "|---|" + "---|" * len(srcs)]
for rule in RULES:
    out.append(f"| {rule[:2]} | " + " | ".join(pc(sum(src[(s_, rule)]) / len(src[(s_, rule)])) if src[(s_, rule)] else "—" for s_ in srcs) + " |")

def q(xs, p):
    s = sorted(xs); return s[min(len(s) - 1, int(p * (len(s) - 1)))] if s else None
out += ["", "## Stopień nagłówka / stopień tekstu wg poziomu wzorca (v2) — progi z danych", "",
        "| poziom | n | p10 | p25 | mediana | p75 | p90 | pogrubione |", "|---|---|---|---|---|---|---|---|"]
for lv in sorted(ratio):
    xs = ratio[lv]; b = bold_share[lv]
    out.append(f"| {lv} | {len(xs)} | " + " | ".join(f"{q(xs, p):.2f}" for p in (0.1, 0.25, 0.5, 0.75, 0.9)) + f" | {b[1] / max(sum(b.values()), 1):.0%} |")

out += ["", "## G2a-1b: nagłówki stylem tekstu książki (bez pogrubienia, wersalików, numeracji)", "",
        "| styl | dobry (zgodny z wzorcem) | nadmiarowy |", "|---|---|---|"]
for cat in ("styl tekstu", "mniejszy niż tekst, bez wyróżnienia", "wyróżniony"):
    out.append(f"| {cat} | {g1b[(cat, 'dobry')]} | {g1b[(cat, 'nadmiarowy')]} |")
out.append(f"| bez stylu (brak wiersza wzorca) | {g1b['bez stylu (brak wiersza wzorca)']} | |")
out += ["", "Dobre nagłówki, które reguła „styl tekstu → akapit” by zgubiła (do 25):", "", "| książka | str. | h | wzorzec | stopień/tekst | zakładka | tekst |", "|---|---|---|---|---|---|---|"]
for ID, n, bd in g1b_ex[:25]:
    out.append(f"| {ID} | {n[P]} | {n[H]} | {n[WZ] or '—'} | {n[SZ]}/{bd} | {n[ZG] or '—'} | {n[T].replace('|', '/')} |")

out += ["", "## Książki (dopasowane nagłówki; zgodność v1/v2 dla R0, R5, R7)", "",
        "| książka | wzorzec | nagł. | dop. | tekst pt | zakładki: głębokość→liczba | R0 | R5 | R7 |", "|---|---|---|---|---|---|---|---|---|"]
for ID, wz, nn, nm, body, zg, rb in per_book:
    f = lambda r: "/".join(f"{x:.2f}" for x in rb[r]) if r in rb else "—"
    out.append(f"| {ID} | {wz} | {nn} | {nm} | {body} | {' '.join(f'{k}→{v}' for k, v in sorted(zg.items())) or '—'} | {f(RULES[0])} | {f(RULES[5])} | {f(RULES[7])} |")
print("\n".join(out))
