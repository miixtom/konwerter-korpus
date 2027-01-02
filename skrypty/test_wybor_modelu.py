"""Wybór modelu na zmyślonych liczbach."""
import os, subprocess, sys, tempfile
import test_wybor_przepisu as T
def wybor(M, MX=None, kand="Pz,S4"):
    st = lambda v: (lambda i, t, j: v); z = lambda M: {"obecny": (st(100), 0), **{m: (st(v), w) for m, (v, w) in M.items()}}
    with tempfile.TemporaryDirectory() as K:
        T.plik(K + "/d", T.IDS, z(M)); T.plik(K + "/x", T.IDS[:8], z(MX or M)); r = subprocess.run([sys.executable, T.SK + "/wybor_modelu.py", K + "/d", K + "/x", kand], capture_output=True, text=True); return r.returncode, r.stdout.strip().split("\n")[-1]
assert wybor({"Pz": (80, .1), "S4": (85, .1)}) == (0, "WYBÓR: Pz"); assert wybor({"Pz": (90, .1), "S4": (85, .1), "Pa": (50, .1)}) == (0, "WYBÓR: S4"), "Pa nie jest kandydatem"
assert wybor({"Pz": (80, -.5), "S4": (85, .1)}) == (0, "WYBÓR: S4"), "próg wyrazów"; assert wybor({"Pz": (80, .1), "S4": (85, .1)}, {"Pz": (110, .1), "S4": (99, .1)}) == (0, "WYBÓR: S4"), "próg XX"
assert wybor({"Pz": (120, .1), "S4": (120, .1)})[1] == "WYBÓR: żaden kandydat nie spełnia progów"; assert wybor({"Pz": (80, .1)})[0] == 1
print("wybor_modelu: 6 z 6")
