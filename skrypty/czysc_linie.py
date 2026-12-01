#!/usr/bin/env python3
"""Czyszczenie par linia+tekst przed treningiem: odrzuca linie, których wzorzec nie odpowiada drukowi.

Powody (korpus K4, warianty modeli 1.40 — im więcej takich linii w treningu, tym gorzej w aplikacji):
  pisownia      — wzorzec ma inny wyraz niż druk, a OCR czyta druk pewnie (pewność ≥ 90, ≥ 2 zmiany liter):
                  uwspółcześniona pisownia Wikiźródeł („amatorowie” w druku, „amatorów” we wzorcu), poprawki redakcji;
  przeniesienie — na końcu linii druk ma początek wyrazu („sza-”), wzorzec cały wyraz albo odwrotnie; tak samo
                  na początku linii (reszta przeniesionego wyrazu);
  dopasowanie   — liczba wyrazów wzorca i odczytu różni się o > 30% (i > 2): linia z innego miejsca strony.
Odczyt: Tesseract psm 7 tym modelem, którym aplikacja czyta (TD), z pewnością wyrazów (tsv).

Użycie: czysc_linie.py <katalog z *.jpg + *.gt.txt> <TD> <pol|eng> [--usun]
Wynik: lista odrzuconych (nazwa<TAB>powód) na stdout, statystyka na stderr; --usun kasuje odrzucone pliki.
"""
import os, re, sys, csv, io, glob, difflib, subprocess
from concurrent.futures import ThreadPoolExecutor

OLD = {"ſ": "s", "ﬅ": "st", "ﬁ": "fi", "ﬂ": "fl", "ꝛ": "r", "­": ""}
HY = "-‐‑–—¬"


def key(w):
    return re.sub(r"[^\w]", "", "".join(OLD.get(c, c) for c in w).lower())


def lev(a, b):
    if a == b: return 0
    if len(a) < len(b): a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def ocr(img, td, lang):
    r = subprocess.run(["tesseract", img, "-", "--psm", "7", "--tessdata-dir", td, "-l", lang, "-c", "tessedit_create_tsv=1"],
                       capture_output=True, text=True, env=dict(os.environ, OMP_THREAD_LIMIT="1"))
    out = []
    for w in csv.DictReader(io.StringIO(r.stdout), delimiter="\t", quoting=csv.QUOTE_NONE):
        t = (w.get("text") or "").strip()
        if w.get("level") == "5" and t:
            try: c = float(w.get("conf", "0"))
            except ValueError: c = 0
            out.append((t, c))
    return out


def ocen(gt, words):
    """None — linia dobra; inaczej powód odrzucenia."""
    G = gt.split()
    if not G or not words: return "dopasowanie"
    O = [w for w, _ in words]
    if abs(len(G) - len(O)) > max(2, 0.3 * len(G)): return "dopasowanie"
    # przeniesienie: koniec i początek linii
    gl, ol = G[-1], O[-1]
    o_hy, g_hy = ol[-1] in HY, gl[-1] in HY
    kg, ko = key(gl), key(ol)
    if o_hy != g_hy and len(kg) >= 2 and len(ko) >= 2 and (kg.startswith(ko) or ko.startswith(kg)) and abs(len(kg) - len(ko)) >= 2:
        return "przeniesienie"
    if not o_hy and not g_hy and len(ko) >= 2 and kg.startswith(ko) and len(kg) - len(ko) >= 3:
        return "przeniesienie"
    kg0, ko0 = key(G[0]), key(O[0])
    if len(ko0) >= 2 and len(kg0) - len(ko0) >= 3 and kg0.endswith(ko0):
        return "przeniesienie"
    # pisownia: pewny odczyt innego wyrazu niż we wzorcu
    GK = [key(g) for g in G]; OK = [key(o) for o in O]
    sm = difflib.SequenceMatcher(None, OK, GK, autojunk=False)
    for tag, a, b, c, d in sm.get_opcodes():
        if tag != "replace" or (b - a) != (d - c): continue
        for k in range(b - a):
            o, g, conf = OK[a + k], GK[c + k], words[a + k][1]
            if conf >= 90 and len(o) >= 3 and len(g) >= 3 and o != g and lev(o, g) >= 2:
                return "pisownia"
    return None


def main():
    d, td, lang = sys.argv[1], sys.argv[2], sys.argv[3]
    usun = "--usun" in sys.argv
    fs = sorted(glob.glob(f"{d}/**/*.jpg", recursive=True))

    def one(f):
        b = f[:-4]
        try: gt = open(b + ".gt.txt", encoding="utf-8").readline().strip()
        except OSError: return f, "brak wzorca"
        return f, ocen(gt, ocr(f, td, lang))

    st = {}
    with ThreadPoolExecutor(os.cpu_count() or 4) as ex:
        for f, why in ex.map(one, fs):
            st[why] = st.get(why, 0) + 1
            if why:
                print(f"{os.path.relpath(f, d)}\t{why}")
                if usun:
                    for e in (".jpg", ".gt.txt", ".box", ".lstmf"):
                        try: os.remove(f[:-4] + e)
                        except OSError: pass
    n = sum(st.values())
    print(f"linii {n}: dobre {st.get(None, 0)} ({100 * st.get(None, 0) / max(1, n):.1f}%), odrzucone: " +
          ", ".join(f"{k} {v}" for k, v in sorted(st.items(), key=lambda kv: -kv[1]) if k), file=sys.stderr)


if __name__ == "__main__":
    main()
