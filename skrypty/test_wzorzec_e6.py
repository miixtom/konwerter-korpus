"""Testy pomocników reguł E6 w wzorzec.py (wymaga pdfminer.six i pypdf): python3 -m unittest skrypty/test_wzorzec_e6.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wzorzec as WZ


class T(unittest.TestCase):
    def test_wersaliki(self):
        self.assertTrue(WZ.wersaliki("METHOD AND APPARATUS FOR TILE"))
        self.assertTrue(WZ.wersaliki("17. QUARTERLY FINANCIAL DATA (UNAUDITED)"))
        self.assertFalse(WZ.wersaliki("Deploying MySQL on Linux"))
        self.assertFalse(WZ.wersaliki("ABC"))          # za mało liter
        self.assertFalse(WZ.wersaliki("12 345"))

    def test_poczatek(self):
        for t in ("[0138] PROCEDE DE FABRICATION", "pullSource.sh", "pingService.sh and apiTest.sh", "iPhone setup",
                  "„Cytat” w tytule", "(Nota) Tytuł"):
            self.assertTrue(WZ.poczatek_e6(t), t)
        for t in ("syslog logging", "and then the", "(a) cost"):
            self.assertFalse(WZ.poczatek_e6(t), t)

    def test_nazwa_pliku(self):
        for t in ("8456TOC.fm", "8456ch_Virtualization_Concepts.fm", "C:\\docs\\a.doc", "/usr/share/x"):
            self.assertTrue(WZ.NAZWA_PLIKU.search(t), t)
        for t in ("Chapter 1. Introduction", "Rozdział 3", "e.g. this", "Index"):
            self.assertFalse(WZ.NAZWA_PLIKU.search(t), t)

    def test_bez_flagi(self):
        self.assertEqual(WZ.E6, set(), "WZ_E6 ustawione w środowisku testu — etykiety bazowe nie byłyby bazowe")


if __name__ == "__main__":
    unittest.main()
