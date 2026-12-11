#!/usr/bin/env python3
"""Miary skuteczności aplikacji (zestaw akceptacyjny, krok 2) dla jednego przebiegu harnessu: dokument × tryb × wersja.
  SLOWNIK=pl_forms.txt python3 pomiar.py zadania.tsv >> wyniki.jsonl
  (wiersz zadania: katalog wyniku harnessu, wzorzec.json albo -, id, tryb, wersja, kategoria, stron planu, język — tabulatory)
Tryby: cyfrowy (oryginalny PDF z warstwą tekstu), skan (ten sam PDF zniszczony skan_b.py — prawda znana z warstwy tekstu),
skan_rz (prawdziwy skan z Internet Archive — prawdy brak, miary zastępcze: słownik, pewność OCR).
Zapisuje liczby; w trybie cyfrowym też 12 najczęstszych słów brakujących i nadmiarowych (diagnostyka — pula ma tylko
dokumenty na wolnych licencjach). Miary (0–1, wyżej = lepiej, poza czasem):
  tekst_p / tekst_r / tekst_f1 — słowa wyniku vs słowa wzorca (wiersze bez pagin i numerów stron; worek słów ≥ 2 znaki),
  nag_r / nag_p — nagłówki wzorca odnalezione wśród nagłówków EPUB (h1–h3) / nagłówki EPUB będące nagłówkami wzorca,
  il_ref / il_wyn — ilustracje (grafiki stron wzorca) / obrazy w EPUB bez okładki; tab_ref / tab_wyn — tabele (pdfplumber) / <table>,
  slownik — udział słów wyniku (≥ 3 litery) w słowniku form polskich (tylko dokumenty po polsku),
  conf — średnia pewność OCR stron skanu, s_str — sekundy na stronę, stron_wyn — strony skanu przetworzone,
  ned — kolejność czytania: 1 − znormalizowana odległość edycyjna ciągów słów wyniku i wzorca (OmniDocBench; F1 worka
    słów nie widzi przestawień kolumn/akapitów; przypisy przeniesione na koniec rozdziału też obniżają — porównanie wersji),
  teds / teds_s — tabele: średnio po tabelach wzorca (pdfplumber) najlepsze dopasowanie <table> z EPUB wg TEDS (z treścią /
    sama struktura; PubTabNet/OmniDocBench, pakiet table-recognition-metric); tabela nieodnaleziona = 0."""
import subprocess, sys, os, re, json, zipfile, html
from collections import Counter

TOK = re.compile(r"[^\W\d_]{2,}|\d+", re.U)
# 1.47: ta sama normalizacja co Norm.t aplikacji, po obu stronach (inaczej poprawka „bęǳie” → „będzie” wygląda jak błąd):
# dwuznaki-ligatury Unicode, ligatury f-*, kapitaliki i cyfry nautyczne Adobe (U+F721–F7FF = Latin-1 + 0xF700)
_LIG = {"ǳ": "dz", "ǲ": "Dz", "Ǳ": "DZ", "ǆ": "dż", "ǅ": "Dż", "Ǆ": "DŻ", "ĳ": "ij", "Ĳ": "IJ", "ǉ": "lj", "ǈ": "Lj", "Ǉ": "LJ",
        "ǌ": "nj", "ǋ": "Nj", "Ǌ": "NJ", "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"}
def _pua(c):
    b = chr(ord(c) - 0xF700)
    return b.upper() if b.isalpha() else b if b.isdigit() or b in "!$&?¡¢¿" else c
def norm_znaki(t):
    t = re.sub("[\uF721-\uF7FF]", lambda m: _pua(m.group()), t)
    return re.sub("|".join(_LIG), lambda m: _LIG[m.group()], t)
toks = lambda t: [w.lower() for w in TOK.findall(norm_znaki(t))]
_forms = None
def forms():
    global _forms
    if _forms is None:
        SL = os.environ.get("SLOWNIK")
        _forms = set(l.split()[0].lower() for l in open(SL, encoding="utf-8", errors="replace") if l.strip()) if SL and os.path.exists(SL) else set()
    return _forms

_cidmap = {}
def cid_fix(t):
    """(cid:N) we wzorcu (pdfminer: glif bez mapy znaków; p2: „j” w PDF-ach Wolnych Lektur) → litera wybrana słownikiem:
    ta, z którą najwięcej słów zawierających glif jest w słowniku form (min. 60%); inaczej znak usunięty."""
    for code in set(re.findall(r"\(cid:(\d+)\)", t)):
        if code not in _cidmap:
            ws = re.findall(r"[^\W\d_]*\(cid:" + code + r"\)[^\W\d_(]*", t.lower())[:400]
            best, bn = "", 0
            if ws and forms():
                for c in "abcdefghijklmnopqrstuvwxyząćęłńóśźż":
                    n = sum(w.replace(f"(cid:{code})", c) in forms() for w in ws)
                    if n > bn: best, bn = c, n
            _cidmap[code] = best if bn >= 0.6 * len(ws) else ""
        t = t.replace(f"(cid:{code})", _cidmap[code])
    return t

def ned(a, b, cap=20000):
  """1 − odległość edycyjna ciągów słów / dłuższy (rapidfuzz, ciągi dowolnych symboli); długie dokumenty — początek"""
  from rapidfuzz.distance import Levenshtein
  a, b = a[:cap], b[:cap]
  return round(1 - Levenshtein.distance(a, b) / max(1, len(a), len(b)), 4) if (a or b) else None


def _tab_html(rows):
  e = lambda c: html.escape(re.sub(r"\s+", " ", c or "").strip())
  return "<html><body><table>" + "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table></body></html>"


def teds(ref_tabs, pred_html, max_cells=600):
  """średnio po tabelach wzorca: najlepsze TEDS wśród tabel wyniku (każda użyta raz); brak = 0"""
  if not ref_tabs: return None, None
  try:
      from table_recognition_metric import TEDS
  except ImportError:
      return None, None
  T, TS = TEDS(), TEDS(structure_only=True)
  preds = [f"<html><body>{h}</body></html>" for h in pred_html if h.count("<td") + h.count("<th") <= max_cells]
  used, sc, scs = set(), [], []
  for r in ref_tabs:
      if sum(len(x) for x in r) > max_cells: continue
      g = _tab_html(r); best, bi, bs = 0.0, None, 0.0
      for i, p in enumerate(preds):
          if i in used: continue
          try: v = T(p, g)
          except Exception: continue
          if v > best: best, bi = v, i
      if bi is not None:
          used.add(bi)
          try: bs = TS(preds[bi], g)
          except Exception: bs = 0.0
      sc.append(best); scs.append(bs)
  return (round(sum(sc) / len(sc), 4), round(sum(scs) / len(scs), 4)) if sc else (None, None)


def miary(R, WZ, ID, TRYB, WER, KAT, NPLAN, JZ):
  _cidmap.clear()
  NPLAN = int(NPLAN)
  o = {"id": ID, "tryb": TRYB, "wersja": WER, "kategoria": KAT, "stron_plan": NPLAN}
  st = json.load(open(f"{R}/status.json")) if os.path.exists(f"{R}/status.json") else {}
  o["rc"] = st.get("rc", "brak"); o["s"] = st.get("s")
  o["s_str"] = round(st["s"] / max(1, NPLAN), 2) if st.get("s") else None

  # --- wynik: EPUB (kolejność spine; okładka i nawigacja pominięte)
  nag, words, tabs, imgs, thtml = [], [], 0, 0, []
  ep = f"{R}/wynik.epub"
  if os.path.exists(ep):
      z = zipfile.ZipFile(ep)
      for n in sorted(x for x in z.namelist() if x.endswith(".xhtml") and "/text/" in x):
          s = z.read(n).decode("utf-8", "replace")
          tabs += s.count("<table"); imgs += len(re.findall(r"<img\b", s)); thtml += re.findall(r"<table\b.*?</table>", s, re.S)
          for h in re.findall(r"<h[1-3][^>]*>(.*?)</h[1-3]>", s, re.S):
              t = html.unescape(re.sub(r"<[^>]+>", " ", h)).strip()
              if t and t.lower() != "spis treści": nag.append(t)
          body = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S)
          words += toks(html.unescape(re.sub(r"<[^>]+>", " ", body)))
  o["epub"] = os.path.exists(ep); o["slow_wyn"] = len(words); o["nag_wyn"] = len(nag); o["tab_wyn"] = tabs; o["il_wyn"] = imgs

  # --- skan: pewność i liczba stron z dziennika harnessu
  confs = [int(c) for c in re.findall(r"^p\d+: \d+ obszarów, conf (\d+)", open(f"{R}/skan0.log", errors="replace").read(), re.M)] \
      if os.path.exists(f"{R}/skan0.log") else []
  if TRYB != "cyfrowy":
      o["stron_wyn"] = len(confs); o["conf"] = round(sum(confs) / len(confs) / 100, 3) if confs else None
      # 10.12 (p4, p6 — M1 „29/30” w skanach rzeczywistych, obie wersje jednakowo): klasyfikacja aplikacji (PortKt classify →
      # scanpages.txt) może uznać stronę za cyfrową — ta idzie ścieżką warstwy tekstu, nie OCR. Kompletność liczona wobec
      # stron skanu wg klasyfikacji; strony nie-skanu jawnie, z liczbą obrazów i słów warstwy tekstu (diagnoza)
      spf = f"{R}/work/scanpages.txt"
      if os.path.exists(spf):
          sp = {int(x) for x in open(spf).read().split()}
          o["stron_skan"] = len(sp)
          ns = [q for q in range(1, NPLAN + 1) if q not in sp]
          if ns:
              pdf = re.sub(r"/run_([a-z_]+)/v[^/]+/([^/]+)$", r"/d_\1/\2/\2.pdf", R)
              info = []
              for q in ns[:6]:
                  d = {"s": q}
                  if os.path.exists(pdf):
                      li = subprocess.run(["pdfimages", "-f", str(q), "-l", str(q), "-list", pdf], capture_output=True, text=True).stdout.splitlines()[2:]
                      d["obrazow"] = len(li)
                      d["slow"] = len(subprocess.run(["pdftotext", "-f", str(q), "-l", str(q), pdf, "-"], capture_output=True, text=True).stdout.split())
                  info.append(d)
              o["nie_skan"] = info

  # --- wzorzec (prawda z warstwy tekstu cyfrowego PDF)
  if WZ != "-" and os.path.exists(WZ):
      w = json.load(open(WZ))
      ref, rnag = [], []
      for pi, lines in enumerate(w["strony_wiersze"]):
          prev = None
          # wyraz podzielony na końcu wiersza („Dąbrow-” / „skiego”) — aplikacja go skleja; wzorzec też (inaczej P i R spadają
          # sztucznie: p1 literatura). Złożenia z dywizem („polsko-niemiecki”) też sklejone — błąd pomijalny
          ref += toks(cid_fix(norm_znaki(re.sub(r"(\w)[-\u00ad\u2010]\s*\n\s*(\w)", r"\1\2", "\n".join(l["t"] for l in lines if l["role"] not in ("pagina", "numer"))))))
          for l in lines:
              if l["role"] in ("pagina", "numer"): continue
              if l["role"] == "nag":
                  if prev == "nag" and rnag: rnag[-1] += " " + l["t"]   # nagłówek w dwóch wierszach = jeden
                  else: rnag.append(l["t"])
              prev = l["role"]
      rnag += [z["tytul"] for z in w.get("zakladki", []) if z.get("sprawdzona")]
      a, b = Counter(words), Counter(ref); com = sum((a & b).values())
      o["slow_ref"] = len(ref)
      o["tekst_p"] = round(com / max(1, len(words)), 4); o["tekst_r"] = round(com / max(1, len(ref)), 4)
      if TRYB == "cyfrowy":   # diagnostyka (dokumenty puli są na wolnych licencjach): czego brakuje, czego za dużo
          o["brak_top"] = [f"{k}:{n}" for k, n in (b - a).most_common(12)]; o["nadmiar_top"] = [f"{k}:{n}" for k, n in (a - b).most_common(12)]
      o["tekst_f1"] = round(2 * o["tekst_p"] * o["tekst_r"] / max(1e-9, o["tekst_p"] + o["tekst_r"]), 4)
      from rapidfuzz import fuzz
      norm = lambda t: " ".join(toks(t))
      rn = list(dict.fromkeys(norm(t) for t in rnag if len(norm(t)) >= 3)); wn = [norm(t) for t in nag if norm(t)]
      hit = lambda t, pool: any(fuzz.ratio(t, q) >= 85 or (len(t) >= 12 and fuzz.partial_ratio(t, q) >= 92) for q in pool)
      o["nag_ref"] = len(rn)
      o["nag_r"] = round(sum(hit(t, wn) for t in rn) / len(rn), 4) if rn else None
      o["nag_p"] = round(sum(hit(t, rn) for t in wn) / len(wn), 4) if wn and rn else None
      ir = os.path.join(os.path.dirname(WZ), "ilustracje.txt")
      o["il_ref"] = int(open(ir).read().strip() or 0) if os.path.exists(ir) else None
      tr = os.path.join(os.path.dirname(WZ), "tabele.txt")
      if os.path.exists(tr): o["tab_ref"] = int(open(tr).read().strip() or 0)
      o["ned"] = ned(words, ref)
      tj = os.path.join(os.path.dirname(WZ), "tabele.json")
      if os.path.exists(tj):
          o["teds"], o["teds_s"] = teds([t for t in json.load(open(tj)) if t], thtml)

  # --- słownik (polski): niezależny od samooceny OCR
  o["jezyk"] = JZ
  if JZ == "pl" and words and forms():
      ww = [x for x in words if len(x) >= 3 and not x.isdigit()]
      o["slownik"] = round(sum(x in forms() for x in ww) / len(ww), 4) if ww else None
  return o

for l in open(sys.argv[1]):
    a = l.rstrip("\n").split("\t")
    if len(a) < 8: continue
    try: print(json.dumps(miary(*a[:8]), ensure_ascii=False), flush=True)
    except Exception as e:   # błąd miary nie gubi wiersza po cichu (M2: wykazany)
        print(json.dumps({"id": a[2], "tryb": a[3], "wersja": a[4], "kategoria": a[5], "stron_plan": int(a[6]), "rc": "blad_miary",
                          "blad": f"{type(e).__name__}: {e}"[:200]}, ensure_ascii=False), flush=True)
