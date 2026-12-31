#!/usr/bin/env python3
import contextlib, io, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import podsumuj_sf10 as K
DOK = [("stare", "en", "WS-en-1", 60, 190), ("stare", "pl", "WS-pl-1", 190, 160), ("nowe", "en", "BN-1p1", 560, 540), ("nowe", "en", "PLOS-1p1", 1200, 1000)]
def rek(m, d, zm):
    ty, j, i, s, ld = d; r = dict(wersja=m + ("@eng" if j == "en" else ""), typ=ty, jezyk=j, id=i, bow=90.0, lg=s, lm=0, ld=ld); r.update(zm(m, i, r) or {}); r["lb"] = r["lg"] + r["lm"] + r["ld"]; return r
class Test(unittest.TestCase):
    def dane(self, zm=lambda m, i, r: None, dawny=lambda m, i, r: None, bez=None, bez_dawnego=None):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); os.makedirs(t.name + "/dod/1")
        json.dump([rek(m, d, zm) for m in ("obecny", *K.NOWE) for d in DOK if (m, d[2]) != bez], open(t.name + "/wynik_0.json", "w"))
        json.dump([rek(m, d, dawny) for m in ("obecny", *K.PARY.values()) for d in DOK if (m, d[2]) != bez_dawnego], open(t.name + "/dod/1/wynik_0.json", "w")); return t.name
    def wynik(self, *a, **k):
        d = self.dane(*a, **k); sys.argv = ["x", d, d + "/dod"]
        with contextlib.redirect_stdout(io.StringIO()) as o: K.main()
        return o.getvalue()
    def test_rowny_przechodzi(self): self.assertIn("progi spełnione", self.wynik())
    def test_stosunek_kazdego_losowania(self):      # b lepszy nie ratuje a
        o = self.wynik(lambda m, i, r: dict(ld=r["ld"] + 60) if m == "SF10a" and i == "WS-en-1" else dict(ld=r["ld"] - 60) if m == "SF10b" and i == "WS-en-1" else None); self.assertIn("✗ SF10a: stosunek", o); self.assertIn("✓ SF10b: stosunek", o); self.assertIn("progi niespełnione", o)
    def test_wyrazy(self): self.assertIn("✗ SF10b: wyrazy", self.wynik(lambda m, i, r: dict(bow=89.69) if m == "SF10b" and i == "BN-1p1" else None))
    def test_grupa_na_sredniej(self):
        zm = lambda x: lambda m, i, r: dict(lg=r["lg"] + x) if m == "SF10a" and i == "WS-en-1" else None
        self.assertIn("✓ średnia, stare ang.: zgubione", self.wynik(zm(20))); self.assertIn("✗ średnia, stare ang.: zgubione", self.wynik(zm(21)))
    def test_zamiana_dodanych_na_zgubione(self): self.assertIn("✗ średnia, wsp. ang. spoza BN: zgubione", self.wynik(lambda m, i, r: dict(lg=r["lg"] + 100, ld=r["ld"] - 100) if m in K.NOWE and i == "PLOS-1p1" else None))
    def test_inny_pomiar(self):
        with self.assertRaises(SystemExit) as e: self.wynik(dawny=lambda m, i, r: dict(lg=r["lg"] + 1, ld=r["ld"] - 1) if (m, i) == ("obecny", "BN-1p1") else None)
        self.assertIn("INNY POMIAR", str(e.exception))
    def test_brak_dawnego_pomiaru(self):      # uwaga Codexa: brakujący dokument nie może być pominięty po cichu
        with self.assertRaises(SystemExit) as e: self.wynik(bez_dawnego=("obecny", "BN-1p1"))
        self.assertIn("bez pary: 1", str(e.exception))
    def test_brak(self):
        with self.assertRaises(SystemExit) as e: self.wynik(bez=("SF10b", "BN-1p1"))
        self.assertIn("NIEPEŁNE", str(e.exception))
if __name__ == "__main__": unittest.main()
