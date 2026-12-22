#!/usr/bin/env python3
"""Ocena struktury całej książki: wynik EPUB wobec wzorca (wzorzec.py albo ręczny spis TSV). Etap A planu PLAN-struktura.md.
  python3 ocena_struktury.py <wynik.epub> <wzorzec.json|-> [spis.tsv] > ocena.json
spis.tsv (dla skanów bez warstwy tekstu): „poziom<TAB>strona_pdf<TAB>tytuł” — traktowany jako sprawdzony.
Miary (każda osobno dla książki; „—”, gdy brak wzorca):
  nag_P/R/F1  nagłówki EPUB (h1–h6) wobec wzorca: R na zakładkach (albo drukowanym spisie / ręcznym spisie / typografii),
              P na sumie wzorców (zakładki ∪ spis ∪ nagłówki typograficzne); strona ±1, podobieństwo tytułu ≥ 85
  poziom      zgodność poziomu (h1→1, h2→2, h3+→3) dopasowanych nagłówków; poziom_wzgl — zgodny kierunek zmiany poziomu
  nav_link    % pozycji wzorca, dla których nawigacja EPUB ma pozycję prowadzącą na właściwą stronę
  druk_link   to samo dla drukowanego spisu w treści (p.toc z linkiem); nav_smieci — pozycje nawigacji spoza wzorców
  paginy      % stron (z paginą/numerem we wzorcu), na których pagina albo numer strony został w treści
  paginy2     paginy, miarka v2 (17.12): bez podpisów „Tabela N” oznaczonych we wzorcu jako pagina; częściowe trafienie
              tylko dla paginy ≥ 2 słów i ≥ 12 znaków
  paginy3     na wzorcu dev90: paginy2 bez sprawdzonych błędów i liczb w siatce
  listy2      na wzorcu dev90: F1 v3 bez fałszywych pozycji z reguły wzorca
  paginy_wyj  to samo bez wzorca: krótkie bloki powtarzane na brzegach stron (≥ 3 str. i ≥ 2%)
  listy_P/R/F1, podpisy_P/R/F1  pozycje list / podpisy wzorca wobec li / p.cap (początek tekstu, strona ±1)
  kolejnosc   % wspólnych 4-gramów słów w kolejności wzorca (najdłuższy podciąg rosnący)
  tabele      dla wzorca --tabele: diagnostyka bez tekstu, tab_wykryte i tab_nadmiar
              liczą tabele, tab_komorki_F1 porównuje niepuste komórki z pozycją i scaleniem,
              tab_liczby to udział liczb zachowanych w tej samej komórce (None bez liczb)
  bow_P/R/F1  worek słów całej książki (bez pagin)"""
import hashlib
import sys, re, json, zipfile, posixpath, unicodedata, bisect
from collections import Counter, defaultdict
from lxml import etree
from rapidfuzz import fuzz

XH = "{http://www.w3.org/1999/xhtml}"; EP = "{http://www.idpf.org/2007/ops}type"
BLOCK = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "td", "th", "dt", "dd", "pre"}
LEAD = re.compile(r"^\s*([•●▪■◦▸►▶∙·○□✓✔❖➢➤–—\-*]|\(?\d{1,2}[.)]|\(?[a-z][)]|[ivx]{1,4}[.)])\s*", re.I)
NUMPFX = re.compile(r"^((rozdział|część|chapter|part|r)\s*)?[0-9ivxlc]+([.:][0-9]+)*[.:]?\s+", re.I)


def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def sim(a, b):
    na, nb = norm(a), norm(b)
    if not na or not nb: return 0
    r = fuzz.ratio(na, nb)
    sa, sb = NUMPFX.sub("", na), NUMPFX.sub("", nb)
    if sa and sb: r = max(r, fuzz.ratio(sa, sb))
    if min(len(na), len(nb)) >= 25 and (na.startswith(nb[:25]) or nb.startswith(na[:25])): r = max(r, 88)
    return r


def tabela_epub(el, page):
    cells, busy = [], set()
    rows = el.xpath('./*[local-name()="tr"] | ./*[local-name()="thead" or '
                    'local-name()="tbody" or local-name()="tfoot"]/*[local-name()="tr"]')
    for r, row in enumerate(rows):
        c = 0
        for td in row.xpath('./*[local-name()="td" or local-name()="th"]'):
            while (r, c) in busy:
                c += 1
            def span(key):
                try:
                    return max(1, int(td.get(key, "1")))
                except ValueError:
                    return 1
            w, h = span("colspan"), span("rowspan")
            if td.get("rowspan") == "0":
                h = len(rows)-r
            busy.update((i, j) for i in range(r+1, min(len(rows), r+h))
                        for j in range(c, c+min(w, 1000)))
            parts = []
            for event, x in etree.iterwalk(td, events=("start", "end")):
                if event == "start":
                    if x.tag in (XH+"br", XH+"p", XH+"div"):
                        parts.append(" ")
                    if isinstance(x.tag, str):
                        parts.append(x.text or "")
                elif x is not td:
                    parts.append(x.tail or "")
            cells.append([r, c, w, h, "".join(parts).strip()])
            c += w
    return dict(p=page, komorki=cells)


LICZBA_TAB = re.compile(r"[+−-]?\d+(?:[.,]\d+)*%?")


def miara_tabel(ref, out, bez):
    """Najlepsze pary 1:1 na stronie. Wszystkie mianowniki obejmują też braki."""
    def cells(t):
        return {(r, c): (" ".join(unicodedata.normalize("NFC", s).split()), w, h)
                for r, c, w, h, s in t["komorki"] if s.strip()}

    def signature(grid):
        return " ".join(sorted(s.casefold() for s, _, _ in grid.values()))

    a, b = [cells(t) for t in ref], [cells(t) for t in out]
    sa, sb = list(map(signature, a)), list(map(signature, b))
    pairs, used = {}, set()
    edges = [(fuzz.ratio(sa[i], sb[j]), i, j) for i, t in enumerate(ref)
             for j, u in enumerate(out) if t["p"] == u["p"] and sa[i] and sb[j]]
    for score, i, j in sorted(edges, key=lambda e: -e[0]):
        if score >= 50 and i not in pairs and j not in used:
            pairs[i] = j
            used.add(j)

    details = []
    for i, grid in enumerate(a):
        got = b[pairs[i]] if i in pairs else {}
        hit = nums = correct = 0
        for pos, val in grid.items():
            other = got.get(pos)
            hit += val == other
            expected = Counter(LICZBA_TAB.findall(val[0]))
            actual = Counter(LICZBA_TAB.findall(other[0])) if other else Counter()
            nums += sum(expected.values())
            correct += sum((expected & actual).values())
        details.append(dict(p=ref[i]["p"], nr=i+1, wykryta=i in pairs, zgodne=hit,
                            wz=len(grid), wyj=len(got), liczby=nums, poprawne=correct))
    n = sum(map(len, a)) + sum(map(len, b))
    total = sum(t["liczby"] for t in details)
    return dict(tab_wzorzec=len(a), tab_wykryte=len(pairs), tab_nadmiar=len(b)-len(used),
                tab_komorki_F1=2*sum(t["zgodne"] for t in details)/n if n else None,
                tab_liczby=sum(t["poprawne"] for t in details)/total if total else None,
                tab_bez_siatki=len(bez), tabele=details)


def epub_blocks(path, tables=None):
    z = zipfile.ZipFile(path)
    opf = [n for n in z.namelist() if n.endswith(".opf")][0]; base = posixpath.dirname(opf)
    o = etree.fromstring(z.read(opf)); ns = {"o": "http://www.idpf.org/2007/opf"}
    man = {i.get("id"): (posixpath.join(base, i.get("href")), i.get("properties") or "") for i in o.findall(".//o:manifest/o:item", ns)}
    spine = [man[r.get("idref")][0] for r in o.findall(".//o:spine/o:itemref", ns)]
    navf = [h for h, pr in man.values() if "nav" in pr.split()]
    blocks, ids, first_of = [], {}, {}
    page = 0
    for f in spine:
        if f in navf or f.endswith("cover.xhtml"): continue
        root = etree.fromstring(z.read(f))
        if root.find(f".//{XH}h1[@id='uwagi']") is not None: continue
        first_of[f] = len(blocks)
        for el in root.iter():
            if not isinstance(el.tag, str): continue
            tag = el.tag.replace(XH, "")
            if tables is not None and tag == "table":
                tables.append(tabela_epub(el, page))
            eid = el.get("id")
            if el.get(EP) == "pagebreak" and eid and eid.startswith("pg"):
                try: page = int(eid[2:]) + 1
                except ValueError: pass
                ids[(f, eid)] = len(blocks); continue
            if eid and tag not in BLOCK: ids[(f, eid)] = len(blocks)
            if tag not in BLOCK: continue
            if any(isinstance(d.tag, str) and d.tag.replace(XH, "") in BLOCK for d in el.iterdescendants()): continue
            txt = re.sub(r"\s+", " ", "".join(el.itertext())).strip()
            cls = el.get("class") or ""
            anc = [a.tag.replace(XH, "") if isinstance(a.tag, str) else "" for a in el.iterancestors()]
            kind = ("h" if tag[0] == "h" and tag[1:].isdigit() else "li" if tag == "li" else "cap" if "cap" in cls.split()
                    else "toc" if "toc" in cls.split() else "tab" if tag in ("td", "th") else "fn" if "aside" in anc else "p")
            href = None
            if kind == "toc":
                a = el.find(f".//{XH}a")
                if a is not None and a.get("href"): href = resolve(f, a.get("href"))
            if eid: ids[(f, eid)] = len(blocks)
            for a in el.iterancestors():
                if a.get("id") and (f, a.get("id")) not in ids: ids[(f, a.get("id"))] = len(blocks)
            blocks.append({"k": kind, "lvl": int(tag[1]) if kind == "h" else 0, "t": txt, "p": page, "href": href, "f": f})
    nav = []
    for f in navf:
        root = etree.fromstring(z.read(f))
        for n in root.iter(f"{XH}nav"):
            if n.get(EP) != "toc": continue
            def walk(ol, d):
                for li in ol.findall(f"{XH}li"):
                    a = li.find(f"{XH}a")
                    if a is not None: nav.append({"t": "".join(a.itertext()).strip(), "lvl": d, "href": resolve(f, a.get("href"))})
                    for sub in li.findall(f"{XH}ol"): walk(sub, d + 1)
            for ol in n.findall(f"{XH}ol"): walk(ol, 1)
    def target(h):
        if not h: return None
        f, frag = h
        if frag and (f, frag) in ids: return min(ids[(f, frag)], len(blocks) - 1)
        return first_of.get(f)
    for b in blocks:
        b["cel"] = target(b.pop("href"))
    for e in nav: e["cel"] = target(e.pop("href"))
    return blocks, nav


def resolve(cur, href):
    if href.startswith("#"): return (cur, href[1:])
    p, _, frag = href.partition("#")
    return (posixpath.normpath(posixpath.join(posixpath.dirname(cur), p)), frag or None)


def prf(tp_p, n_out, tp_r, n_ref):
    P = tp_p / n_out if n_out else None; R = tp_r / n_ref if n_ref else None
    F = 2 * P * R / (P + R) if P is not None and R is not None and P + R > 0 else (0.0 if P is not None and R is not None else None)
    return P, R, F


def lis_len(seq):
    t = []
    for x in seq:
        i = bisect.bisect_left(t, x)
        if i == len(t): t.append(x)
        else: t[i] = x
    return len(t)


def words(s): return [w for w in re.findall(r"[^\W\d_]{2,}", unicodedata.normalize("NFKC", s).lower())]


CAPREF = re.compile(r"^(tabela|tab|rys|rycina|ryc|wykres|schemat|fot|table|figure|fig)\s*\d")

# #90. Sprawdzone w PDF w #79, bez cytatów. Identyfikator, strona od 1, SHA-256 norm(t).
WYJATKI_PAGIN = {
    ("B308_pl", 36, "85290ce1069017d8"),
    ("B308_pl", 94, "85290ce1069017d8"),
    ("B308_pl", 130, "85290ce1069017d8"),
    ("B308_pl", 148, "85290ce1069017d8"),
    ("B508_pl", 118, "4528456d17348d0d"),
    ("B508_pl", 130, "4528456d17348d0d"),
    ("B508_pl", 141, "4528456d17348d0d"),
    ("B508_pl", 156, "4528456d17348d0d"),
    ("B606_pl", 29, "62e795954a95cd1b"),
}


def powod_pomijania(w, pi, l):
    if not l.get("sprawdzone5"):
        return None
    t = norm(l["t"])
    if l.get("b") and l.get("sz", 0) >= 1.15*w["body"]:
        return "nagłówek"
    if re.match(r"^(źródł[oa]|source[s]?)\b", t):
        return "źródło"
    if (w["dev90"], pi, hashlib.sha256(t.encode()).hexdigest()[:16]) in WYJATKI_PAGIN:
        return "wyjątek"
    return None


def trafienie3(w, pi, pg, bloki):
    """Strona jak w paginy2. Nie pomijaj kolejnej paginy po wykluczeniu pierwszej."""
    komorki = Counter(norm(l["t"]) for l in pg if l.get("siatka"))
    for l in pg:
        if l["role"] not in ("pagina", "numer"):
            continue
        r = norm(l["t"])
        if not r or CAPREF.match(r) or powod_pomijania(w, pi, l):
            continue
        liczba = r.replace(" ", "").isdigit()
        fragment = not liczba and not re.fullmatch("[ivxlcdm]+", r) and len(r) >= 12 and " " in r
        w_tabeli = 0
        for rodzaj, tekst in bloki:
            if liczba and rodzaj == "tab" and tekst == r:
                w_tabeli += 1
            elif tekst == r or (fragment and (tekst.startswith(r+" ") or tekst.endswith(" "+r))):
                return True
        if w_tabeli > komorki[r]:
            return True
    return False


def listy_v3(nr, no, f1):
    if nr == 0:
        return None, "nadmiar" if no else "brak"
    return (f1, "pomiar") if no else (0.0, "pominięte")


def main(epub, wzf, spis_tsv=None):
    W = None
    if wzf != "-":
        with open(wzf, encoding="utf-8") as src:
            W = json.load(src)
    tables = []
    B, NAV = epub_blocks(epub, tables if W and "tabele" in W else None)
    npg = W["strony"] if W else max([b["p"] for b in B] + [1])
    res = {"epub": epub, "stron": npg, "bloki": len(B), "nav": len(NAV)}
    by_page = defaultdict(list)
    for i, b in enumerate(B): by_page[b["p"]].append(i)
    near = lambda p: [i for q in (p - 1, p, p + 1) for i in by_page.get(q, [])]
    # ---- wzorce nagłówków
    R, A = [], []
    if spis_tsv:
        for ln in open(spis_tsv, encoding="utf-8"):
            c = ln.rstrip("\n").split("\t")
            if len(c) >= 3 and c[1].strip().isdigit(): R.append({"t": c[2], "lvl": min(3, int(c[0])), "p": int(c[1])})
        res["wzorzec"] = "spis ręczny"
    elif W:
        zk = [{"t": o["t"], "lvl": o["lvl"], "p": o["p_txt"], "d": o.get("depth")} for o in W["zakladki"] if o.get("ok")]
        sp = [{"t": e["t"], "lvl": e["lvl"], "p": e["p"]} for e in W["spis"] if e.get("ok")]
        typ = [{"t": l["t"], "lvl": l.get("lvl", 3), "p": i + 1} for i, pg in enumerate(W["strony_wiersze"]) for l in pg if l["role"] == "nag"]
        R, res["wzorzec"] = (zk, "zakładki") if len(zk) >= 5 else (sp, "spis drukowany") if len(sp) >= 5 else (typ, "typografia")
        A = zk + sp + typ
    A = A + R
    Ap = defaultdict(list)
    for a in A: Ap[a["p"]].append(a)
    H = [i for i, b in enumerate(B) if b["k"] == "h"]
    hl = lambda i: min(3, B[i]["lvl"])
    used = set(); matched = []; split = 0
    for r in sorted(R, key=lambda r: r["p"]):
        best, bi, bj = 0, None, None
        cand = [i for i in near(r["p"]) if B[i]["k"] == "h" and i not in used]
        for i in cand:
            s = sim(r["t"], B[i]["t"])
            if s > best: best, bi, bj = s, i, None
            j = i + 1
            if j < len(B) and B[j]["k"] == "h" and j not in used and B[j]["p"] == B[i]["p"]:
                s2 = sim(r["t"], B[i]["t"] + " " + B[j]["t"])
                if s2 > best + 3: best, bi, bj = s2, i, j
        if best >= 85:
            used.add(bi); matched.append((r, bi))
            if bj is not None: used.add(bj); split += 1
    okH = 0
    for i in H:
        if i in used: okH += 1; continue
        t = norm(B[i]["t"])
        if any(sim(a["t"], B[i]["t"]) >= 85 or (len(t) >= 8 and t in norm(a["t"])) for q in (B[i]["p"] - 1, B[i]["p"], B[i]["p"] + 1) for a in Ap.get(q, [])): okH += 1
    if R:
        P_, R_, F_ = prf(okH, len(H), len(matched), len(R))
        res.update(nag_P=P_, nag_R=R_, nag_F1=F_, nag_wzorzec=len(R), nag_wyj=len(H), nag_rozbite=split)
        if matched:
            res["poziom"] = sum(1 for r, i in matched if r["lvl"] == hl(i)) / len(matched)
            pr = [(r["lvl"], hl(i)) for r, i in sorted(matched, key=lambda m: m[1])]
            if len(pr) > 1:
                sg = lambda x: (x > 0) - (x < 0)
                res["poziom_wzgl"] = sum(1 for a, b in zip(pr, pr[1:]) if sg(b[0] - a[0]) == sg(b[1] - a[1])) / (len(pr) - 1)
    else:
        res.update(nag_wyj=len(H))
    # ---- G1 (PLAN-przelom.md, 16.12): diagnostyka miarki nagłówków — nie zmienia miar powyżej
    try:
        if R and W:
            SW = W.get("strony_wiersze") or []
            def wz_line(t, p):
                best = (0, None)
                for q in (p - 1, p, p + 1):
                    if 1 <= q <= len(SW):
                        for l in SW[q - 1]:
                            s_ = sim(t, l.get("t", ""))
                            if s_ > best[0]: best = (s_, l)
                return best
            fp = []
            for i in H:
                if i in used: continue
                t = norm(B[i]["t"])
                if any(sim(a["t"], B[i]["t"]) >= 85 or (len(t) >= 8 and t in norm(a["t"])) for q in (B[i]["p"] - 1, B[i]["p"], B[i]["p"] + 1) for a in Ap.get(q, [])): continue
                s_, l = wz_line(B[i]["t"], B[i]["p"])
                fp.append({"t": B[i]["t"][:90], "p": B[i]["p"], "h": B[i]["lvl"], "num": bool(NUMPFX.match(B[i]["t"] + " ")),
                           "wz_rola": (l or {}).get("role") if s_ >= 70 else None, "wz_sim": round(s_), "wz_b": (l or {}).get("b") if s_ >= 70 else None,
                           "wz_sz": (l or {}).get("sz") if s_ >= 70 else None})
            mu = {id(r) for r, _ in matched}
            fn = [{"t": r["t"][:90], "p": r["p"], "lvl": r["lvl"]} for r in R if id(r) not in mu]
            mac = Counter(f"{r['lvl']}>{hl(i)}" for r, i in matched)
            shift = {k: (sum(1 for r, i in matched if r["lvl"] == max(1, min(3, hl(i) + k))) / len(matched)) for k in (-2, -1, 0, 1, 2)} if matched else {}
            body = Counter(round(l["sz"]) for pg in SW for l in pg if l.get("role") == "tekst" and l.get("sz"))
            res["g1"] = {"fp_n": len(fp), "fp": fp[:60], "fn_n": len(fn), "fn": fn[:30], "poziom_macierz": dict(mac),
                         "poziom_przesuniecie": shift, "body_sz": body.most_common(1)[0][0] if body else None}
    except Exception as e:
        res["g1_blad"] = repr(e)[:200]
    # ---- G2 (PLAN-przelom.md, 16.12, G2a-1b + G2a-2 krok 3): surowe dane grup stylów nagłówków i zakładek — nie zmienia miar.
    # Na nagłówek EPUB: h, poziom wzorca (gdy dopasowany), styl wiersza we wzorcu (stopień, pogrubienie), wersaliki, numeracja,
    # zakładka (głębokość) o tym tytule. Analiza i symulacje reguł: g2.py (bez ponownego przebiegu aplikacji).
    try:
        if W:
            SW = W.get("strony_wiersze") or []
            ref_of = {i: r for r, i in matched}
            zk_ok = [o for o in W.get("zakladki", []) if o.get("ok")]
            zp = defaultdict(list)
            for o in zk_ok: zp[o["p_txt"]].append(o)
            def caps(t):
                l = [c for c in t if c.isalpha()]
                return len(l) >= 3 and all(c.isupper() for c in l)
            hs = []
            for i in H:
                t = B[i]["t"]; p = B[i]["p"]
                best = (0, None)
                for q in (p - 1, p, p + 1):
                    if 1 <= q <= len(SW):
                        for l in SW[q - 1]:
                            s_ = sim(t, l.get("t", ""))
                            if s_ > best[0]: best = (s_, l)
                l = best[1] if best[0] >= 70 else None
                zd = None
                for q in (p - 1, p, p + 1):
                    for o in zp.get(q, []):
                        if sim(o["t"], t) >= 85: zd = o["depth"]; break
                    if zd: break
                r = ref_of.get(i)
                tn = norm(t)
                ok = i in used or any(sim(a["t"], t) >= 85 or (len(tn) >= 8 and tn in norm(a["t"])) for q in (p - 1, p, p + 1) for a in Ap.get(q, []))
                hs.append([B[i]["lvl"], (r.get("d") or r["lvl"]) if r else None, 2 if i in used else int(ok), l["sz"] if l else None, int(bool(l and l.get("b"))),
                           int(caps(t)), int(bool(NUMPFX.match(t + " "))), zd, (l or {}).get("role"), p, t[:60]])
            # styl tekstu i wszystkich wierszy książki (stopień 0,5 pt + pogrubienie) z liczbą znaków — „rzadki styl”
            st_ = Counter()
            for pg in SW:
                for l in pg:
                    if l.get("sz"): st_[f"{round(l['sz'] * 2) / 2}|{int(bool(l.get('b')))}"] += len(l.get("t", ""))
            res["g2"] = {"pola": "h,wz_poziom(zakładki: głębokość bez obcięcia do 3),dop(2 dopasowany do wzorca, 1 zgodny z innym źródłem, 0 nadmiarowy),sz,b,caps,num,zak_gl,wz_rola,p,t", "nag": hs, "body": W.get("body"),
                         "zak_gl": dict(Counter(o["depth"] for o in zk_ok)), "zak_gl_wszystkie": dict(Counter(o["depth"] for o in W.get("zakladki", []))),
                         "style": dict(st_.most_common(40)), "wzorzec": res.get("wzorzec")}
    except Exception as e:
        res["g2_blad"] = repr(e)[:200]

    # ---- linki spisu (nawigacja i drukowany spis w treści)
    def link_rate(entries):
        if not R: return None
        if not entries: return 0.0
        used_e = set(); ok = 0
        for r in R:
            best, be = 0, None
            for k, e in enumerate(entries):
                if k in used_e: continue
                s = sim(r["t"], e["t"])
                if s > best: best, be = s, k
            if best < 85: continue
            used_e.add(be); c = entries[be]["cel"]
            if c is None: continue
            tp = B[c]["p"]
            if tp == r["p"] or (abs(tp - r["p"]) <= 1 and any(sim(r["t"], B[x]["t"]) >= 70 for x in range(c, min(c + 3, len(B))))): ok += 1
        return ok / len(R)
    res["nav_link"] = link_rate(NAV)
    toc = [{"t": b["t"], "cel": b["cel"]} for b in B if b["k"] == "toc" and b["cel"] is not None]
    res["druk_toc_wyj"] = sum(1 for b in B if b["k"] == "toc")
    has_printed = bool(spis_tsv) or (W and len(W["spis"]) >= 5)
    res["druk_link"] = link_rate(toc) if has_printed else None
    if A:
        res["nav_smieci"] = sum(1 for e in NAV if not any(sim(e["t"], a["t"]) >= 70 for a in A))

    # ---- paginy
    def bt(i): return norm(B[i]["t"])
    if W:
        pages_with, left = 0, 0
        for pi, pg in enumerate(W["strony_wiersze"], 1):
            refs = [norm(l["t"]) for l in pg if l["role"] in ("pagina", "numer")]
            refs = [r for r in refs if r]
            if not refs: continue
            pages_with += 1
            outs = [bt(i) for i in by_page.get(pi, [])]
            hit = False
            for r in refs:
                isnum = r.replace(" ", "").isdigit() or re.fullmatch(r"[ivxlcdm]+", r)
                for o in outs:
                    if o == r or (not isnum and len(r) >= 4 and (o.startswith(r + " ") or o.endswith(" " + r))): hit = True; break
                if hit: break
            left += hit
        res["paginy"] = left / pages_with if pages_with else None
        # miarka v2 (17.12): wzorzec oznacza czasem podpis tabeli jako paginę („Tabela 2” nad tabelą, B305/B606/B708),
        # a jednowyrazowa pagina („czynności”) trafiała w koniec dowolnego długiego akapitu (B502/B501/B708).
        # v2: bez wierszy-podpisów; dopasowanie częściowe tylko dla paginy ≥ 2 słów i ≥ 12 znaków.
        pw2, left2, left3 = 0, 0, 0
        for pi, pg in enumerate(W["strony_wiersze"], 1):
            refs = [norm(l["t"]) for l in pg if l["role"] in ("pagina", "numer")]
            refs = [r for r in refs if r and not CAPREF.match(r)]
            if not refs: continue
            pw2 += 1
            outs = [bt(i) for i in by_page.get(pi, [])]
            hit = False
            for r in refs:
                isnum = r.replace(" ", "").isdigit() or re.fullmatch(r"[ivxlcdm]+", r)
                part = not isnum and len(r) >= 12 and " " in r
                if any(o == r or (part and (o.startswith(r + " ") or o.endswith(" " + r))) for o in outs): hit = True; break
            left2 += hit
            if W.get("dev90"):
                left3 += trafienie3(W, pi, pg, [(B[i]["k"], bt(i)) for i in by_page.get(pi, [])])
        if W.get("dev90"):
            res["paginy3"] = left3 / pw2 if pw2 else None
        res["paginy2"] = left2 / pw2 if pw2 else None
    edge = defaultdict(set)
    for p, ii in by_page.items():
        for i in ii[:2] + ii[-2:]:
            k = re.sub(r"\d+", "#", bt(i))
            if k and len(k.split()) <= 8 and B[i]["k"] not in ("toc", "cap", "tab", "fn"): edge[k].add(p)
    rep = {k for k, s in edge.items() if len(s) >= max(3, 0.02 * npg)}
    lp = {p for k in rep for p in edge[k]}
    res["paginy_wyj"] = len(lp) / npg if npg else None
    res["paginy_wyj_przyklady"] = sorted(rep, key=lambda k: -len(edge[k]))[:3]

    # ---- listy i podpisy
    def items(role, kind, nowa=False):
        if not W: return
        ref = [(i + 1, LEAD.sub("", l["t"])) for i, pg in enumerate(W["strony_wiersze"]) for l in pg if l["role"] == role and not (nowa and l.get("rola2") == "tekst")]
        ref = [(p, " ".join(norm(t).split()[:5])) for p, t in ref]
        ref = [(p, t) for p, t in ref if len(t) >= 4]
        start = lambda i: " ".join(norm(LEAD.sub("", B[i]["t"])).split()[:5])
        tpR = 0
        for p, t in ref:
            for i in near(p):
                s = start(i)
                if s and (s.startswith(t) or t.startswith(s) and len(s) >= 8):
                    tpR += B[i]["k"] == kind; break
        outs = [i for i, b in enumerate(B) if b["k"] == kind]
        refp = defaultdict(list)
        for p, t in ref: refp[p].append(t)
        tpP = sum(1 for i in outs if any((start(i).startswith(t) or (t.startswith(start(i)) and len(start(i)) >= 8)) for q in (B[i]["p"] - 1, B[i]["p"], B[i]["p"] + 1) for t in refp.get(q, [])))
        return prf(tpP, len(outs), tpR, len(ref)), len(ref), len(outs)
    for role, kind, nm in (("lista", "li", "listy"), ("podpis", "cap", "podpisy")):
        r = items(role, kind)
        if r:
            (P_, R_, F_), nr, no = r
            if role == "lista":
                res["listy_F1_v3"], res["listy_stan"] = listy_v3(nr, no, F_)
                if W.get("dev90"):
                    (p2, r2, f2), n2, _ = items(role, kind, nowa=True)
                    res["listy2"], res["listy2_stan"] = listy_v3(n2, no, f2)
                    res.update(listy2_P=p2, listy2_R=r2, listy2_wzorzec=n2)
            res.update({f"{nm}_P": P_, f"{nm}_R": R_, f"{nm}_F1": F_, f"{nm}_wzorzec": nr, f"{nm}_wyj": no})

    # ---- worek słów i kolejność czytania
    out_w = [w for b in B for w in words(b["t"])]
    if W:
        # przeniesienia: „ewolu-” + „cyjna” → „ewolucyjna” (wynik łączy wyrazy, wzorzec ma wiersze)
        txt = []
        for pg in W["strony_wiersze"]:
            for l in pg:
                if l["role"] in ("pagina", "numer"): continue
                t = l["t"].strip()
                if txt and re.search(r"[^\W\d_][-‐¬\u00ad]$", txt[-1]) and t[:1].islower(): txt[-1] = txt[-1][:-1] + t
                else: txt.append(t)
        ref_w = [w for t in txt for w in words(t)]
        cr, co = Counter(ref_w), Counter(out_w); inter = sum((cr & co).values())
        P_, R_, F_ = prf(inter, sum(co.values()), inter, sum(cr.values()))
        res.update(bow_P=P_, bow_R=R_, bow_F1=F_)
        g = lambda ws: [tuple(ws[i:i + 4]) for i in range(len(ws) - 3)]
        gr, go = g(ref_w), g(out_w)
        cgr, cgo = Counter(gr), Counter(go)
        pos_o = {x: i for i, x in enumerate(go) if cgo[x] == 1}
        seq = [pos_o[x] for x in gr if cgr[x] == 1 and x in pos_o]
        res["kolejnosc"] = lis_len(seq) / len(seq) if seq else None
    res["slowa_wyj"] = len(out_w)
    if W and "tabele" in W:
        res.update(miara_tabel(W["tabele"], tables, W.get("bez_siatki", [])))
    return res


if __name__ == "__main__":
    r = main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}, ensure_ascii=False))
