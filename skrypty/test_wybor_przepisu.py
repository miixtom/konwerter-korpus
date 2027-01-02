"""Werdykt S i G na zmyślonych liczbach: każda droga wyboru i każdy próg osobno."""
import io, json, os, subprocess, sys, tempfile
SK = os.path.dirname(os.path.abspath(__file__))
IDS = [("WS-en-%d_en" % i, "stare", "en") for i in range(8)] + [("WS-pl-%d_pl" % i, "stare", "pl") for i in range(8)] + [("BN-%d_enp0" % i, "nowe", "en") for i in range(8)] + [("DOI-%d_enp0" % i, "nowe", "en") for i in range(8)]
def plik(kat, ids, modele):
    """modele: nazwa → (błędy na dokument według typu, wyrazy)"""
    os.makedirs(kat); R = []
    for m, (bl, w) in modele.items():
        for i, t, j in ids: b = bl(i, t, j); R.append(dict(id=i, typ=t, jezyk=j, wersja=m + ("@eng" if j == "en" else ""), lb=b, ld=b // 2, lg=b - b // 2, lm=0, bow=90 + w))
    json.dump(R, open(kat + "/wynik_0.json", "w"))
def werdykt(g, s, gx=90, sx=80, wx=0.1, zmiana=None):
    with tempfile.TemporaryDirectory() as T:
        st = lambda v: (lambda i, t, j: v)
        D = {"obecny": (st(100), 0), **{"G" + z: (st(g + k), 0.1) for k, z in enumerate("abcd")}, **{"S" + z: (st(s + k), 0.1) for k, z in enumerate("abcd")}}; X = {"obecny": (st(100), 0), **{"G" + z: (st(gx + k), wx) for k, z in enumerate("abcd")}, **{"S" + z: (st(sx + k), wx) for k, z in enumerate("abcd")}}
        if zmiana: zmiana(D, X)
        plik(T + "/d", IDS, D); plik(T + "/x", IDS[:8], X); r = subprocess.run([sys.executable, SK + "/wybor_przepisu.py", T + "/d", T + "/x"], capture_output=True, text=True); return r.returncode, r.stdout.strip().split("\n")[-1], r.stdout + r.stderr
def sprawdz(w, c, op): assert w[0] == 0 and w[1] == "WERDYKT: " + c, op + "\n" + w[2]
sprawdz(werdykt(90, 85), "S", "S lepsze wszędzie"); sprawdz(werdykt(85, 90, 80, 90), "G", "G lepsze"); sprawdz(werdykt(90, 85, 90, 110), "G", "S psuje XX")
sprawdz(werdykt(120, 120), "żaden z tych przepisów", "oba gorsze od obecnego"); sprawdz(werdykt(90, 85, wx=-0.5), "żaden z tych przepisów", "wyrazy na XX")
def gorsze_na_dawnych(D, X):                                      # S przegrywa z G tylko w grupach z dawnego generatora: nie liczy się, dopóki mieści się w progach
    for z in "abcd": D["S" + z] = (lambda i, t, j: 80 if t == "stare" else 99, 0.1)
sprawdz(werdykt(90, 85, zmiana=gorsze_na_dawnych), "S", "dawny generator nie rozstrzyga")
def dwie_pary(D, X):
    for z, v in zip("abcd", (60, 60, 95, 95)): D["S" + z] = (lambda i, t, j, v=v: v, 0.1); X["S" + z] = (lambda i, t, j, v=v: v, 0.1)
sprawdz(werdykt(90, 85, zmiana=dwie_pary), "G", "tylko 2 z 4 par")
def brak(D, X): D.pop("Sd")
assert werdykt(90, 85, zmiana=brak)[0] == 1, "brak losowania musi przerwać"
print("wybor_przepisu: 8 z 8")
