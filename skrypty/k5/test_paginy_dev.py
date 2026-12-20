import unittest
from paginy_dev import wzorzec, ocen
from ocena_struktury import listy_v3, cele_druku


class Kontrole(unittest.TestCase):
    def test_listy(self):
        self.assertEqual(listy_v3(4,0,None), (0., "pominięte"))
        self.assertEqual(listy_v3(0,0,None), (None, "brak"))
        self.assertEqual(listy_v3(0,2,None), (None, "nadmiar"))
        self.assertEqual(listy_v3(5,2,.4), (.4, "pomiar"))

    def test_spis(self):
        self.assertEqual(cele_druku(None), [])
        self.assertEqual(cele_druku({"spis":[{"ok":False}]*8}), [])
        self.assertEqual(len(cele_druku({"spis":[{"ok":True}]*5})),5)

    def test_pagina(self):
        for i in range(3):
            wzor = list(wzorzec(i))
            bloki = [dict(p=r["p"], k="p", t=r["tekst"]) for r in wzor]
            bloki += [dict(p=r["p"], k="h", t=r["tytul"]) for r in wzor if r["tytul"]]
            self.assertEqual(ocen(bloki, wzor), dict(kontrola_w4=12, tytuly=3, naglowki=3, paginy=0, numery=0))
            bloki.pop()
            bloki.append(dict(p=2, k="h", t=wzor[1]["pagina"]+" 4"))
            bloki[0]["t"] = bloki[0]["t"].replace("nie ", "")
            self.assertEqual(ocen(bloki, wzor), dict(kontrola_w4=11, tytuly=2, naglowki=2, paginy=1, numery=1))


if __name__ == "__main__":
    unittest.main()
