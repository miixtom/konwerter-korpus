#!/usr/bin/env python3
"""G2b miarka: EPUB aplikacji vs EPUB wydawcy tej samej książki (pary roli „ocena” — nigdy w treningu).
  python3 ocena_par.py <wydawca.epub> <aplikacja.epub> [ID]   → jeden wiersz JSON na stdout
  python3 ocena_par.py --test
Miary (bez treści książki w wyniku — same liczby):
  nag_P, nag_R, nag_F1 — nagłówki aplikacji vs nagłówki EPUB wydawcy (dopasowanie w kolejności, podobieństwo ≥ 85);
  poziom — udział dopasowanych nagłówków z tym samym poziomem (ranga h w każdej książce osobno, 1–3);
  lista_P/R, podpis_P/R — pozycje list i podpisy (początek tekstu ≥ 85);
  obce — udział znaków aplikacji bez odpowiednika u wydawcy (paginy, numery stron, śmieci OCR, powtórzenia);
  utrata — udział znaków wydawcy bez odpowiednika w aplikacji (gubiona treść; w OCR także błędy rozpoznania).
EPUB wydawcy zawiera elementy spoza PDF (strona tytułowa, licencja) — „utrata” jest więc górnym oszacowaniem;
porównuj wersje aplikacji na tych samych parach (różnica), nie wartość bezwzględną."""
import sys, os, re, json
from rapidfuzz import fuzz
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wzorzec_epub as WE


def norm(s): return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s.lower())).strip()


def match_seq(A, B, thr=85, win=40):
    """dopasowanie w kolejności: dla każdego a szukamy b w oknie za ostatnim dopasowanym; zwraca listę par (i, j)"""
    out = []; j0 = 0
    for i, a in enumerate(A):
        best = None
        for j in range(j0, min(len(B), j0 + win)):
            s = fuzz.ratio(a, B[j]) if min(len(a), len(B[j])) > 0 else 0
            if s >= thr and (best is None or s > best[0]): best = (s, j)
            if s >= 97: break
        if best: out.append((i, best[1])); j0 = best[1] + 1
    return out


def ranks(H):
    lv = sorted({h["lvl"] for h in H}); r = {v: min(3, i + 1) for i, v in enumerate(lv)}
    return [r[h["lvl"]] for h in H]


def pr(n_ok_p, n_p, n_ok_r, n_r):
    P = n_ok_p / n_p if n_p else None; R = n_ok_r / n_r if n_r else None
    F = 2 * P * R / (P + R) if P and R else (0.0 if P is not None and R is not None else None)
    return P, R, F


def ocena(ref, app):
    A = WE.epub_blocks(app); Rf = WE.epub_blocks(ref)
    hR = [b for b in Rf if b["typ"] == "nag"]; hA = [b for b in A if b["typ"] == "nag"]
    m = match_seq([norm(h["t"])[:120] for h in hA], [norm(h["t"])[:120] for h in hR])
    P, R, F = pr(len(m), len(hA), len(m), len(hR))
    rA, rR = ranks(hA), ranks(hR)
    poz = sum(rA[i] == rR[j] for i, j in m) / len(m) if m else None
    res = {"nag_A": len(hA), "nag_W": len(hR), "nag_P": P, "nag_R": R, "nag_F1": F, "poziom": poz}
    for typ, key in (("lista", "lista"), ("podpis", "podpis")):
        xa = [norm(b["t"])[:60] for b in A if b["typ"] == typ]; xr = [norm(b["t"])[:60] for b in Rf if b["typ"] == typ]
        mm = match_seq(xa, xr, win=80)
        p, r, _ = pr(len(mm), len(xa), len(mm), len(xr)); res[f"{key}_P"] = p; res[f"{key}_R"] = r; res[f"{key}_W"] = len(xr)
    Sa = "".join(WE.chars(b["t"]) for b in A); Sr = "".join(WE.chars(b["t"]) for b in Rf)
    mp = WE.align(Sa, Sr) if Sa and Sr else []
    ok = sum(1 for e in mp if e >= 0)
    res["obce"] = 1 - ok / len(Sa) if Sa else None
    res["utrata"] = 1 - ok / len(Sr) if Sr else None
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()}


def _test():
    import zipfile, tempfile
    def mk(body):
        f = tempfile.NamedTemporaryFile(suffix=".epub", delete=False); z = zipfile.ZipFile(f, "w")
        z.writestr("META-INF/container.xml", '<container><rootfiles><rootfile full-path="c.opf"/></rootfiles></container>')
        z.writestr("c.opf", '<package><manifest><item id="a" href="a.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="a"/></spine></package>')
        z.writestr("a.xhtml", f"<html><body>{body}</body></html>"); z.close(); return f.name
    txt = "Pierwszy akapit o czymś ważnym i ciekawym dla czytelnika tej książki. " * 3
    ref = mk(f"<h1>Rozdział pierwszy</h1><h2>Wstęp do tematu</h2><p>{txt}</p><ul><li>Punkt alfa</li><li>Punkt beta</li></ul>"
             f"<figcaption>Rys. 1. Schemat</figcaption><h2>Dalszy ciąg</h2><p>{txt}</p>")
    app = mk(f"<h1>Rozdział pierwszy</h1><h1>Wstęp do tematu</h1><p>12 Tytuł książki</p><p>{txt}</p><ul><li>Punkt alfa</li></ul>"
             f"<p>Punkt beta</p><p class='cap'>Rys. 1. Schemat</p><h2>Fałszywy nagłówek</h2><p>{txt}</p>")
    r = ocena(ref, app)
    assert r["nag_W"] == 3 and r["nag_A"] == 3 and abs(r["nag_P"] - 2 / 3) < 1e-3 and abs(r["nag_R"] - 2 / 3) < 1e-3, r
    assert r["poziom"] == 0.5, r   # „Wstęp” h1 w aplikacji (ranga 1) vs h2 u wydawcy (ranga 2)
    assert r["lista_R"] == 0.5 and r["lista_P"] == 1.0 and r["podpis_R"] == 1.0, r
    assert 0 < r["obce"] < 0.15 and 0 < r["utrata"] < 0.1, r
    print("testy ocena_par: OK", r)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]: _test()
    else:
        r = ocena(sys.argv[1], sys.argv[2]); r["id"] = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(sys.argv[1])
        print(json.dumps(r, ensure_ascii=False))
