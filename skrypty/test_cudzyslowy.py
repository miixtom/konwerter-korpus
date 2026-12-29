#!/usr/bin/env python3
"""Reguła cudzysłowów: znak zmienia tylko dowód z obrazu, tekst poza cudzysłowami nigdy się nie zmienia. python3 -m unittest skrypty/test_cudzyslowy.py"""
import os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cudzyslowy as C


class Regula(unittest.TestCase):
    def test_popraw(self): self.assertEqual(C.decyzja('"Yes," he said, "don\'t."', "“Yes,” he said, “don’t.”", "pochyły"), ("popraw", "“Yes,” he said, “don’t.”"))
    def test_bledy_odczytu_nie_wchodza(self): self.assertEqual(C.decyzja('He paid 12 at "Rome"', "He pald 13 at “Rorne”", "pochyły")[1], "He paid 12 at “Rome”")
    def test_brak_dowodu(self):
        for o in ("Yes”", '“Yes"', "*Yes”", "Yes"): self.assertEqual(C.decyzja('"Yes"', o, "pochyły"), ("odrzuć", '"Yes"'))
    def test_prosty_druk(self):
        self.assertEqual(C.decyzja("residents' age", "residents' age", "prosty")[0], "bez zmian")
        self.assertEqual(C.decyzja("residents' age", "residents’ age", "prosty")[0], "odrzuć")      # złudzenie oficjalnego modelu
    def test_prosty_odczyt_w_pochylym(self): self.assertEqual(C.decyzja("there's none", "there's none", "pochyły")[0], "odrzuć")
    def test_niepewny(self): self.assertEqual(C.decyzja("there's none", "there’s none", "niepewny")[0], "odrzuć")
    def test_prim(self):
        for t in ("S and S', when", "Latitude 15' South"): self.assertEqual(C.decyzja(t, t.replace("'", "’"), "pochyły")[0], "odrzuć")
        self.assertEqual(C.decyzja("I'm, debtors' law", "I’m, debtors’ law", "pochyły")[0], "popraw")
    def test_zla_strona(self): self.assertEqual(C.decyzja('said "no', "said ”no", "pochyły")[0], "odrzuć")
    def test_bez_prostych(self): self.assertEqual(C.decyzja("„tak” 1918", "cokolwiek", "niepewny"), ("bez zmian", "„tak” 1918"))
    def test_dokument(self):
        self.assertEqual(C.dokument([("'", "’")] * 8 + [("'", "'")] * 2), "pochyły"); self.assertEqual(C.dokument([("'", "'")] * 9 + [("'", "’")]), "prosty")
        self.assertEqual(C.dokument([("'", "’")] * 2), "niepewny"); self.assertEqual(C.dokument([("'", "’"), ("'", "'")] * 5), "niepewny")
    def test_pliki(self):
        """Publikacje z PDF nietknięte, linia bez dowodu usunięta razem z obrazem."""
        with tempfile.TemporaryDirectory() as d:
            L = {"WS-1_en_1_1": ("don't", "don’t"), "WS-1_en_1_2": ("can't", "can’t"), "WS-1_en_1_3": ("won't", "won’t"), "WS-1_en_1_4": ("isn't", "isnt"), "BN-1_en_1_1": ("residents'", "residents’")}
            for k, (t, _) in L.items(): open(f"{d}/{k}.jpg", "w").close(); open(f"{d}/{k}.gt.txt", "w").write(t + "\n")
            with mock.patch("czyste_linie.odczyt", lambda f, lg: L[os.path.basename(f)[:-4]][1]), mock.patch.object(sys, "argv", ["x", d]), mock.patch("builtins.print"): C.main()
            self.assertEqual(open(f"{d}/WS-1_en_1_1.gt.txt").read(), "don’t\n"); self.assertFalse(os.path.exists(f"{d}/WS-1_en_1_4.jpg")); self.assertFalse(os.path.exists(f"{d}/WS-1_en_1_4.gt.txt"))
            self.assertEqual(open(f"{d}/BN-1_en_1_1.gt.txt").read(), "residents'\n")


if __name__ == "__main__": unittest.main()
