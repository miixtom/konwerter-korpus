#!/usr/bin/env python3
"""Filtr licencji danych treningowych. DOMYŚLNIE ODRZUCA: przechodzi tylko zapis rozpoznany w całości.

Dopuszczone: domena publiczna, CC0, CC BY, CDLA-Permissive, strony sztuczne (z dopuszczonego tekstu).
Odrzucone: SA, NC, ND, „wszystkie prawa zastrzeżone”, brak licencji, każdy nierozpoznany dopisek.
To kontrola metadanych, nie porada prawna: o prawdziwości wpisu decyduje źródło.

  from licencje import ocen, wpis, Rejestr
  python3 licencje.py <meta.jsonl>     — ile dokumentów przechodzi (pole „licencja”), bez tytułów
"""
import collections, hashlib, json, re, sys, unicodedata

WOLNE = ("PD", "CC0", "CC-BY", "CDLA-Permissive", "SZTUCZNE")
# Zakazy szukane w całym zapisie, więc druga, dozwolona licencja obok niczego nie ratuje.
ZAKAZY = [
    ("zastrzezone", r"praw\w* (?:autorski\w* )?zastrze|all rights reserved|rights reserved|dozwolon\w+ użyt|fair use|in copyright|under copyright|©"),
    ("NC", r"\bnc\b|non ?commercial|niekomercyjn|użyci\w+ komercyjn\w+"),
    ("ND", r"\bnd\b|no ?deriv|bez utworów zależnych|zakaz utworów"),
    ("SA", r"\bsa\b|share ?alike|na tych samych warunkach|cdla sharing|\bgfdl\b|\ba?gpl\b|\blgpl\b|copyleft"),
]
# Rozpoznane zapisy; kolejność: dłuższe i dokładniejsze najpierw.
_W = r"(?: [1-4] ?\. ?[05])?(?: (?:pl|polska|poland|int|international|międzynarodow\w+|unported|generic|us|uk|de))?"
WZORCE = [
    ("CC0", r"https? creativecommons ?\. ?org publicdomain zero 1 ?\. ?0(?: (?:deed|legalcode))?(?: (?:pl|en))?"),
    ("PD", r"https? creativecommons ?\. ?org publicdomain mark 1 ?\. ?0(?: (?:deed|legalcode))?(?: (?:pl|en))?"),
    ("CC-BY", r"https? creativecommons ?\. ?org licenses by [1-4] ?\. ?[05](?: (?:pl|us|uk|de))?(?: (?:deed|legalcode))?(?: (?:pl|en))?"),
    ("CDLA-Permissive", r"https? cdla ?\. ?(?:io|dev) permissive [12] ?0?|cdla permissive(?: [12] ?\. ?0)?"),
    ("CC0", r"(?:creative commons )?cc ?0(?: 1 ?\. ?0)?(?: universal)?(?: public domain dedication)?|1 ?\. ?0 universal(?: przekazanie do domeny publicznej)?|przekazanie do domeny publicznej"),
    ("PD", r"(?:cc )?(?:pdm|public domain(?: mark)?(?: 1 ?\. ?0)?|domena publiczna)"),
    ("CC-BY", r"(?:creative commons )?(?:cc by|uznanie autorstwa|attribution)" + _W + r"(?: licen[cs]e)?"),
    ("SZTUCZNE", r"strona sztuczna"),
]
# Słowa bez znaczenia dla zakresu praw. Wszystko inne poza wzorcami = odrzucenie.
OBOJETNE = r"creative commons|licencja|licen[cs]e|open access|otwarty dostęp|https? purl ?\. ?org coar access_right c_abf2|info eu repo semantics openaccess|docling project|doclaynet(?: v1 ?\. ?[0-9])?"
_kod = lambda k: WOLNE.index(k)


def norm(t):
    t = unicodedata.normalize("NFKC", str(t or "")).casefold()
    t = re.sub(r"[\u00ad\u200b-\u200f\ufeff]", "", t)
    t = re.sub(r"://(?:www\.)?", " ", t)
    t = re.sub(r"[^\w.©]+", " ", t.replace("_", "_"))
    return re.sub(r"\s+", " ", re.sub(r"\.(?!\d)(?!org|io|dev)|(?<!\S)\.", " ", t)).strip()


def ocen(licencja):
    """→ (kod z WOLNE albo None, powód). Kilka dopuszczonych licencji: wraca najbardziej wymagająca."""
    if not isinstance(licencja, str): return None, "brak licencji"
    t = norm(licencja)
    if not t: return None, "brak licencji"
    if re.search(r"by\s*[-_\u2010-\u2015\u2212]\s*$", licencja.strip().lower()): return None, "zapis ucięty"
    for nazwa, w in ZAKAZY:
        if re.search(w, t): return None, nazwa
    kody = []; r = t
    for kod, w in WZORCE:
        r, n = re.subn(r"(?<!\S)(?:" + w + r")(?!\S)", " | ", r)
        if n: kody.append(kod)
    if not kody: return None, "nierozpoznana"
    r = re.sub(r"(?<!\S)(?:" + OBOJETNE + r")(?!\S)", " ", r)
    if re.search(r"\w", r): return None, "nierozpoznany dopisek"
    return ("CC-BY" if "CC-BY" in kody else max(kody, key=_kod)), "ok"


def sumy(dane):
    """Obie sumy pliku: pula oceny ma SHA-1, pary K5 i prywatne książki SHA-256, więc jedna nie wystarcza (W6)."""
    return dict(sha256=hashlib.sha256(dane).hexdigest(), sha1=hashlib.sha1(dane).hexdigest())


def wpis(adres, licencja, autor, tytul, sha256, sha1, **reszta):
    """Wiersz rejestru pochodzenia → (wiersz, None) albo (None, powód). Każde pole jest obowiązkowe."""
    kod, powod = ocen(licencja)
    if kod is None: return None, powod
    autor = "; ".join(a.strip() for a in ([autor] if isinstance(autor, str) else autor or []) if a and a.strip())
    if kod == "CC-BY" and not autor: return None, "CC BY bez autora"
    if not re.match(r"https?://[^/\s]+", adres or "") and kod != "SZTUCZNE": return None, "brak adresu"
    if not (tytul or "").strip(): return None, "brak tytułu"
    if not re.fullmatch(r"[0-9a-f]{64}", sha256 or "") or not re.fullmatch(r"[0-9a-f]{40}", sha1 or ""): return None, "brak sumy pliku"
    return dict(adres=adres, licencja=licencja.strip(), kod=kod, autor=autor or "nieznany", tytul=tytul.strip(), sha256=sha256, sha1=sha1, **reszta), None


class Rejestr:
    """Dopisuje wiersze do pliku jsonl i liczy odrzucone według powodu."""
    def __init__(self, plik):
        self.plik = plik; self.odrzucone = collections.Counter(); self.przyjete = collections.Counter()

    def dodaj(self, adres, licencja, autor, tytul, dane, **reszta):
        w, powod = wpis(adres, licencja, autor, tytul, **sumy(dane), **reszta)
        if w is None: self.odrzucone[powod] += 1; return False
        with open(self.plik, "a", encoding="utf-8") as f: f.write(json.dumps(w, ensure_ascii=False) + "\n")
        self.przyjete[w["kod"]] += 1
        return True


if __name__ == "__main__":
    c = collections.Counter()
    for f in sys.argv[1:]:
        for l in open(f, encoding="utf-8"):
            if l.strip():
                k, p = ocen(json.loads(l).get("licencja")); c[k or "ODRZUCONE: " + p] += 1
    for k, n in c.most_common(): print(n, k)
