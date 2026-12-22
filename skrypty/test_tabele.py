"""Testy wzorca i oceny tabel. Bez danych z książek."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
import zipfile

from reportlab.pdfgen.canvas import Canvas

sys.path.insert(0, str(Path(__file__).resolve().parent / "ocena_ksiazek"))
import ocena_struktury as oc
import wzorzec


def tab(body, p=1):
    return oc.tabela_epub(oc.etree.fromstring(
        f'<table xmlns="http://www.w3.org/1999/xhtml">{body}</table>'.encode()), p)


H = '<tr><th colspan="2">Rok</th></tr>'
R = '<tr><td>10</td><td>20</td></tr>'


class Tabele(unittest.TestCase):
    def test_pozycje(self):
        for row, f1, nums in [(R, 1, 1), ('<tr><td>20</td><td>10</td></tr>', 1/3, 0),
                              ('<tr><td>1020</td></tr>', 2/5, 0),
                              ('<tr><td>10</td><td>2,0</td></tr>', 2/3, .5)]:
            with self.subTest(row=row):
                result = oc.miara_tabel([tab(H+R)], [tab(H+row)], [])
                self.assertEqual(result["tab_wykryte"], 1)
                self.assertEqual(result["tab_komorki_F1"], f1)
                self.assertEqual(result["tab_liczby"], nums)

    def test_strona_i_pary(self):
        a, b = tab(H+R), tab(H+R, 2)
        r = oc.miara_tabel([a, b], [b, b], [dict(p=3)])
        self.assertEqual((r["tab_wykryte"], r["tab_nadmiar"], r["tab_bez_siatki"]), (1, 1, 1))
        self.assertEqual(r["tab_liczby"], .5)
        self.assertEqual(r["tab_komorki_F1"], .5)

    def test_podzial_tekstu(self):
        t = tab('<tr><td>12<br/>34</td><td><p>1<b>2</b></p><p>34</p></td></tr>')
        self.assertEqual([cell[-1] for cell in t["komorki"]], ["12 34", "12 34"])

    def test_liczby(self):
        self.assertEqual(oc.LICZBA_TAB.findall("-3,14 +4 8.00% 120"), ["-3,14", "+4", "8.00%", "120"])
        t = tab('<tr><td rowspan="2">1</td><td>2</td></tr><tr><td>3</td></tr>')
        self.assertEqual(t["komorki"][-1][:2], [1, 1])

    def test_pdf_epub(self):
        with tempfile.TemporaryDirectory() as d:
            pdf, epub, wz = [str(Path(d)/f) for f in ("a.pdf","a.epub","a.json")]
            c = Canvas(pdf)
            c.rect(10, 600, 200, 60)
            c.line(10, 630, 210, 630)
            c.line(110, 600, 110, 630)
            for x, y, t in [(50, 640, "Rok"), (50, 610, "10"), (150, 610, "20")]:
                c.drawString(x, y, t)
            c.rect(10, 400, 200, 60)
            c.drawString(30, 430, "Ramka z tekstem")
            for y in (300, 315, 330):
                c.drawString(30, y, "Produkt")
                c.drawString(140, y, "42")
            c.save()
            wzorzec.main(pdf, wz, tabele=True)
            w = json.loads(Path(wz).read_text())
            self.assertEqual(len(w["tabele"]), 1)
            self.assertEqual(len(w["bez_siatki"]), 1)
            self.assertEqual(w["tabele"][0]["komorki"], tab(H+R)["komorki"])
            with zipfile.ZipFile(epub, "w") as z:
                z.writestr("a.opf", '<package xmlns="http://www.idpf.org/2007/opf"><manifest><item id="a" href="a.xhtml"/></manifest><spine><itemref idref="a"/></spine></package>')
                z.writestr("a.xhtml", f'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><body><span id="pg0" epub:type="pagebreak"/><table>{H+R}</table></body></html>')
            new = oc.main(epub, wz)
            self.assertEqual(new["tab_komorki_F1"], 1)
            del w["tabele"]
            Path(wz).write_text(json.dumps(w))
            old = oc.main(epub, wz)
            self.assertEqual(old, {key: new[key] for key in old})


if __name__ == "__main__":
    unittest.main()
