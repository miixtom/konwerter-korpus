"""O5 i O6 (#90). Uruchomienie: python3 test_miary_dev.py."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent / "ocena_ksiazek"))
import ocena_struktury as oc
import wzorzec as wz


def line(t, role="tekst", x=10, y=10, sz=10, bold=False):
    return dict(t=t, role=role, x0=x, x1=x+8, top=y, bot=y+sz, sz=sz, b=bold)


def book(pg):
    return dict(body=10, strony=1, strony_wiersze=[pg], spis=[], zakladki=[])


class Miary(unittest.TestCase):
    def test_zakres_z_audytu(self):
        with Path(__file__).with_name("zakres-dev-90.tsv").open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        paginy = set()
        niepewne = set()
        for r in rows:
            doc, p, i, h = r["dokument"], int(r["strona"]), int(r["wiersz"]), r["sha256_16"]
            self.assertRegex(h, r"^[0-9a-f]{16}$")
            if r["zakres"] == "sprawdzone-O5":
                self.assertEqual(i, 0)
                paginy.add((doc, p, h))
            else:
                self.assertEqual(r["zakres"], "niepewne-O6")
                self.assertGreater(i, 0)
                niepewne.add((doc, p, i, h))
        self.assertEqual((len(rows), len(paginy), len(niepewne)), (340, 58, 282))
        self.assertEqual(len(oc.WYJATKI_PAGIN), 9)
        self.assertTrue(oc.WYJATKI_PAGIN <= paginy)

    def test_naglowek_i_zrodlo(self):
        pg = [line("Literatura rozdziału", "pagina", sz=12, bold=True),
              line("Źródło: opracowanie własne", "pagina")]
        w = book(pg)
        wz.oznacz_dev(w, "test", [[]])
        for l in pg:
            l["sprawdzone5"] = True
        out = [("h", oc.norm(pg[0]["t"])), ("cap", oc.norm(pg[1]["t"]))]
        self.assertFalse(oc.trafienie3(w, 1, pg, out))
        pg.append(line("Żywa pagina książki", "pagina"))
        self.assertTrue(oc.trafienie3(w, 1, pg, out+[("p", "żywa pagina książki")]))

    def test_wyjatek_wymaga_trzech_zgodnosci(self):
        l = line("Autor tekstu", "pagina")
        l["sprawdzone5"] = True
        w = dict(body=10, dev90="A")
        with patch.object(oc, "WYJATKI_PAGIN", {("A", 3, hashlib.sha256(b"autor tekstu").hexdigest()[:16])}):
            self.assertEqual(oc.powod_pomijania(w, 3, l), "wyjątek")
            self.assertIsNone(oc.powod_pomijania(w, 4, l))
            self.assertIsNone(oc.powod_pomijania(dict(w, dev90="B"), 3, l))
            self.assertIsNone(oc.powod_pomijania(w, 3, dict(l, t="Drugi autor")))

    def test_numer_tabeli_i_folio(self):
        grid = [('h', y, 0, 60) for y in (0, 30, 60)] + [('v', x, 0, 60) for x in (0, 30, 60)]
        pg = [line("17", "numer", y=85)]
        w = book(pg)
        wz.oznacz_dev(w, "test", [grid])
        self.assertTrue(oc.trafienie3(w, 1, pg, [("tab", "17")]))
        pg.append(line("17"))
        wz.oznacz_dev(w, "test", [grid])
        self.assertFalse(oc.trafienie3(w, 1, pg, [("tab", "17")]))
        self.assertTrue(oc.trafienie3(w, 1, pg, [("tab", "17")]*2))
        self.assertTrue(oc.trafienie3(w, 1, pg, [("p", "17")]))
        self.assertFalse(wz.w_siatce(pg[1], [e for e in grid if e[1] != 30]))

    def test_klasy_list(self):
        for s, why in [("– jak się wydaje – dalej", "kontynuacja"),
                       ("© Wydawca", "symbol"), ("<dopisek>", "symbol"),
                       ("- Wracam - powiedział Jan.", "dialog"),
                       ("* samotna gwiazdka", None), ("1. Punkt", None)]:
            with self.subTest(s=s):
                self.assertEqual(wz.pomylka_listy([line("Zdanie"), line(s, "lista", y=23)], 1), why)
        pg = [line("Działanie obejmuje"), line("– pomiar", "lista", y=23),
              line("– analizę", "lista", y=36), line("1. Odrębny wiersz", y=49)]
        w = book(pg)
        wz.oznacz_dev(w, "test", [[]])
        self.assertFalse(any("rola2" in l for l in pg))

    def test_zakres_i_niepewne(self):
        pg = [line("Zdanie"), line("– kolejny fragment", "lista", y=23),
              line("Źródło: inne", "pagina")]
        w = book(pg)
        h = hashlib.sha256(wz.norm(pg[1]["t"]).encode()).hexdigest()[:16]
        with patch.object(wz, "zakres_dev", return_value={(1, 2, h): "niepewne-O6"}):
            wz.oznacz_dev(w, "test", [[]])
        self.assertNotIn("rola2", pg[1])
        self.assertIsNone(oc.powod_pomijania(w, 1, pg[2]))
        self.assertTrue(oc.trafienie3(w, 1, pg, [("cap", "źródło inne")]))

    def test_rownolegly_pomiar(self):
        pg = [line("Źródło: raport", "pagina"), line("© Wydawca", "lista"),
              line("– pomiar", "lista"), line("– analizę", "lista")]
        w = book(pg)
        blocks = [dict(k=k, p=1, t=t, lvl=0) for k,t in
                  [("cap", "Źródło: raport"), ("li", "pomiar")]]
        with tempfile.TemporaryDirectory() as d, patch.object(oc, "epub_blocks", return_value=(blocks, [])):
            path = Path(d)/"w.json"
            path.write_text(json.dumps(w))
            a = oc.main("", path)
            self.assertNotIn("listy2", a)
            self.assertNotIn("paginy3", a)
            wz.oznacz_dev(w, "test", [[]])
            pg[0]["sprawdzone5"] = True
            path.write_text(json.dumps(w))
            b = oc.main("", path)
        self.assertEqual((b["paginy2"], b["paginy3"]), (1, 0))
        self.assertEqual((b["listy_wzorzec"], b["listy2_wzorzec"]), (3, 2))
        self.assertAlmostEqual(b["listy2"], 2/3)
        for k in ("paginy2", "listy_F1", "listy_F1_v3", "bow_F1"):
            self.assertEqual(a[k], b[k])


if __name__ == "__main__":
    unittest.main()
