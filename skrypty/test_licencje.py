#!/usr/bin/env python3
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import licencje as L

BN = "https://creativecommons.org/licenses/"
TAK = {
    "CC BY": "CC-BY", "cc-by": "CC-BY", "CC BY 4.0": "CC-BY", "CC‑BY‑4.0": "CC-BY", BN + "by/4.0/": "CC-BY", BN + "by/3.0/pl/": "CC-BY",
    "http://creativecommons.org/licenses/by/4.0/legalcode": "CC-BY",
    "CC BY: Creative Commons Uznanie autorstwa 4.0 https://creativecommons.org/licenses/by/4.0/legalcode": "CC-BY",
    "CC BY: Creative Commons Uznanie autorstwa 3.0 PL https://creativecommons.org/licenses/by/3.0/pl/legalcode  CC BY: Creative Commons Uznanie autorstwa 3.0 PL": "CC-BY",
    "CC BY: Creative Commons Uznanie autorstwa 4.0 https://creativecommons.org/licenses/by/4.0/legalcode.pl": "CC-BY", "Creative Commons Attribution 4.0 International": "CC-BY",
    "CC0: 1.0 Universal Przekazanie do Domeny Publicznej": "CC0", "https://creativecommons.org/publicdomain/zero/1.0/": "CC0", "CC0 1.0": "CC0",
    "Domena publiczna https://creativecommons.org/publicdomain/mark/1.0/": "PD", "Public domain": "PD", "domena publiczna": "PD",
    "CDLA-Permissive-1.0 (DocLayNet v1.2)": "CDLA-Permissive", "CDLA-Permissive-2.0": "CDLA-Permissive", "strona sztuczna": "SZTUCZNE",
    "CC0 / CC BY 4.0": "CC-BY",                       # dwie dopuszczone: obowiązuje bardziej wymagająca
}
NIE = [None, "", "   ", "\u200b", 5, "brak", "?", "open access", "Creative Commons", "CC",
    "CC BY-NC", "CC BY-SA", "CC BY-ND", "CC BY-NC-SA 4.0", "CC BY-NC-ND", "CC-BY-SA-4.0", "cc by nc", "CC\u00a0BY\u2011NC", "CC BY‐NC", "CC_BY_NC",
    BN + "by-nc/4.0/", BN + "by-sa/3.0/pl/", BN + "by-nd/4.0/", "CC BY-NC: Creative Commons Uznanie autorstwa - Użycie niekomercyjne 4.0",
    "CC BY-SA: Creative Commons Uznanie autorstwa - Na tych samych warunkach 3.0 PL", "Attribution-NonCommercial 4.0", "Attribution-ShareAlike", "Attribution-NoDerivs",
    "CC BY 4.0 / CC BY-NC 4.0", "CC BY; wszystkie prawa zastrzeżone", "domena publiczna / CC BY-SA (Wolne Lektury)", "CC0 or All rights reserved",
    "Wszystkie prawa zastrzeżone. Swoboda użytkownika ograniczona do ustawowego zakresu dozwolonego użytku",
    "CC BY 4.0, except images", "CC BY 4.0 (tekst), ilustracje © autorzy", "not public domain", "Public domain in the USA", "CC BY-", "CC BY 4.0 NC",
    "CC BY 3.0 IGO", "CDLA-Sharing-1.0", "GFDL", "Internet Archive — domena publiczna (wydanie 1800–1940)", "CC BY 5.0", "CC BYNC", "bycc by",
    "https://creativecommons.org/licenses/by", "https://przyklad.pl/creativecommons.org/licenses/by/4.0/", "przeniesiono do domeny publicznej w USA"]


class Test(unittest.TestCase):
    def test_dopuszczone(self):
        for t, k in TAK.items():
            with self.subTest(t): self.assertEqual(L.ocen(t)[0], k)

    def test_odrzucone(self):
        for t in NIE:
            with self.subTest(t): self.assertIsNone(L.ocen(t)[0], L.norm(t))

    def test_wpis_wymaga_wszystkich_pol(self):
        ok = dict(adres="https://a.pl/1.pdf", licencja="CC BY 4.0", autor=["A. B."], tytul="T", sha256="0" * 64)
        self.assertEqual(L.wpis(**ok)[0]["kod"], "CC-BY")
        for pole, zle in (("adres", ""), ("licencja", "CC BY-NC"), ("autor", [" "]), ("tytul", ""), ("sha256", "abc")):
            with self.subTest(pole): self.assertIsNone(L.wpis(**dict(ok, **{pole: zle}))[0])
        self.assertEqual(L.wpis(**dict(ok, licencja="CC0", autor=None))[0]["autor"], "nieznany")

    def test_rejestr(self):
        with tempfile.TemporaryDirectory() as d:
            r = L.Rejestr(d + "/r.jsonl")
            self.assertTrue(r.dodaj("https://a.pl/1", "CC BY 4.0", "A", "T", b"x", id="1"))
            self.assertFalse(r.dodaj("https://a.pl/2", "CC BY-SA 4.0", "A", "T", b"x", id="2"))
            with open(d + "/r.jsonl", encoding="utf-8") as f: self.assertEqual([json.loads(l)["id"] for l in f], ["1"])
            self.assertEqual(r.odrzucone["SA"], 1)


if __name__ == "__main__": unittest.main()
