#!/usr/bin/env python3
"""Podsumowanie oceny K8: niepełny wynik nie może wyglądać na udany, a wykluczone dokumenty są wypisane. Uruchomienie: python3 skrypty/test_podsumuj_k8.py"""
import json, os, pathlib, subprocess, sys, tempfile, unittest
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "podsumuj_k8.py")
def w(ID, wersja, **k): return dict(dict(wersja=wersja, typ="nowe", id=ID, jezyk="pl", ok=True, cer=1.0, bow=99.0, li=5, lg=0, lm=0, ld=1, lb=1), **k)
def para(ID, **k): return [w(ID, v, **k) for v in ("obecny", "nowy")]
def rozb(ID, v): return dict(wersja=v, typ="nowe", id=ID, jezyk="pl", ok=False, cer=None, s=1, rozbity=True)

class Podsumowanie(unittest.TestCase):
    def licz(self, czesci, env="14", nazwy=None):
        with tempfile.TemporaryDirectory() as t:
            for i, c in enumerate(czesci): pathlib.Path(t, nazwy[i] if nazwy else f"wynik_k8_77_{i}.json").write_text(json.dumps(c))
            r = subprocess.run([sys.executable, S, f"{t}/w.out", "obecny", "nowy"], cwd=t, capture_output=True, text=True, env={k: v for k, v in dict(os.environ, CZESCI=env).items() if v})
            self.assertEqual(r.stderr, ""); return r.returncode, r.stdout, json.loads(pathlib.Path(t, "w.out").read_text(encoding="utf-8"))
    def pelne(self): return [para(f"D{i}") for i in range(14)]
    def test_pelny(self):
        k, t, o = self.licz(self.pelne()); self.assertEqual((k, o["braki"], o["wykluczone"], o["dokumentow"]), (0, [], {}, 14)); self.assertIn("wykluczonych 0", t)
    def test_same_puste_czesci(self):      # przypadek 1 z przeglądu
        k, _, o = self.licz([[]] * 14); self.assertEqual(k, 1); self.assertEqual(sum("pusta część" in b for b in o["braki"]), 14)
    def test_jedna_pusta_czesc(self):
        c = self.pelne(); c[3] = []; k, t, _ = self.licz(c); self.assertEqual(k, 1); self.assertIn("pusta część wynik_k8_77_3.json", t)
    def test_brak_wiersza_modelu(self):      # przypadek 2 z przeglądu
        c = self.pelne(); c[5].append(w("X", "obecny")); k, t, o = self.licz(c); self.assertEqual(k, 1)
        self.assertIn("bez wiersza: nowy: 1", o["braki"]); self.assertIn("wykluczone 1: nowe pl: bez wiersza (nowy)", t)
    def test_brak_calego_modelu(self):
        k, _, o = self.licz([[w(f"D{i}", "obecny")] for i in range(14)]); self.assertEqual(k, 1); self.assertIn("bez wiersza: nowy: 14", o["braki"])
    def test_rozbity_jest_wypisany(self):
        c = self.pelne(); c[0] += [rozb("R", "obecny"), rozb("R", "nowy")]; k, t, o = self.licz(c); self.assertEqual((k, o["braki"]), (0, []))
        self.assertIn("dokumentów 15, w porównaniu 14, wykluczonych 1", t); self.assertIn("wykluczone 1: nowe pl: rozbity wzorzec", t); self.assertEqual(sum(o["wykluczone"].values()), 1)
    def test_bez_miar(self):
        c = self.pelne(); c[0] += [w("M", "obecny"), w("M", "nowy", bow=None)]; k, t, o = self.licz(c); self.assertEqual(k, 1)
        self.assertIn("bez CER lub zgodności wyrazów: nowy: 1", o["braki"]); self.assertIn("wykluczonych 1", t)
    def test_brak_czesci_i_dokumentu(self):
        c = self.pelne()[:13]; c[0][1] = dict(wersja="nowy", typ="nowe", id="D0", jezyk="pl", ok=False, brak="konwersja: 1"); k, _, o = self.licz(c); self.assertEqual(k, 1)
        self.assertEqual(o["braki"], ["brak części 13", "bez wyniku: nowy, konwersja: 1: 1"])
    def test_dwa_przebiegi_i_powtorzenie(self):
        k, _, o = self.licz(self.pelne() + [para("D0")], nazwy=[f"wynik_k8_77_{i}.json" for i in range(14)] + ["wynik_k8_78_0.json"]); self.assertEqual(k, 1)
        self.assertTrue(any("część 0 jest dwa razy" in b for b in o["braki"])); self.assertIn("powtórzony dokument: nowy: 1", o["braki"])
    def test_bez_czesci_tylko_ostrzega(self): k, t, _ = self.licz([[]], env=""); self.assertEqual(k, 0); self.assertIn("NIEPEŁNE", t)

if __name__ == "__main__": unittest.main()
