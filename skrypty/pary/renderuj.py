#!/usr/bin/env python3
"""G2b/G2d (KonwerterPDF PLAN-przelom.md): PDF złożony z EPUB tej samej książki — para PDF+EPUB z pewnymi etykietami
(nagłówki i poziomy z EPUB; żywa pagina i numery stron dodane przy składzie = paginy), gdy źródło ma tylko EPUB
(Standard Ebooks — CC0). Skład WeasyPrint z losowym (stałym dla ziarna) wyglądem: format strony, krój, stopień, interlinia,
wcięcia, położenie żywej paginy i numeru strony, wyrównanie nagłówków — żeby model nie uczył się jednego układu.
  python3 renderuj.py <plik.epub> <wyjście.pdf> [ziarno]   (zwraca kod 0 i wypisuje JSON z parametrami składu)"""
import sys, os, io, re, json, random, zipfile, posixpath, tempfile
import xml.etree.ElementTree as ET

KROJE = ["DejaVu Serif", "Liberation Serif", "FreeSerif", "TeX Gyre Termes", "TeX Gyre Pagella", "TeX Gyre Schola",
         "TeX Gyre Bonum", "Charis SIL", "Gentium Plus", "Linux Libertine O", "Caladea", "Bitstream Charter", "Noto Serif",
         "Liberation Sans", "DejaVu Sans", "TeX Gyre Heros"]
FORMATY = ["A5", "B5", "A4", "6in 9in", "5.5in 8.5in", "letter"]


def dostepne_kroje():
    try:
        import subprocess
        fam = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, timeout=30).stdout
        mam = {f.strip() for l in fam.splitlines() for f in l.split(",")}
        k = [x for x in KROJE if x in mam]
        return k or ["serif"]
    except Exception:
        return ["serif"]


def spine(z):
    """Ścieżki dokumentów XHTML w kolejności spine (bez nawigacji)."""
    cont = z.read("META-INF/container.xml").decode("utf8", "replace")
    opf = re.search(r'full-path="([^"]+)"', cont).group(1)
    root = ET.fromstring(z.read(opf))
    ns = {"o": "http://www.idpf.org/2007/opf"}
    man = {i.get("id"): (i.get("href"), i.get("media-type") or "", i.get("properties") or "") for i in root.iterfind(".//o:manifest/o:item", ns)}
    base = posixpath.dirname(opf)
    out = []
    for ir in root.iterfind(".//o:spine/o:itemref", ns):
        it = man.get(ir.get("idref"))
        if not it or "nav" in it[2].split() or "html" not in it[1]: continue
        out.append(posixpath.normpath(posixpath.join(base, it[0])))
    css = [posixpath.normpath(posixpath.join(base, h)) for h, mt, _ in man.values() if mt == "text/css"]
    return out, css


def sklad(epub, ziarno):
    R = random.Random(ziarno)
    p = dict(format=R.choice(FORMATY), kroj=R.choice(dostepne_kroje()), stopien=round(R.uniform(9.0, 12.5), 1),
             interlinia=round(R.uniform(1.15, 1.6), 2), wciecie=R.choice([0, 1.0, 1.5, 2.0]), justuj=R.random() < 0.75,
             pagina=R.choice(["gora-srodek", "gora-zewn", "brak"]), numer=R.choice(["dol-srodek", "dol-zewn", "gora-zewn"]),
             pagina_tresc=R.choice(["rozdzial", "tytul"]), margines=round(R.uniform(12, 25)), naglowki=R.choice(["left", "center"]),
             wersaliki_h=R.random() < 0.3, nowa_strona_rozdz=R.random() < 0.8, uzyj_css_epub=R.random() < 0.5)
    return p


def css_skladu(p, tytul):
    zewn_l, zewn_p = "@top-left", "@top-right"
    pag = {"rozdzial": "string(rozdz)", "tytul": json.dumps(tytul[:60])}[p["pagina_tresc"]]
    reg = []
    if p["pagina"] == "gora-srodek": reg.append(f"@top-center {{ content: {pag}; font-size: 0.8em; font-style: italic; white-space: nowrap; overflow: hidden; }}")
    if p["numer"] == "dol-srodek": reg.append("@bottom-center { content: counter(page); font-size: 0.85em; }")
    lewa = []; prawa = []
    if p["pagina"] == "gora-zewn": lewa.append(f"{zewn_l} {{ content: {pag}; font-size: 0.8em; white-space: nowrap; overflow: hidden; }}"); prawa.append(f"{zewn_p} {{ content: {pag}; font-size: 0.8em; white-space: nowrap; overflow: hidden; }}")
    if p["numer"] == "dol-zewn": lewa.append("@bottom-left { content: counter(page); }"); prawa.append("@bottom-right { content: counter(page); }")
    if p["numer"] == "gora-zewn":
        if p["pagina"] == "gora-zewn":   # numer i pagina razem po stronie zewnętrznej
            lewa = [l for l in lewa if not l.startswith("@top")] + [f"@top-left {{ content: counter(page) '    ' {pag}; font-size: 0.8em; }}"]
            prawa = [l for l in prawa if not l.startswith("@top")] + [f"@top-right {{ content: {pag} '    ' counter(page); font-size: 0.8em; }}"]
        else:
            lewa.append("@top-left { content: counter(page); }"); prawa.append("@top-right { content: counter(page); }")
    m = p["margines"]
    return f"""
@page {{ size: {p['format']}; margin: {m + 6}mm {m}mm {m + 8}mm {m}mm; {' '.join(reg)} }}
@page :left {{ {' '.join(lewa)} }}
@page :right {{ {' '.join(prawa)} }}
@page :first {{ @top-center {{ content: none }} @top-left {{ content: none }} @top-right {{ content: none }} }}
html {{ font-family: "{p['kroj']}", serif; font-size: {p['stopien']}pt; line-height: {p['interlinia']}; }}
body {{ margin: 0; }}
p {{ margin: 0; text-indent: {p['wciecie']}em; text-align: {'justify' if p['justuj'] else 'left'}; hyphens: auto; orphans: 2; widows: 2; }}
h1, h2, h3, h4, h5, h6 {{ text-align: {p['naglowki']}; hyphens: manual; page-break-after: avoid; {'text-transform: uppercase;' if p['wersaliki_h'] else ''} }}
h1, h2 {{ string-set: rozdz content(text); }}
section.doc {{ {'page-break-before: always;' if p['nowa_strona_rozdz'] else ''} }}
img, svg {{ max-width: 100%; max-height: 80%; }}
"""


def renderuj(epub_bytes, out_pdf, ziarno=0, tytul=""):
    from weasyprint import HTML, CSS
    z = zipfile.ZipFile(io.BytesIO(epub_bytes))
    docs, css = spine(z)
    p = sklad(epub_bytes, ziarno)
    with tempfile.TemporaryDirectory() as td:
        z.extractall(td)
        czesci = []
        for d in docs:
            try: t = z.read(d).decode("utf8", "replace")
            except KeyError: continue
            m = re.search(r"<body[^>]*>(.*)</body>", t, re.S)
            if not m: continue
            body = m.group(1)
            # odnośniki względne (obrazy) względem katalogu dokumentu → ścieżki bezwzględne w td
            dd = posixpath.dirname(d)
            body = re.sub(r'(src|xlink:href|href)="(?!https?:|#|data:|mailto:)([^"#]+)',
                          lambda mm: f'{mm.group(1)}="file://{os.path.join(td, posixpath.normpath(posixpath.join(dd, mm.group(2))))}', body)
            czesci.append(f'<section class="doc">{body}</section>')
        jez = "en"
        html = f'<!DOCTYPE html><html lang="{jez}"><head><meta charset="utf-8"/><title>{tytul}</title></head><body>{"".join(czesci)}</body></html>'
        arkusze = []
        if p["uzyj_css_epub"]:
            for c in css:
                try: arkusze.append(CSS(string=z.read(c).decode("utf8", "replace")))
                except Exception: pass
        arkusze.append(CSS(string=css_skladu(p, tytul or "")))
        doc = HTML(string=html, base_url=td + "/").render(stylesheets=arkusze)
        doc.write_pdf(out_pdf)
        p["stron"] = len(doc.pages)
    return p


if __name__ == "__main__":
    e = open(sys.argv[1], "rb").read()
    print(json.dumps(renderuj(e, sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0), ensure_ascii=False))
