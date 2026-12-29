#!/usr/bin/env python3
"""W6: źródła treningowe rozłączne z zestawami oceny. Porównanie po identyfikatorze, adresie, sumie i tytule.
  python3 rozlacznosc.py dane/czyste/lista.jsonl   → kod 1, gdy coś się pokrywa albo czegoś nie da się porównać
Kontrola działa w obie strony: wpis zestawu oceny bez żadnego klucza to błąd (BladOceny), a nie cisza."""
import json, os, re, sys, unicodedata, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from licencje import sumy   # noqa: F401 — obie sumy pliku, do porównania z pulą oceny

DANE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dane")
MIN_TYTUL = 12                                               # krótszy tytuł („Poezje”) jest kluczem tylko wtedy, gdy wpis nie ma innego


class BladOceny(ValueError):
    """Zestaw oceny nieczytelny: brak pliku albo wpis, z którego nie powstał żaden klucz do porównania."""


def tyt(t):
    t = unicodedata.normalize("NFKD", (t or "").casefold().replace("ł", "l"))
    return re.sub(r"[\W_]+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip()   # także cyrylica i greka


def _numery(adres):
    """Ten sam dokument pod różnymi adresami serwisu: bibliotekanauki.pl/{articles,books,chapters}/N(.pdf), gutenberg …/N,
    indeks Wikiźródeł z adresu, nazwy „Indeks:…”/„Index:…” albo pliku „File:…”."""
    a = urllib.parse.unquote(unicodedata.normalize("NFC", adres or "")).strip().casefold(); w = set()
    for wz, p in ((r"bibliotekanauki\.pl/(?:articles|books|chapters)/(\d+)", "bn:"), (r"oai:bibliotekanauki\.pl:(\d+)", "bn:"),
                  (r"gutenberg\.org/(?:ebooks|files|cache/epub)/(\d+)", "pg:"), (r"^pg-(\d+)", "pg:"), (r"(20\.500\.12657/\d+)", "oapen:"),
                  (r"wolnelektury\.pl/(?:[\w/]*/)?([a-z0-9-]+)(?:\.pdf|/)?$", "wl:"), (r"^wl-([a-z0-9-]+)", "wl:"),
                  (r"archive\.org/(?:download|details)/([^/?#]+)", "ia:"), (r"^ia-(\S+)", "ia:")):
        w |= {p + x for x in re.findall(wz, a)}
    if m := re.match(r"pb-(\S+)$", a): w.add("pb:" + m[1])     # identyfikator pary K5: końcowe 40 znaków adresu z „-” zamiast znaków
    if m := re.match(r"https?://([^/]*(?:pressbooks|opentextbc)[^/]*/[^?#]+)", a): w.add("pb:" + re.sub(r"[^a-z0-9]+", "-", m[1].strip("/"))[-40:])
    m = re.search(r"(?:^|/wiki/)(?:indeks|index|file|plik):(.+)$", a)
    if m: w.add("ws:" + " ".join(unicodedata.normalize("NFC", m[1]).replace("_", " ").split()))
    return w


def _tytul_indeksu(t):
    m = re.match(r"(?:Indeks|Index):(.+)$", t.strip()); return tyt(re.sub(r"\.\w+$", "", m[1])) if m else ""


def _wiersze(dane, f):
    p = os.path.join(dane, f)
    if not os.path.exists(p): raise BladOceny(f"brak pliku zestawu oceny: {f}")
    with open(p, encoding="utf-8") as h: w = [l.strip() for l in h if l.strip()]
    if not w: raise BladOceny(f"pusty plik zestawu oceny: {f}")
    return w


def ocena(dane=DANE):
    """→ (identyfikatory, sumy sha1/sha256, tytuły) wszystkich zestawów oceny zapisanych w repo korpusu."""
    ids, sm, tytuly, bez = set(), set(), set(), []
    def dodaj(f, wiersz, surowe=(), adresy=(), sumy_=(), tytul=""):
        """surowe: identyfikatory dosłowne; klucz musi też dać _numery(), bo to samo źródło bywa zapisane inaczej."""
        n = set().union(*(_numery(a) for a in adresy)); t = tyt(tytul)
        if adresy and not n or not adresy and not t: bez.append(f"{f}: {wiersz[:80]}"); return
        ids.update(n, {x for x in surowe if x}); sm.update(x for x in sumy_ if x)
        if t and (len(t) >= MIN_TYTUL or not adresy): tytuly.add(t)
    for f in ("ocena_bn.txt", "pula_bn.txt", "pominiete_k5.txt", "licencje/k8.txt", "pominiete_k4.txt"):
        for l in _wiersze(dane, f):
            x = l if re.match(r"(?:Indeks|Index):", l) else l.split()[0]
            dodaj(f, l, [x], [x], tytul=_tytul_indeksu(l))
    for l in _wiersze(dane, "k5/bn.tsv")[1:]: dodaj("k5/bn.tsv", l, [(l.split() + [""])[1]], [(l.split() + [""])[1]])
    for l in _wiersze(dane, "licencje/tytuly_oceny.txt"): dodaj("licencje/tytuly_oceny.txt", l, tytul=l)
    for l in _wiersze(dane, "pula.jsonl"):
        d = json.loads(l); dodaj("pula.jsonl", l, [d.get("id")], [d.get("id"), d.get("url"), d.get("oai")], [d.get("sha1")], d.get("tytul"))
        if not d.get("sha1"): bez.append("pula.jsonl, brak sumy: " + str(d.get("id")))
    for l in _wiersze(dane, "k5/pary.jsonl"):
        d = json.loads(l); dodaj("k5/pary.jsonl", l, [d.get("id")], [d.get("id")], [d.get("sha")])
        if not d.get("sha"): bez.append("k5/pary.jsonl, brak sumy: " + str(d.get("id")))
    if bez: raise BladOceny(f"wpisów zestawu oceny bez klucza do porównania: {len(bez)}\n  " + "\n  ".join(bez[:20]))
    return ids, sm, tytuly


def prywatne():
    """Sumy prywatnych dokumentów z sekretu repo (tylko w Actions); nigdy nie wypisywane."""
    return set(re.findall(r"\b[0-9a-f]{64}\b", os.environ.get("PRYWATNE_SHA256", "").lower()))


def klucze(d):
    return set().union(*(_numery(d.get(k)) for k in ("id", "indeks", "adres")))


def kolizja(d, O):
    ids, sm, tytuly = O
    if ({d.get("id"), d.get("indeks")} | klucze(d)) & ids: return "identyfikator"
    if {d.get("sha256"), d.get("sha1")} & sm: return "suma pliku"
    if tyt(d.get("tytul")) in tytuly: return "tytuł"
    return None


def nieporownywalny(d):
    """Dokument, którego nie da się uczciwie porównać: „brak kolizji” nic by wtedy nie znaczyło."""
    if not klucze(d): return "brak rozpoznanego identyfikatora"
    if d.get("sha256") and not d.get("sha1"): return "pobrany plik bez SHA-1 (takie sumy ma pula oceny)"
    return None


if __name__ == "__main__":
    O = ocena(); O = (O[0], O[1] | prywatne(), O[2]); n = 0; zle = []; nie = []; bez = 0
    for f in sys.argv[1:]:
        for l in open(f, encoding="utf-8"):
            n += 1; d = json.loads(l); k = kolizja(d, O); p = nieporownywalny(d); bez += not (d.get("sha256") or d.get("sha1"))
            if k: zle.append((k, "—" if k == "suma pliku" else d.get("id")))
            if p: nie.append((p, d.get("id")))
    print(f"W6: dokumentów {n}, w zestawach oceny {len(zle)}, nie do porównania {len(nie)}, jeszcze bez sumy (niepobrane) {bez}, "
          f"wzorców: {len(O[0])} id, {len(O[1])} sum, {len(O[2])} tytułów")
    for z in (zle + nie)[:20]: print("  ", *z)
    sys.exit(bool(zle or nie) or n == 0)
