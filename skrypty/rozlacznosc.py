#!/usr/bin/env python3
"""W6: źródła treningowe rozłączne z zestawami oceny. Porównanie po identyfikatorze, adresie, sumie i (autor ∪) tytule.
  python3 rozlacznosc.py dane/czyste/lista.jsonl   → kod 1, gdy coś się pokrywa"""
import glob, hashlib, json, os, re, sys, unicodedata

DANE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dane")


def tyt(t):
    t = unicodedata.normalize("NFKD", (t or "").casefold().replace("ł", "l"))
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip()


def _numery(adres):
    """Ten sam dokument pod różnymi adresami serwisu: bibliotekanauki.pl/{articles,books,chapters}/N(.pdf), gutenberg …/N."""
    a = (adres or "").lower(); w = set()
    for wz, p in ((r"bibliotekanauki\.pl/(?:articles|books|chapters)/(\d+)", "bn:"), (r"oai:bibliotekanauki\.pl:(\d+)", "bn:"),
                  (r"gutenberg\.org/(?:ebooks|files|cache/epub)/(\d+)", "pg:"), (r"^pg-(\d+)", "pg:"), (r"(20\.500\.12657/\d+)", "oapen:"),
                  (r"wolnelektury\.pl/(?:[\w/]*/)?([a-z0-9-]+)(?:\.pdf|/)?$", "wl:"), (r"^wl-([a-z0-9-]+)", "wl:")):
        w |= {p + x for x in re.findall(wz, a)}
    return w


def ocena(dane=DANE):
    """→ (identyfikatory, sumy sha1/sha256, tytuły) wszystkich zestawów oceny zapisanych w repo korpusu."""
    ids, sumy, tytuly = set(), set(), set()
    for f in ("ocena_bn.txt", "pula_bn.txt", "pominiete_k5.txt", "k5/bn.tsv", "licencje/k8.txt", "licencje/tytuly_oceny.txt"):
        p = os.path.join(dane, f)
        if not os.path.exists(p): continue
        for l in open(p, encoding="utf-8"):
            ids |= _numery(l)
            if f.endswith("tytuly_oceny.txt") and len(tyt(l)) >= 12: tytuly.add(tyt(l))
    for l in open(os.path.join(dane, "pominiete_k4.txt"), encoding="utf-8"):
        ids.add(l.strip()); tytuly.add(tyt(re.sub(r"\.\w+$", "", l.strip().split(":", 1)[-1])))
    for l in open(os.path.join(dane, "pula.jsonl"), encoding="utf-8"):
        d = json.loads(l); ids |= {d["id"]} | _numery(d["url"]) | _numery(d["id"]) | _numery(d.get("oai", "")); sumy.add(d["sha1"])
        if len(tyt(d.get("tytul"))) >= 12: tytuly.add(tyt(d["tytul"]))
    for l in open(os.path.join(dane, "k5/pary.jsonl"), encoding="utf-8"):
        d = json.loads(l); ids |= {d["id"]} | _numery(d["id"]); sumy.add(d["sha"])
    return ids, sumy, tytuly - {""}


def prywatne():
    """Sumy prywatnych dokumentów z sekretu repo (tylko w Actions); nigdy nie wypisywane."""
    return set(re.findall(r"\b[0-9a-f]{64}\b", os.environ.get("PRYWATNE_SHA256", "").lower()))


def kolizja(d, O):
    ids, sumy, tytuly = O
    if ({d.get("id"), d.get("indeks")} | _numery(d.get("adres")) | _numery(d.get("id"))) & ids: return "identyfikator"
    if {d.get("sha256"), d.get("sha1")} & sumy: return "suma pliku"
    t = tyt(d.get("tytul"))
    if len(t) >= 12 and t in tytuly: return "tytuł"
    return None


if __name__ == "__main__":
    O = ocena(); O = (O[0], O[1] | prywatne(), O[2]); n = 0; zle = []
    for f in sys.argv[1:]:
        for l in open(f, encoding="utf-8"):
            n += 1; d = json.loads(l); k = kolizja(d, O)
            if k: zle.append((k, "—" if k == "suma pliku" else d.get("id")))
    print(f"W6: dokumentów {n}, w zestawach oceny {len(zle)}, wzorców: {len(O[0])} id, {len(O[1])} sum, {len(O[2])} tytułów"); [print("  ", *z) for z in zle[:20]]
    sys.exit(bool(zle) or n == 0)
