#!/usr/bin/env python3
"""G2b: wzorzec ról wierszy PDF z EPUB tej samej książki (prawda o strukturze zamiast zgadywania z typografii).
  python3 wzorzec_epub.py <katalog dok.> <wzorzec.json> <katalog wzorzec.py>     (etap_b.sh: dokument z ID.epub)
  python3 wzorzec_epub.py --test                                                   (testy syntetyczne)
Krok 1: wzorzec.py na PDF (geometria wierszy, paginy/numery na brzegu, drukowany spis) — ten sam format dla etykiety.py.
Krok 2: EPUB → bloki w kolejności spine (h1–h6 / klasy nagłówków, li, figcaption/caption, reszta = tekst); nav pominięty.
Krok 3: dopasowanie strumieni znaków (litery i cyfry, małe; dzielenie wyrazów i ligatury znikają): kotwice = k-gramy
        unikalne w obu strumieniach, najdłuższy rosnący podciąg (jak patience diff), rozszerzanie kotwic, luki
        < 4000 znaków dopasowuje difflib. Wiersz PDF należy do bloku, gdy ≥ 50% jego znaków ma dopasowanie (głosowanie);
        drugi przebieg: niedopasowany wiersz ≥ 24 znaków wyszukany jako jedyne wystąpienie w EPUB (przypisy, ramki
        przeniesione poza kolejność).
Role: nag + lvl (ranga poziomu h w książce, 1–3), lista (pierwszy wiersz li), podpis (pierwszy wiersz podpisu), tekst.
Wiersz bez odpowiednika: pagina/numer z wzorzec.py zostaje; na brzegu strony → pagina/numer; reszta „brak” (pomijany
w treningu — nie zgadujemy). Zakładki PDF wyłączone (poziomy z EPUB są dokładniejsze; etykiety.py nadpisałaby je).
Pokrycie = dopasowane wiersze / wiersze poza brzegiem; < MIN_POKRYCIE (0,8) → wzorzec nie powstaje (inny tekst, inne
wydanie, skan bez warstwy) i dokument wypada z danych."""
import sys, os, re, json, zipfile, posixpath, difflib, unicodedata, bisect, tempfile
from collections import Counter, defaultdict
from html.parser import HTMLParser

MIN_POKRYCIE = float(os.environ.get("MIN_POKRYCIE", "0.8"))
K = 14
BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "figcaption", "caption", "td", "th", "blockquote", "pre",
         "dt", "dd", "section", "article", "aside", "header", "footer", "table", "tr", "ul", "ol", "dl", "figure", "body",
         "nav", "hr", "br_block"}
SKIP = {"script", "style", "head", "title", "svg", "math"}
HCLS = re.compile(r"(?:^|[\s_-])(?:h([1-6])|title\d?|tytul|heading|naglowek|nagłówek|chapter-?title|section-?title|"
                  r"part-?title|subtitle|podtytul|head)(?:$|[\s_-]|\d)", re.I)
CAPCLS = re.compile(r"caption|podpis|figure-?title|fig-?cap|legend|(?:^|\s)cap(?:$|\s)", re.I)   # „cap” = podpis w EPUB aplikacji
LICLS = re.compile(r"(?:^|[\s_-])(?:li|list-?item|bullet|item)(?:$|[\s_-]|\d)", re.I)
CID = re.compile(r"\(cid:\d+\)")
PAGENUM = re.compile(r"^\s*[\[(]?(\d{1,4}|[ivxlcdm]{1,7})[\])]?\s*$", re.I)


def chars(s):
    """strumień porównania: litery i cyfry, małe (NFKC: ligatury → litery); reszta (spacje, łączniki, znaki) znika"""
    s = unicodedata.normalize("NFKC", CID.sub("\x00", s)).lower()   # (cid:N): glif bez mapy Unicode (WL: „j”) → znak-dżoker
    return "".join(c for c in s if c.isalnum() or c == "\x00")


class _Blocks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []; self.stack = []; self.skip = 0; self.cur = None

    def _open(self, tag, a):
        cls = (a.get("class") or "") + " " + (a.get("epub:type") or "") + " " + (a.get("role") or "")
        typ = "tekst"; lvl = 0
        if re.fullmatch(r"h[1-6]", tag): typ, lvl = "nag", int(tag[1])
        elif tag == "li": typ = "lista"
        elif tag in ("figcaption", "caption"): typ = "podpis"
        elif tag in ("p", "div"):
            m = HCLS.search(cls)
            if CAPCLS.search(cls): typ = "podpis"   # przed nagłówkiem: „figure-title” to podpis
            elif m and not re.search(r"(?:^|\s)(?:toc|spis|nav|footnote|przypis)|page|wrap|container|box", cls, re.I):
                typ, lvl = "nagk", int(m.group(1) or 0)   # nagłówek z klasy: przyjęty, gdy krótki (koniec bloku)
            elif LICLS.search(cls): typ = "lista"
        # dziecko-blok wewnątrz nagłówka/podpisu/li dziedziczy rolę (np. <h2><span class=num>…</span><br/>Tytuł</h2>)
        par = next((b for b in reversed(self.stack) if b), None)
        # (nagłówek z klasy „nagk” nie dziedziczy się: WL <div class="title-page"> obejmuje całą stronę tytułową)
        if par is not None and par["typ"] in ("nag", "lista", "podpis") and typ == "tekst": typ, lvl = par["typ"], par["lvl"]
        b = {"typ": typ, "lvl": lvl, "t": ""}
        self.out.append(b); return b

    def handle_starttag(self, tag, attrs):
        tag = tag.lower(); a = {k.lower(): (v or "") for k, v in attrs}
        if tag in SKIP: self.skip += 1; self.stack.append(None); return
        if tag in ("br", "hr", "img", "meta", "link"):
            if self.cur is not None: self.cur["t"] += " "
            return
        if tag in BLOCK and not self.skip:
            self.cur = self._open(tag, a); self.stack.append(self.cur)
        else: self.stack.append(False)

    def handle_startendtag(self, tag, attrs): self.handle_starttag(tag, attrs) if tag.lower() in ("br", "hr", "img") else None

    def handle_endtag(self, tag):
        tag = tag.lower()
        if not self.stack or tag in ("br", "hr", "img", "meta", "link"): return
        x = self.stack.pop()
        if x is None: self.skip = max(0, self.skip - 1)
        if x:   # zamknięty blok: tekst trafia do najbliższego otwartego bloku-rodzica (tekst po <div>…</div> w <p>)
            par = [b for b in self.stack if b]
            self.cur = par[-1] if par else None
            if self.cur is not None and self.cur["typ"] == x["typ"] and self.cur["lvl"] == x["lvl"] and x["typ"] != "tekst":
                pass

    def handle_data(self, d):
        if self.skip or self.cur is None: return
        self.cur["t"] += d


def _xml_attr(xml, tag, attr):
    return re.findall(rf"<(?:\w+:)?{tag}\b[^>]*?\b{attr}\s*=\s*[\"']([^\"']+)[\"']", xml)


def epub_blocks(path):
    """bloki EPUB w kolejności spine (bez nav/ncx); zwraca listę {typ, lvl, t}"""
    z = zipfile.ZipFile(path)
    cont = z.read("META-INF/container.xml").decode("utf-8", "replace")
    opf = _xml_attr(cont, "rootfile", "full-path")[0]
    ox = z.read(opf).decode("utf-8", "replace"); base = posixpath.dirname(opf)
    man = {}
    for m in re.finditer(r"<(?:\w+:)?item\b([^>]*)>", ox):
        at = dict((k.lower(), v) for k, v in re.findall(r"([\w:-]+)\s*=\s*[\"']([^\"']*)[\"']", m.group(1)))
        if "id" in at and "href" in at: man[at["id"]] = at
    spine = re.findall(r"<(?:\w+:)?itemref\b[^>]*?\bidref\s*=\s*[\"']([^\"']+)[\"']", ox)
    names = set(z.namelist()); out = []
    for idr in spine:
        it = man.get(idr)
        if not it or "nav" in it.get("properties", "") or "xml" not in it.get("media-type", "html"): continue
        from urllib.parse import unquote
        fn = posixpath.normpath(posixpath.join(base, unquote(it["href"].split("#")[0])))
        if fn not in names: continue
        html = z.read(fn).decode("utf-8", "replace")
        if re.search(r"epub:type\s*=\s*[\"'][^\"']*\btoc\b", html) and len(re.findall(r"<a\b", html)) > 5: continue
        p = _Blocks(); p.feed(html); p.close()
        out += [b for b in p.out if b["t"].strip()]
    for b in out:
        b["t"] = re.sub(r"\s+", " ", b["t"]).strip()
        if b["typ"] == "nagk":   # nagłówek z klasy: tylko krótki wiersz (≤ 160 znaków, ≤ 20 słów)
            b["typ"] = "nag" if len(b["t"]) <= 160 and len(b["t"].split()) <= 20 else "tekst"
            if not b["lvl"]: b["lvl"] = 2
    return out


def _lis(pairs):
    """najdłuższy podciąg rosnący w obu współrzędnych (pairs posortowane po pierwszej)"""
    tails = []; tidx = []; prev = [-1] * len(pairs)
    for i, (_, e) in enumerate(pairs):
        j = bisect.bisect_left(tails, e)
        if j == len(tails): tails.append(e); tidx.append(i)
        else: tails[j] = e; tidx[j] = i
        prev[i] = tidx[j - 1] if j else -1
    res = []; i = tidx[-1] if tidx else -1
    while i >= 0: res.append(pairs[i]); i = prev[i]
    return res[::-1]


def align(P, E):
    """mapa pozycja P → pozycja E (−1 = brak): patience diff na znakach — kotwice = k-gramy unikalne w obu odcinkach,
    LIS, rozszerzanie; rekurencja w lukach z k malejącym (14 → 10 → 7: tekst powtarzalny ma unikalne k-gramy dopiero
    lokalnie), małe luki (< 4000 znaków) — difflib"""
    m = [-1] * len(P)

    def uniq(S, a, b, k):
        c = {}
        for i in range(a, b - k + 1):
            g = S[i:i + k]; c[g] = -1 if g in c else i
        return c

    def rec(p0, p1, e0, e1, ks):
        if p1 - p0 < 3 or e1 - e0 < 3: return
        if max(p1 - p0, e1 - e0) <= 4000 or not ks:
            if max(p1 - p0, e1 - e0) > 20000: return
            sm = difflib.SequenceMatcher(None, P[p0:p1], E[e0:e1], autojunk=False)
            for x, y, n in sm.get_matching_blocks():
                if n >= 3:
                    for d in range(n): m[p0 + x + d] = e0 + y + d
            return
        k = ks[0]; up, ue = uniq(P, p0, p1, k), uniq(E, e0, e1, k)
        pairs = sorted((i, ue[g]) for g, i in up.items() if i >= 0 and ue.get(g, -1) >= 0)
        del up, ue
        anch = []
        for pi, ei in _lis(pairs):
            if m[pi] >= 0: continue
            x, y = pi, ei
            while x > p0 and y > e0 and m[x - 1] < 0 and P[x - 1] == E[y - 1]: x -= 1; y -= 1
            sx, sy = x, y
            while x < p1 and y < e1 and P[x] == E[y] and m[x] < 0: m[x] = y; x += 1; y += 1
            anch.append((sx, x, sy, y))
        if not anch: rec(p0, p1, e0, e1, ks[1:]); return
        prev = (p0, e0)
        for sx, x, sy, y in anch:
            if sx >= prev[0] and sy >= prev[1]: rec(prev[0], sx, prev[1], sy, ks[1:])
            prev = (max(prev[0], x), max(prev[1], y))
        rec(prev[0], p1, prev[1], e1, ks[1:])
    sys.setrecursionlimit(10000)
    rec(0, len(P), 0, len(E), [K, 10, 7])
    return m


def etykiety_z_epub(W, blocks):
    """nadaje role wierszom W["strony_wiersze"] z bloków EPUB; zwraca statystyki"""
    E = []; eb = []; bstart = {}
    for bi, b in enumerate(blocks):
        c = chars(b["t"]); bstart[bi] = len(E); E.extend(c); eb.extend([bi] * len(c))
    E = "".join(E)
    P = []; pl = []; L = []
    for pi, page in enumerate(W["strony_wiersze"]):
        for li, l in enumerate(page):
            c = chars(l["t"]); L.append((pi, li)); P.append(c); pl.extend([len(L) - 1] * len(c))
    Ps = "".join(P)
    m = align(Ps, E) if Ps and E else [-1] * len(Ps)
    votes = defaultdict(Counter); hit = Counter(); pos = defaultdict(list)
    for i, e in enumerate(m):
        if e >= 0: k = pl[i]; votes[k][eb[e]] += 1; hit[k] += 1; pos[k].append(e)
    mpos = {k: sorted(v)[len(v) // 2] for k, v in pos.items() if len(v) >= 0.5 * len(P[k])}
    hlv = sorted({b["lvl"] for b in blocks if b["typ"] == "nag"})
    rank = {v: min(3, i + 1) for i, v in enumerate(hlv)}
    G = W["strony_wiersze"]; st = Counter(); A = [None] * len(L); SEQ = set()

    def jedyne(q):
        """pozycja jedynego wystąpienia q w E (dżoker \\x00 = dowolny znak) albo None"""
        if "\x00" not in q: return E.find(q) if E.count(q) == 1 else None
        rx = re.compile(".".join(re.escape(x) for x in q.split("\x00")))
        f = [mm.start() for _, mm in zip(range(2), rx.finditer(E))]
        return f[0] if len(f) == 1 else None
    # 1: większość znaków wiersza dopasowana; wiersz długi — jedyne wystąpienie w EPUB; krótki — w oknie wokół sąsiadów
    for k, (pi, li) in enumerate(L):
        n = len(P[k])
        q = P[k].lstrip("0123456789")   # przypis: „¹słowo — objaśnienie” (numer przypisu nie występuje w tekście przypisu EPUB)
        if n and hit[k] >= 0.5 * n: A[k] = votes[k].most_common(1)[0][0]; SEQ.add(k)
        elif len(q) >= 24 and (f := jedyne(q)) is not None: A[k] = eb[f]; st["drugi_przebieg"] += 1
        elif n >= 3:   # krótki fragment poza kolejnością (pdfminer dzieli wiersz justowany)
            ctx = [mpos[j] for j in range(max(0, k - 4), min(len(L), k + 5)) if j != k and mpos.get(j) is not None and L[j][0] == pi]
            if ctx:
                lo, hi = max(0, min(ctx) - 1500), min(len(E), max(ctx) + 1500); w = E[lo:hi]; f = w.find(P[k])
                if f >= 0 and w.find(P[k], f + 1) < 0: A[k] = eb[lo + f]; st["okno"] += 1
    # 2: fragment tego samego wiersza wizualnego (ta sama wysokość na stronie) — blok sąsiada, gdy tekst jest w tym bloku
    row = defaultdict(list)
    for k, (pi, li) in enumerate(L): row[pi].append(k)
    for pi, ks in row.items():
        for k in ks:
            if A[k] is not None or len(P[k]) < 2: continue
            l = G[pi][L[k][1]]; hh = max(2.0, l["bot"] - l["top"])
            cand = Counter(A[j] for j in ks if A[j] is not None and abs(G[pi][L[j][1]]["top"] - l["top"]) < 0.5 * hh)
            for bi, _ in cand.most_common(2):
                for bj in (bi, bi + 1, bi - 1):
                    if 0 <= bj < len(blocks) and P[k] in chars(blocks[bj]["t"]): A[k] = bj; st["wiersz"] += 1; break
                if A[k] is not None: break
    # 3: wiersz złożony z nieciągłych kawałków (wzorzec.py skleja wiersze nagłówka, środek bywa osobnym fragmentem) albo
    #    krótki wiersz: każde słowo w kolejności w bloku sąsiada ze strony (±6 wierszy, bloki ±1)
    for k, (pi, li) in enumerate(L):
        if A[k] is not None or len(P[k]) < 2: continue
        ws = [chars(w) for w in G[pi][li]["t"].split()]; ws = [w for w in ws if w]
        cand = []
        for j in range(max(0, k - 6), min(len(L), k + 7)):
            if A[j] is not None and L[j][0] == pi:
                for bj in (A[j], A[j] + 1, A[j] - 1):
                    if 0 <= bj < len(blocks) and bj not in cand: cand.append(bj)
        for bj in cand:
            t = chars(blocks[bj]["t"]); o = 0
            for w in ws:
                o = t.find(w, o)
                if o < 0: break
                o += len(w)
            if o >= 0: A[k] = bj; st["kawalki"] += 1; break
    # brzeg strony: tylko dopasowanie w kolejności, i nie tekst powtarzany na ≥ 3 stronach (żywa pagina „AUTOR Tytuł”
    # pasuje do strony tytułowej EPUB — WL, 17.12)
    rep = defaultdict(set)
    for k, (pi, li) in enumerate(L):
        if len(P[k]) >= 3: rep[re.sub(r"\d+", "", P[k])].add(pi)
    for k, (pi, li) in enumerate(L):
        l = G[pi][li]; h = W["strony_wym"][pi][1] if W.get("strony_wym") else 0
        if A[k] is not None and h and (l["top"] < 0.09 * h or l["bot"] > 0.91 * h):
            if k not in SEQ or len(rep[re.sub(r"\d+", "", P[k])]) >= 3: A[k] = None; st["brzeg_odrzucony"] += 1
    # pierwszy wiersz bloku (lista, podpis) — geometrycznie: najwcześniejsza strona, najwyżej, najbardziej z lewej
    first = {}
    for k, bi in enumerate(A):
        if bi is None: continue
        pi, li = L[k]; key = (pi, round(G[pi][li]["top"]), G[pi][li]["x0"])
        if bi not in first or key < first[bi][0]: first[bi] = (key, k)
    dop = tot = 0
    for k, (pi, li) in enumerate(L):
        l = G[pi][li]; n = len(P[k]); h = W["strony_wym"][pi][1] if W.get("strony_wym") else 0
        edge = h and (l["top"] < 0.09 * h or l["bot"] > 0.91 * h)
        base = l.get("role"); bi = A[k]
        if not edge and n: tot += 1
        if bi is None:
            if base in ("pagina", "numer"): role = base
            elif edge and n and PAGENUM.match(l["t"]): role = "numer"
            elif edge: role = "pagina"
            else: role = "brak"
            l["role"] = role; l.pop("lvl", None); st[role] += 1; continue
        if not edge and n: dop += 1
        b = blocks[bi]
        if b["typ"] == "nag": l["role"] = "nag"; l["lvl"] = rank.get(b["lvl"], 3)
        elif b["typ"] in ("lista", "podpis"): l["role"] = b["typ"] if first[bi][1] == k else "tekst"; l.pop("lvl", None)
        else: l["role"] = "tekst"; l.pop("lvl", None)
        l["eb"] = bi; st[l["role"]] += 1
    return {"pokrycie": round(dop / max(1, tot), 4), "wierszy": tot, "dopasowane": dop, "role": dict(st),
            "bloki": len(blocks), "nag_epub": sum(b["typ"] == "nag" for b in blocks), "poziomy_h": hlv}


def wzorzec(d, dst, sdir):
    os.environ.setdefault("WZ_FIGURY", "1"); sys.path.insert(0, sdir); import wzorzec as WZ
    ID = os.path.basename(d.rstrip("/"))
    tmp = tempfile.NamedTemporaryFile(suffix=".json", delete=False).name
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()): WZ.main(f"{d}/{ID}.pdf", tmp)
    W = json.load(open(tmp)); os.unlink(tmp)
    try: blocks = epub_blocks(f"{d}/{ID}.epub")
    except Exception as e: print(f"{ID}: EPUB nieczytelny ({type(e).__name__}) — bez wzorca"); return
    s = etykiety_z_epub(W, blocks)
    if s["pokrycie"] < MIN_POKRYCIE:
        print(f"{ID}: pokrycie EPUB {s['pokrycie']} < {MIN_POKRYCIE} — bez wzorca ({s['wierszy']} wierszy, {s['bloki']} bloków)")
        return
    W["zakladki_pdf"] = W.get("zakladki", []); W["zakladki"] = []; W["zrodlo"] = "epub"; W["epub"] = s
    for p in W["strony_wiersze"]:
        for l in p: l.pop("eb", None)
    json.dump(W, open(dst, "w"), ensure_ascii=False)
    print(f"{dst}: EPUB pokrycie {s['pokrycie']} ({s['dopasowane']}/{s['wierszy']}), bloki {s['bloki']}, nag {s['nag_epub']} "
          f"(h {s['poziomy_h']}), role {s['role']}")


# ---------------- testy syntetyczne (bez prawdziwych książek)
def _test():
    import io as _io
    def mk_epub(chapters):
        b = _io.BytesIO(); z = zipfile.ZipFile(b, "w")
        z.writestr("META-INF/container.xml", '<container><rootfiles><rootfile full-path="OEBPS/c.opf"/></rootfiles></container>')
        items = "".join(f'<item id="c{i}" href="t/c{i}.xhtml" media-type="application/xhtml+xml"/>' for i in range(len(chapters)))
        items += '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        z.writestr("OEBPS/c.opf", f'<package><manifest>{items}</manifest><spine><itemref idref="nav"/>' +
                   "".join(f'<itemref idref="c{i}"/>' for i in range(len(chapters))) + "</spine></package>")
        z.writestr("OEBPS/nav.xhtml", "<html><body><nav epub:type='toc'><ol><li>Rozdział pierwszy</li></ol></nav></body></html>")
        for i, c in enumerate(chapters): z.writestr(f"OEBPS/t/c{i}.xhtml", f"<html><head><title>x</title></head><body>{c}</body></html>")
        z.close(); f = tempfile.NamedTemporaryFile(suffix=".epub", delete=False); f.write(b.getvalue()); f.close(); return f.name
    lorem = ("Ala ma kota a kot ma Alę i razem chodzą po ogrodzie pełnym kwiatów oraz drzew owocowych, "
             "które rosną tam od wielu lat i dają cień w upalne dni lata. ")
    ep = mk_epub([f'<h1>Część I</h1><h2 class="x">Rozdział pierwszy</h2><p>{lorem*3}</p><ul><li>Punkt jeden długi tekst</li>'
                  f'<li>Punkt dwa</li></ul><p class="caption">Rys. 1. Ogród</p><p>{lorem}<span>koniec</span></p>',
                  f'<div class="h3"><span>2.1</span> Podrozdział o drzewach</div><p>{lorem*2}</p>'])
    bl = epub_blocks(ep)
    typy = [(b["typ"], b["lvl"]) for b in bl]
    assert ("nag", 1) in typy and ("nag", 2) in typy and ("nag", 3) in typy, typy
    assert sum(b["typ"] == "lista" for b in bl) == 2 and any(b["typ"] == "podpis" for b in bl), typy
    assert not any("Rozdział pierwszy" == b["t"] and b["typ"] == "lista" for b in bl), "nav pominięty"
    # wiersze PDF: łamanie z dzieleniem wyrazów, pagina, numer strony, wiersz spoza EPUB
    txt = (lorem * 3).split(" "); lines = []; cur = ""
    for w in txt:
        if len(cur) + len(w) > 50: lines.append(cur); cur = ""
        cur += w + " "
    lines.append(cur)
    w = lines[1].split()[-1]; lines[1] = lines[1].rstrip()[:-len(w)] + w[:3] + "-"; lines[2] = w[3:] + " " + lines[2]   # dzielenie
    def L(t, top): return {"t": t, "role": "tekst", "sz": 10, "b": False, "top": top, "bot": top + 10, "x0": 50, "x1": 400}
    p1 = [L("KSIĄŻKA O OGRODZIE", 10), L("Część I", 100), L("Rozdział pierwszy", 130)] + \
         [L(t, 160 + 12 * i) for i, t in enumerate(lines)] + [L("• Punkt jeden dłu-", 500), L("gi tekst", 512), L("• Punkt dwa", 524),
         L("Rys. 1. Ogród", 540), L("Tekst spoza EPUB, np. notka wydawcy zupełnie inna", 560), L("17", 770)]
    p2 = [L("2.1 Podrozdział o drzewach", 100)] + [L(t, 130 + 12 * i) for i, t in enumerate(lines[:6])]
    W = {"strony_wiersze": [p1, p2], "strony_wym": [[500, 800], [500, 800]]}
    s = etykiety_z_epub(W, bl)
    r1 = {l["t"]: (l["role"], l.get("lvl")) for l in W["strony_wiersze"][0]}
    r2 = {l["t"]: (l["role"], l.get("lvl")) for l in W["strony_wiersze"][1]}
    assert r1["Część I"] == ("nag", 1) and r1["Rozdział pierwszy"] == ("nag", 2), r1
    assert r2["2.1 Podrozdział o drzewach"] == ("nag", 3), r2
    assert r1["• Punkt jeden dłu-"][0] == "lista" and r1["gi tekst"][0] == "tekst" and r1["• Punkt dwa"][0] == "lista", r1
    assert r1["Rys. 1. Ogród"][0] == "podpis", r1
    assert r1["KSIĄŻKA O OGRODZIE"][0] == "pagina" and r1["17"][0] == "numer", r1
    assert r1["Tekst spoza EPUB, np. notka wydawcy zupełnie inna"][0] == "brak", r1
    assert all(r1[t][0] == "tekst" for t in lines if t in r1), r1
    assert 0.8 < s["pokrycie"] < 1, s
    # inny tekst → niskie pokrycie
    W2 = {"strony_wiersze": [[L("Zupełnie inna książka o morzu i statkach dalekomorskich", 100 + i) for i in range(5)]],
          "strony_wym": [[500, 800]]}
    assert etykiety_z_epub(W2, bl)["pokrycie"] < 0.3
    os.unlink(ep); print("testy wzorzec_epub: OK", s)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]: _test()
    else: wzorzec(sys.argv[1], sys.argv[2], sys.argv[3])
