import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from niezgodne import zapisz
import random
from proba_o2 import dopasuj, z_roznych_dokumentow


class TestNiezgodne(unittest.TestCase):
    def test_suma_poziomow(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "rows"
            zapisz(out, np.array([[.4, .3, .3], [.8, .1, .1], [.2, .7, .1]]), .5,
                   [1, 2], ["tekst", "nag1", "nag2"], [0, 1, 1], [0, 0, 0], [1, 3, 5],
                   ["a"], {"a": {"oai": "a"}}, np.arange(6).reshape(6, 1),
                   [1, 3, 5], ["x"], False)
            rows = list(map(json.loads, out.read_text().splitlines()))
            self.assertEqual([(r["typ"], r["p"], r["f"]["x"]) for r in rows],
                             [("FP", 1, 1), ("FN", 3, 3)])

    def test_proba(self):
        rows = [{"oai": k} for k in "aaaaabcc"]
        sample = z_roznych_dokumentow(rows, random.Random(3))
        self.assertEqual(len(rows), len(sample))
        self.assertEqual({r["oai"] for r in sample[:3]}, set("abc"))

    def test_jednoznacznosc(self):
        f = dict(y0=.1, y1=.2, x0=.3, x1=.4, chars=5)
        row = ("Tytuł", [.1, .2, .3, .4])
        self.assertEqual(dopasuj(f, [row]), "Tytuł")
        self.assertIsNone(dopasuj(f, [row, row]))
        self.assertIsNone(dopasuj(dict(f, chars=20), [row]))


if __name__ == "__main__":
    unittest.main()
