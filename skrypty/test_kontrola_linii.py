#!/usr/bin/env python3
"""Bramka danych OCR: dokument z listy przechodzi; obcy plik, inna suma, inny adres i zła część podziału zatrzymują przebieg."""
import json, os, subprocess, sys, tempfile, unittest
SK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SK)
from czyste_linie import dobor2, grupa, luzny, odlozone_luzne, podzial, rozstrz, xx
D = json.loads(open(f"{SK}/../dane/czyste/lista.jsonl", encoding="utf-8").readline())


class Bramka(unittest.TestCase):
    def uruchom(self, zmiana=None, obcy=None, czesc=None):
        d = dict(D, dok=f"{D['id']}_{D['jezyk']}", podzial=podzial(D), **{}); d.update(zmiana or {})
        with tempfile.TemporaryDirectory() as t:
            k = f"{t}/x/linie/{czesc or d['podzial']}"; os.makedirs(k); open(f"{t}/z.jsonl", "w").write(json.dumps(d) + "\n")
            for n in [f"{D['id']}_{D['jezyk']}a_1_00"] + ([obcy] if obcy and "." not in obcy else []): open(f"{k}/{n}.jpg", "w").close(); open(f"{k}/{n}.gt.txt", "w").write("x")
            if obcy and "." in obcy: open(f"{k}/{obcy}", "w").close()
            r = subprocess.run([sys.executable, f"{SK}/kontrola_linii.py", f"{t}/x", f"{t}/z.jsonl"], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k != "PRYWATNE_SHA256"} | self.env)
        return r.returncode, r.stdout
    env = {}

    def test_dobry(self): k, o = self.uruchom(); self.assertEqual(k, 0, o); self.assertIn("sprawdzono listę dozwoloną", o)
    def test_obca_linia(self): k, o = self.uruchom(obcy="N0123_en_1_00"); self.assertEqual(k, 1); self.assertIn("linia bez źródła", o)
    def test_obcy_pdf(self): k, o = self.uruchom(obcy="ksiazka.pdf"); self.assertEqual(k, 1); self.assertIn("obcy plik", o)
    def test_suma(self): k, o = self.uruchom(dict(sha256="0" * 64)); self.assertEqual(k, 1); self.assertIn("suma inne niż", o)
    def test_adres(self): self.assertEqual(self.uruchom(dict(adres="file:///sdcard/ksiazka.pdf"))[0], 1)
    def test_spoza_listy(self): k, o = self.uruchom(dict(id="BN-1", adres="https://bibliotekanauki.pl/articles/1.pdf")); self.assertEqual(k, 1); self.assertIn("spoza listy dozwolonej", o)
    def test_podzial(self): self.assertEqual(self.uruchom(czesc="test" if podzial(D) != "test" else "trening")[0], 1)
    def test_dobor2(self):
        L = [json.loads(l) for l in open(f"{SK}/../dane/czyste/dobor_stare2.jsonl", encoding="utf-8")]; self.assertEqual({podzial(d) for d in L}, {"dobor"})
        U = [json.loads(l) for l in open(f"{SK}/../dane/czyste/linie/zrodla.jsonl", encoding="utf-8")]; self.assertFalse({grupa(d) for d in U} & dobor2())
        self.assertEqual({d["podzial"] for d in U if podzial(d) != d["podzial"]}, set())
    def test_odlozone(self):
        """Inny tom dzieła odłożonego do oceny nie wchodzi do treningu (uwaga Codexa, PR 30)."""
        z = json.loads(open(f"{SK}/../dane/czyste/rozstrz_stare.jsonl", encoding="utf-8").readline()); self.assertIn(grupa(dict(z, tytul=z["tytul"] + ", tom 2")), (rozstrz() | xx()))
        U = [json.loads(l) for k in ("linie", "linie2") for l in open(f"{SK}/../dane/czyste/{k}/zrodla.jsonl", encoding="utf-8")]
        self.assertFalse({grupa(d) for d in U if d["podzial"] == "trening"} & (rozstrz() | xx())); self.assertFalse({luzny(d) for d in U if d["podzial"] == "trening"} & odlozone_luzne())
        self.assertEqual(luzny(dict(tytul="Johnson - Rambler 3")), luzny(dict(tytul="Johnson - The Rambler 1")))
        k, o = self.uruchom(dict(tytul=z["tytul"] + ", tom 2", zrodlo="Wikiźródła", podzial="trening"), czesc="trening")
        self.assertEqual(k, 1); self.assertIn("odłożone do oceny", o)
    def test_prywatna(self):
        self.env = {"PRYWATNE_SHA256": D["sha256"]}; k, o = self.uruchom(); self.assertEqual(k, 1); self.assertNotIn(D["sha256"], o)


if __name__ == "__main__": unittest.main()
