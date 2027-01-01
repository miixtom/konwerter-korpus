"""Odzyskiwanie wierszy odrzuconych przez brzeg: śmieć, prawdziwy znak, trudny tekst, sam śmieć, przypisy."""
import difflib, re, sys, os, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trudne_brzegi as T, prep_k4
from PIL import Image
key = lambda w: re.sub(r"[^\w]", "", w.lower()); IM = Image.new("L", (2000, 1000), 255); HY = "-"
WZ = ["the old house stood upon the hill", "while many years later a stranger came", "and every winter the storms returned again"]


def uruchom(ocr, czyta, przypisy=False, wz=WZ):
    """ocr: wiersze odczytu; czyta: co drugi czytnik widzi w badanym wierszu."""
    G = " ".join(wz).split(); L = [[(w, 50 * k, 60 * n, 45, 40) for k, w in enumerate(l.split())] for n, l in enumerate(ocr)]
    o2g = {}; sm = difflib.SequenceMatcher(None, [key(w[0]) for l in L for w in l], [key(x) for x in G], autojunk=False)
    for tag, a, b, c, d in sm.get_opcodes():
        if tag == "equal": o2g.update({a + k: (c + k, True) for k in range(b - a)})
        elif tag == "replace" and b - a == d - c: o2g.update({a + k: (c + k, False) for k in range(b - a)})
    return T.szukaj(L, o2g, G, {n for n in range(len(ocr)) if n != 1}, key, HY, IM, przypisy, czytaj=lambda im: czyta)


class Brzegi(unittest.TestCase):
    def test_smiec_z_lewej(self): self.assertEqual(uruchom([WZ[0], "1 " + WZ[1], WZ[2]], WZ[1]), [(1, "l", WZ[1])])
    def test_smiec_z_obu(self): self.assertEqual(uruchom([WZ[0], ". " + WZ[1] + " 7", WZ[2]], WZ[1]), [(1, "b", WZ[1])])
    def test_przestankowanie_z_odstepem(self):
        wz = [WZ[0], WZ[1] + "?", WZ[2]]; self.assertEqual(uruchom([WZ[0], WZ[1] + " ?", WZ[2]], WZ[1] + " ?", wz=wz), [(1, "t", WZ[1] + "?")])
        wz = [WZ[0], "“" + WZ[1], WZ[2]]; self.assertEqual(uruchom([WZ[0], "“ " + WZ[1], WZ[2]], WZ[1], wz=wz), [(1, "t", "“" + WZ[1])])
    def test_numer_w_druku(self): self.assertEqual(uruchom([WZ[0], "1 " + WZ[1], WZ[2]], "1 " + WZ[1]), [])
    def test_odsylacz_na_koncu(self): self.assertEqual(uruchom([WZ[0], WZ[1] + " 2", WZ[2]], WZ[1] + "2"), [])
    def test_strona_z_przypisami(self): self.assertEqual(uruchom([WZ[0], "1 " + WZ[1], WZ[2]], WZ[1], True), [])
    def test_trudny_poczatek(self): self.assertEqual(uruchom([WZ[0], "vvh1le " + WZ[1][6:], WZ[2]], WZ[1]), [(1, "t", WZ[1])])
    def test_trudny_niepotwierdzony(self): self.assertEqual(uruchom([WZ[0], "vvh1le " + WZ[1][6:], WZ[2]], "zupełnie inny tekst w tym miejscu"), [])
    def test_bez_pewnego_sasiada(self): self.assertEqual(uruchom([WZ[0][:-5] + " h1ll", "x " + WZ[1], WZ[2]], WZ[1]), [])
    def test_sam_smiec(self): self.assertEqual(uruchom([WZ[0], "1 ,", WZ[1]], "", wz=WZ[:2]), [(1, "j", "¤")])
    def test_sama_liczba_w_druku(self): self.assertEqual(uruchom([WZ[0], "17", WZ[1]], "17", wz=WZ[:2]), [])


class Strony(unittest.TestCase):
    P = lambda s, n, t: dict(n=n, paras=[t])
    def test_odlegle_strony_sie_nie_skleja(self): self.assertEqual(prep_k4.join_pages([self.P(5, "the exam-"), self.P(6, "ple here"), self.P(90, "other")]), ["the example here", "other"])
    def test_odlegle(self): self.assertEqual(prep_k4.join_pages([self.P(6, "the exam-"), self.P(90, "ple here")]), ["the exam-", "ple here"])


if __name__ == "__main__": unittest.main()
