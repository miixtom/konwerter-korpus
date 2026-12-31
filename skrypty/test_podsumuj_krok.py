#!/usr/bin/env python3
import contextlib, io, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import podsumuj_krok as K
M = ["obecny", *K.ODN, *(p for w in K.WAR.values() for p in w)]; DOK = [("stare", "en", "WS-en-1"), ("stare", "pl", "WS-pl-1"), ("nowe", "en", "BN-1p1"), ("nowe", "en", "PLOS-1p1")]
class Test(unittest.TestCase):
    def dane(self, zm=lambda m, i, r: r):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        R = [zm(m, i, dict(wersja=m + ("@eng" if j == "en" else ""), typ=ty, jezyk=j, id=i, bow=90.0, ld=10, lg=5, lm=5, lb=20)) for m in M for ty, j, i in DOK]
        json.dump([r for r in R if r], open(t.name + "/wynik_0.json", "w")); return t.name
    def test_wybor(self):
        def zm(m, i, r): r.update(lb=18 if m[:3] == "SF1" else 10 if m == "K10a" else 20); r.update(bow=80 if m[:2] == "F1" else 90, lb=5 if m[:2] == "F1" else r["lb"]); return r
        W, n, t = K.werdykt(*K.licz(K.wczytaj(self.dane(zm)))); self.assertEqual(n, "SF1"); self.assertIn("próba rozstrzygająca", t)      # F1 lepszy w liczbach, ale traci wyrazy; K10 tylko odniesienie
    def test_za_slaby(self): self.assertIn("bez próby", K.werdykt(*K.licz(K.wczytaj(self.dane(lambda m, i, r: dict(r, lb=20 if m == "obecny" else 22)))))[2])
    def test_brak_przepisu(self): self.assertIn("BRAK", K.werdykt(*K.licz(K.wczytaj(self.dane(lambda m, i, r: dict(r, bow=90 if m == "obecny" else 89)))))[2])
    def test_brak_dokumentu(self):
        with self.assertRaises(SystemExit): K.wczytaj(self.dane(lambda m, i, r: None if (m, i) == ("S1a", "WS-en-1") else r))
    def test_brak_u_wszystkich(self): self.assertEqual(len(K.wczytaj(self.dane())["K1a", "stare ang."]), 1)
    def test_wydruk(self):
        with contextlib.redirect_stdout(io.StringIO()) as o: sys.argv = ["x", self.dane()]; K.main()
        self.assertIn("WNIOSEK", o.getvalue())
if __name__ == "__main__": unittest.main()
