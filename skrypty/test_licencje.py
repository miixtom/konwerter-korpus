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


OAI = """<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:d="http://datacite.org/schema/kernel-4" xmlns:o="http://namespace.openaire.eu/schema/oaire/"><ListRecords>%s</ListRecords></OAI-PMH>"""
REK = """<record><header><identifier>oai:bibliotekanauki.pl:%s</identifier></header><metadata><dc:title>T%s</dc:title>%s<dc:language>pol</dc:language>
<d:rights>%s</d:rights><o:licenseCondition uri="%s">%s</o:licenseCondition><o:file>https://bibliotekanauki.pl/articles/%s.pdf</o:file></metadata></record>"""


class Pobieranie(unittest.TestCase):
    """Filtr działa w samych skryptach pobierania, nie tylko w module."""
    def test_biblioteka_nauki(self):
        import k5_pobierz as K
        aut = "<d:creatorName>A. B.</d:creatorName>"
        zle = ["CC BY-NC: Creative Commons Uznanie autorstwa - Użycie niekomercyjne 4.0", "CC BY-SA", "Wszystkie prawa zastrzeżone", ""]
        rek = [REK % (900000001 + i, i, aut, x, "", x, 900000001 + i) for i, x in enumerate(zle)]
        rek.append(REK % (900000010, 10, aut, "CC BY 4.0", BN + "by/4.0/", "CC BY 4.0", 900000010))
        rek.append(REK % (900000011, 11, "", "CC BY 4.0", "", "CC BY 4.0", 900000011))                    # bez autora
        rek.append(REK % (900000012, 12, aut, "CC BY 4.0", BN + "by-nc/4.0/", "CC BY 4.0", 900000012))    # dwie licencje naraz
        class R: text = "<metadataPrefix>oai_openaire</metadataPrefix>"; content = (OAI % "".join(rek)).encode()
        K.get = lambda *a, **k: R; K.SKIP = set(); K.NSH = 1; K.SHARD = 0; K.T_END = 9e12; K.log = lambda *a: None
        self.assertTrue(K.FILTR_LICENCJI)
        self.assertEqual([c["id"][-2:] for c in K.harvest("articles", 1)], ["10"])
        self.assertEqual(sum(K.ODRZUCONE_LICENCJE.values()), 6)

    def test_wikizrodla(self):
        import pobierz_k4 as P
        def odp(lic): return lambda *a, **k: {"query": {"pages": [{"imageinfo": [{"extmetadata": {"LicenseShortName": {"value": lic}, "Artist": {"value": "<b>X</b>"}}}]}]}}
        P.api = odp("Public domain"); self.assertEqual(P.prawa("pl", "File:a")[:2], ("Public domain", "X"))
        P.api = lambda *a, **k: {}; self.assertIsNone(L.ocen(P.prawa("pl", "File:a")[0])[0])

    def test_rozlacznosc(self):
        import rozlacznosc as W
        O = W.ocena(); self.assertGreater(len(O[0]), 1000)
        for d in ({"adres": "https://bibliotekanauki.pl/articles/9087.pdf"}, {"adres": "https://www.gutenberg.org/ebooks/7773"}, {"adres": "https://wolnelektury.pl/katalog/lektura/lord-jim/"},
                  {"indeks": "Indeks:Aleksander Błażejowski - Walizka P. Z.pdf"}, {"tytul": "KAPITAŁ LUDZKI i kapitał społeczny, a rozwój województwa podkarpackiego"}):
            with self.subTest(d): self.assertIsNotNone(W.kolizja(d, O))
        self.assertIsNone(W.kolizja({"id": "BN-1", "adres": "https://bibliotekanauki.pl/articles/1.pdf", "tytul": "Zupełnie inna praca o moście"}, O))


if __name__ == "__main__": unittest.main()
