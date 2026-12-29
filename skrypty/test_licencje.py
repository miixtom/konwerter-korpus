#!/usr/bin/env python3
import hashlib, json, os, shutil, subprocess, sys, tempfile, types, unittest
from unittest.mock import patch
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
        ok = dict(adres="https://a.pl/1.pdf", licencja="CC BY 4.0", autor=["A. B."], tytul="T", sha256="0" * 64, sha1="0" * 40)
        self.assertEqual(L.wpis(**ok)[0]["kod"], "CC-BY")
        for pole, zle in (("adres", ""), ("licencja", "CC BY-NC"), ("autor", [" "]), ("tytul", ""), ("sha256", "abc"), ("sha1", None)):
            with self.subTest(pole): self.assertIsNone(L.wpis(**dict(ok, **{pole: zle}))[0])
        self.assertEqual(L.wpis(**dict(ok, licencja="CC0", autor=None))[0]["autor"], "nieznany")

    def test_rejestr(self):
        with tempfile.TemporaryDirectory() as d:
            r = L.Rejestr(d + "/r.jsonl")
            self.assertTrue(r.dodaj("https://a.pl/1", "CC BY 4.0", "A", "T", b"x", id="1"))
            self.assertFalse(r.dodaj("https://a.pl/2", "CC BY-SA 4.0", "A", "T", b"x", id="2"))
            with open(d + "/r.jsonl", encoding="utf-8") as f: self.assertEqual([json.loads(l)["id"] for l in f], ["1"])
            self.assertEqual(r.odrzucone["SA"], 1)

    def test_rejestr_ma_obie_sumy(self):
        with tempfile.TemporaryDirectory() as d:
            L.Rejestr(d + "/r.jsonl").dodaj("https://a.pl/1", "CC BY 4.0", "A", "T", b"x")
            with open(d + "/r.jsonl", encoding="utf-8") as f: w = json.loads(f.read())
        self.assertEqual((w["sha256"], w["sha1"]), (hashlib.sha256(b"x").hexdigest(), hashlib.sha1(b"x").hexdigest()))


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


DANE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dane")
PLIKI_OCENY = ("ocena_bn.txt", "pula_bn.txt", "pominiete_k5.txt", "pominiete_k4.txt", "pula.jsonl", "k5/bn.tsv", "k5/pary.jsonl", "licencje/k8.txt", "licencje/tytuly_oceny.txt")


class RozlacznoscObustronna(unittest.TestCase):
    """Każdy wpis zestawu oceny musi zostać wykryty, gdyby trafił do treningu; wpis bez klucza = błąd."""
    @classmethod
    def setUpClass(cls):
        import rozlacznosc as W
        cls.W = W; cls.O = W.ocena()

    def wiersze(self, f):
        with open(f"{DANE}/{f}", encoding="utf-8") as h: return [l.strip() for l in h if l.strip()]

    def kopia(self, d):
        for f in PLIKI_OCENY: os.makedirs(os.path.dirname(f"{d}/{f}"), exist_ok=True); shutil.copy(f"{DANE}/{f}", f"{d}/{f}")

    def test_k8_wikizrodla(self):
        k8 = [l for l in self.wiersze("licencje/k8.txt") if l.startswith("Ind")]
        self.assertGreater(len(k8), 500)
        for l in k8:                                         # sam indeks i sam adres, bez pomocy tytułu
            self.assertEqual(self.W.kolizja({"indeks": l}, self.O), "identyfikator", l)
            self.assertEqual(self.W.kolizja({"id": "WS-x", "adres": "https://pl.wikisource.org/wiki/" + l.replace(" ", "_")}, self.O), "identyfikator", l)
        self.assertEqual(self.W.kolizja({"tytul": "Maurycy Jókai - Papuga"}, self.O), "tytuł")

    def test_kazdy_wpis_oceny_jest_wykrywany(self):
        for f in ("ocena_bn.txt", "pula_bn.txt", "pominiete_k5.txt", "pominiete_k4.txt", "licencje/k8.txt"):
            for l in self.wiersze(f): self.assertIsNotNone(self.W.kolizja({"id": "nowy", "adres": l}, self.O), f"{f}: {l}")
        for l in self.wiersze("licencje/tytuly_oceny.txt"): self.assertIsNotNone(self.W.kolizja({"id": "nowy", "tytul": l}, self.O), l)
        for l in self.wiersze("pula.jsonl"):
            d = json.loads(l)
            self.assertIsNotNone(self.W.kolizja({"id": "nowy", "adres": d["url"]}, self.O), d["url"]); self.assertIsNotNone(self.W.kolizja({"id": "nowy", "sha1": d["sha1"]}, self.O))

    def test_wpis_bez_klucza_to_blad(self):
        for f, wiersz in (("licencje/k8.txt", "Nowy serwis: dokument 7"), ("licencje/tytuly_oceny.txt", "***"), ("pominiete_k4.txt", "Wikisłownik/5"),
                          ("pula.jsonl", '{"id": "XX-1", "url": "https://przyklad.pl/1.pdf", "sha1": "aa"}'), ("pula.jsonl", '{"id": "WL-abc", "url": "https://wolnelektury.pl/abc.pdf"}'),
                          ("k5/pary.jsonl", '{"id": "ZZ-1", "sha": "aa"}'), ("k5/bn.tsv", "B999_pl\tbrak\tdev")):
            with self.subTest(f + wiersz), tempfile.TemporaryDirectory() as d:
                self.kopia(d); self.W.ocena(d)
                with open(f"{d}/{f}", "a", encoding="utf-8") as h: h.write("\n" + wiersz + "\n")
                with self.assertRaises(self.W.BladOceny): self.W.ocena(d)

    def test_brak_albo_pusty_plik_to_blad(self):
        for f in PLIKI_OCENY:
            with self.subTest(f), tempfile.TemporaryDirectory() as d:
                self.kopia(d); open(f"{d}/{f}", "w").close()
                with self.assertRaises(self.W.BladOceny): self.W.ocena(d)
                os.remove(f"{d}/{f}")
                with self.assertRaises(self.W.BladOceny): self.W.ocena(d)

    def test_ten_sam_plik_pod_inna_nazwa(self):
        """Pula ma SHA-1, rejestr miał tylko SHA-256: te same bajty przechodziły."""
        O = (set(), {hashlib.sha1(b"%PDF x").hexdigest()}, set())
        with tempfile.TemporaryDirectory() as d:
            L.Rejestr(d + "/r.jsonl").dodaj("https://a.pl/inny", "CC BY 4.0", "A", "Inny tytuł", b"%PDF x", id="inny")
            with open(d + "/r.jsonl", encoding="utf-8") as f: self.assertEqual(self.W.kolizja(json.loads(f.read()), O), "suma pliku")

    def test_lista_czystych(self):
        with open(f"{DANE}/czyste/lista.jsonl", encoding="utf-8") as f: D = [json.loads(l) for l in f]
        self.assertEqual([d["id"] for d in D if self.W.nieporownywalny(d) or self.W.kolizja(d, self.O)], [])
        self.assertIsNotNone(self.W.nieporownywalny({"id": "BN-1", "adres": "https://bibliotekanauki.pl/articles/1.pdf", "sha256": "0" * 64}))
        self.assertIsNotNone(self.W.nieporownywalny({"id": "X", "adres": "https://przyklad.pl/1"}))

    def test_kandydaci(self):
        for f in ("bn", "gutenberg", "oapen", "wikizrodla", "wl"):
            with self.subTest(f), open(f"{DANE}/czyste/{f}.kand.jsonl", encoding="utf-8") as h:
                self.assertEqual([d["id"] for d in map(json.loads, h) if self.W.nieporownywalny(d) or self.W.kolizja(d, self.O)], [])


class Kolejka(unittest.TestCase):
    """Autor przechodzi: strażnik → raport → kolejka → ponowne pobranie."""
    M = dict(id="T100a01_pl", oai="oai:bibliotekanauki.pl:900000001", zrodlo="https://bibliotekanauki.pl/articles/900000001.pdf", rodzaj="articles", stron=5, jezyk="pl",
             tytul="Praca próbna numer jeden", licencja="CC BY 4.0", autor="A. B.; C. D.", wydawca="W", shard=0)

    def uruchom(self, skrypt, *a):
        return subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), skrypt), *a], capture_output=True, text=True)

    def test_straznik_i_kolejka(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(f"{d}/b/docs/{self.M['id']}"); os.makedirs(f"{d}/rap")
            for p in (f"o/sk/docs/{self.M['id']}", "o/wz"): os.makedirs(f"{d}/{p}")
            open(f"{d}/o/sk/docs/{self.M['id']}/{self.M['id']}.pdf", "w").close(); open(f"{d}/o/wz/{self.M['id']}.json", "w").close()
            with open(f"{d}/b/docs/{self.M['id']}/meta.json", "w") as f: json.dump(self.M, f)
            r = self.uruchom("straznik_b.py", f"{d}/b", f"{d}/o", f"{d}/rap/b_r1_s0.raport.json")
            with open(f"{d}/rap/b_r1_s0.raport.json") as f: R = json.load(f)
            self.assertEqual([q.get("autor") for q in R["kolejka"]], [self.M["autor"]], r.stderr)
            self.uruchom("kolejka_b.py", f"{d}/rap", f"{d}/kolejka.jsonl")
            with open(f"{d}/kolejka.jsonl") as f: self.assertEqual([json.loads(l).get("autor") for l in f], [self.M["autor"]])

    def test_kolejka_ponowne_etykietowanie(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(f"{d}/rap"); i = self.M["id"]
            with open(f"{d}/rap/b_r1_s0.meta.jsonl", "w") as f: f.write(json.dumps(self.M) + "\n")
            with open(f"{d}/rap/b_r1_s0.raport.json", "w") as f:
                json.dump(dict(dokumenty={i: dict(stan="do_przegladu", oai=self.M["oai"])}, przeglad=[dict(id=i)], odrzucone=[], kolejka=[], wynik="OK"), f)
            self.uruchom("kolejka_b.py", f"{d}/rap", f"{d}/kolejka.jsonl")
            with open(f"{d}/kolejka.jsonl") as f: self.assertEqual([json.loads(l).get("autor") for l in f], [self.M["autor"]])

    def zbior(self, wpis, tworcy, tresc=b"%PDF proba"):
        sys.modules.setdefault("cechy_b", types.ModuleType("cechy_b"))
        import zbior_b as Z
        class PDF: content = tresc; text = ""
        class REK: content = b""; text = "".join(f"<dc:creator>{t}</dc:creator>" for t in tworcy)
        siec = patch.multiple(Z.K, get=lambda u, **k: REK if "/api/oai/" in u else PDF, harvest=lambda *a, **k: [], log=lambda *a: None, SKIP=set(), T_END=0, SHARD=0, NSH=1)
        with tempfile.TemporaryDirectory() as d, siec:
            with open(f"{d}/kolejka.jsonl", "w") as f: f.write(json.dumps(wpis) + "\n")
            Z.OUT = f"{d}/b"; os.environ["KOLEJKA"] = f"{d}/kolejka.jsonl"
            try: Z.main()
            finally: del os.environ["KOLEJKA"]
            if not os.path.exists(f"{d}/b/zrodla.jsonl"): return []
            with open(f"{d}/b/zrodla.jsonl", encoding="utf-8") as f: return [json.loads(l) for l in f]

    def test_ponowne_pobranie(self):
        self.assertEqual([w["autor"] for w in self.zbior(self.M, [])], ["A. B.; C. D."])
        stary = {k: v for k, v in self.M.items() if k != "autor"}
        self.assertEqual([w["autor"] for w in self.zbior(stary, ["E. F.", "G. H."])], ["E. F.; G. H."])   # wpis sprzed 29.12: autor z rekordu źródła
        self.assertEqual(self.zbior(stary, []), [])                                                          # nadal bez autora: odpada

    def test_zestaw_oceny_nie_wraca_kolejka(self):
        self.assertEqual(self.zbior(dict(self.M, oai="oai:bibliotekanauki.pl:900000002", tytul="Maurycy Jókai - Papuga"), []), [])


if __name__ == "__main__": unittest.main()
