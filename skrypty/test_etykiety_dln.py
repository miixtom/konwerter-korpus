"""Testy logiki porównania etykiet (bez pdfminera): python3 -m unittest skrypty/test_etykiety_dln.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from etykiety_dln import zachodzi, porownaj, prf


def w(t, top, bot, x0=50, x1=300, role="tekst", lvl=None, sz=10.0, b=False):
    d = dict(t=t, top=top, bot=bot, x0=x0, x1=x1, role=role, sz=sz, b=b)
    if lvl: d["lvl"] = lvl
    return d


class T(unittest.TestCase):
    def test_zachodzi(self):
        self.assertTrue(zachodzi(w("a", 10, 20), w("b", 12, 22)))
        self.assertFalse(zachodzi(w("a", 10, 20), w("b", 19, 29)))          # 1/10 pionowo
        self.assertFalse(zachodzi(w("a", 10, 20, 0, 40), w("b", 10, 20, 50, 90)))  # obok siebie

    def test_porownaj(self):
        G = [[w("Wstęp", 10, 22, role="nag", lvl=1, sz=14), w("tekst", 30, 40), w("Metody", 50, 60, role="nag", lvl=2),
              w("Wyniki", 70, 80, role="nag", lvl=2, b=True)]]
        R = [[w("Wstęp", 11, 21, role="nag", lvl=1, sz=14), w("tekst", 30, 40, role="nag", lvl=2),
              w("Metody", 50, 60), w("Wyniki", 70, 80, role="nag", lvl=3, b=True)]]
        s, fp, fn, ft, lv, prz = porownaj(R, G, 10.0)
        self.assertEqual((s["tp"], s["fp"], s["fn"]), (2, 1, 1))
        self.assertEqual(fp, {"tekst": 1})
        self.assertEqual(fn, {"tekst": 1})
        self.assertEqual(ft, {"jak tekst (bez sygnału typografii)": 1})
        self.assertEqual(lv, {"zgodny": 1, "inny": 1})
        p, r, f = prf(s)
        self.assertAlmostEqual(p, 2 / 3); self.assertAlmostEqual(r, 2 / 3); self.assertAlmostEqual(f, 2 / 3)

    def test_wzorcowy_dopasowany_raz(self):
        G = [[w("Długi tytuł", 10, 30, role="nag")]]
        R = [[w("Długi", 10, 20, role="nag"), w("tytuł", 20, 30, role="nag")]]   # reguły nie scaliły
        s, fp, *_ = porownaj(R, G, 10.0)
        self.assertEqual((s["tp"], s["fp"], s["fn"]), (1, 1, 0))
        self.assertEqual(fp, {"nag": 1})   # drugi kawałek leży na tym samym nagłówku wzorcowym

    def test_zapis_bledow(self):
        G = [[w("Wstęp", 10, 22, role="nag"), w("Metody", 50, 60, role="nag")]]
        r1 = w("Wstęp", 11, 21, role="nag"); r1["box"] = 1
        r2 = w("Metody", 50, 60); r2.update(box=2, why="nie_pierwszy")
        r3 = w("Etykieta", 90, 100, x0=60, x1=100, role="nag"); r3["box"] = 3
        r4 = w("Obok", 90, 100, x0=200, x1=260); r4["box"] = 4
        zap = []
        porownaj([[r1, r2, r3, r4]], G, 10.0, zap, [[600, 800]], [[[40, 80, 300, 120]]])
        typy = {z["typ"]: z for z in zap}
        self.assertEqual(sorted(z["typ"] for z in zap), ["fn", "fp", "tp"])
        self.assertEqual(typy["fn"]["inna"]["why"], "nie_pierwszy")      # przyczyna odrzucenia z wiersza reguł
        self.assertEqual(typy["fp"]["pasmo"], 1)                          # „Obok” w tym samym pasie
        self.assertEqual(typy["fp"]["graf_n"], 1)
        self.assertAlmostEqual(typy["fp"]["graf_min"], 260 * 40 / (600 * 800), places=4)
        self.assertIsNone(typy["tp"]["graf_min"])

    def test_puste(self):
        s, *_ = porownaj([[]], [[]], 10.0)
        self.assertEqual(prf(s), (0.0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
