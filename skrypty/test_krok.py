#!/usr/bin/env python3
"""Słaby tekst (wzorzec i czytelność) oraz średnia wag: tylko dane sztuczne."""
import os, random, struct, subprocess, sys, tempfile, unittest
import numpy as np
from PIL import Image
SK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SK)
import slaby_tekst as S, srednia_wag as W


class Slaby(unittest.TestCase):
    def setUp(self): self.a = np.full((36, 400), 235, np.float32); self.a[8:28, 20:380:12] = 40; self.a[8:28, 21:380:12] = 40; self.a[8:28, 22:380:12] = 40
    def test_tekst_slabszy_ale_widoczny(self):
        for r in S.RODZAJE:
            for z in range(40):
                b = S.oslab(self.a, r, random.Random(z), np.random.default_rng(z)); self.assertEqual(b.shape, self.a.shape); t = 235 - b[12:24, 20:380]
                self.assertLess(t.mean(), (235 - self.a[12:24, 20:380]).mean() + 1, r)
                slupki = (235 - b[8:28, 20:380:12]).max(0); self.assertGreater(slupki.min(), 20 if r in ("rozmyta", "drobna") else S.MIN_TUSZ - 1, r)      # żaden znak nie znika
                self.assertGreater(b[:, :8].mean(), 225, r)                                                                                          # papier zostaje
    def test_kopie(self):
        with tempfile.TemporaryDirectory() as t:
            for i in range(30): Image.fromarray(self.a.astype(np.uint8)).save(f"{t}/BN-1_en_1_{i}.jpg"); open(f"{t}/BN-1_en_1_{i}.gt.txt", "w").write(f"rok 18{i}\n")
            subprocess.run([sys.executable, f"{SK}/slaby_tekst.py", t, "1"], check=True, capture_output=True); K = [f for f in os.listdir(t) if f.endswith("zw.gt.txt")]; self.assertEqual(len(K), 30)
            for f in K: self.assertEqual(open(f"{t}/{f}").read(), open(f"{t}/{f.replace('zw', '')}").read())


class Srednia(unittest.TestCase):
    def plik(self, z, d=(20, 30)):
        g = np.random.default_rng(z); return b"abc" + b"".join(struct.pack("<iid", *d, 0.0) + g.normal(0, 1, d[0] * d[1]).astype("<f8").tobytes() for _ in range(3)) + b"koniec"
    def test_srednia(self):
        a, b = self.plik(1), self.plik(2); w, m, n, r = W.srednia([a, b]); self.assertEqual((m, n, r), (3, 1800, 0)); x = lambda p: np.frombuffer(p, "<f8", 600, 19); np.testing.assert_allclose(x(w), (x(a) + x(b)) / 2)
        self.assertEqual(W.srednia([a, a])[0], a)
    def test_inna_siec(self):
        for zly in (self.plik(2, (20, 31)), b"x" * len(self.plik(1))):
            with self.assertRaises(SystemExit): W.srednia([self.plik(1), zly])
if __name__ == "__main__": unittest.main()
