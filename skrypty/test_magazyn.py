"""Magazyn stron: pobieranie częściami daje ten sam obraz co cały plik, tempo słucha serwera, a rejestr nie powtarza pytań. python3 skrypty/test_magazyn.py"""
import datetime, hashlib, http.server, json, os, random, subprocess, sys, tempfile, threading
import requests
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import magazyn as M
T = tempfile.mkdtemp(); rr = random.Random(1); TRYB = {"odmowy": 0, "zakres": True}; PROSBY = []


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        PROSBY.append(self.headers.get("Range")); f = T + self.path
        if TRYB["odmowy"]: TRYB["odmowy"] -= 1; self.send_response(429); self.send_header("Retry-After", "7"); self.send_header("Content-Length", "0"); self.end_headers(); return
        if not os.path.exists(f): self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers(); return
        b = open(f, "rb").read(); z = self.headers.get("Range")
        if z and TRYB["zakres"]: a, k = map(int, z[6:].split("-")); b = b[a:k + 1]; self.send_response(206)
        else: self.send_response(200)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)


s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start(); U = f"http://127.0.0.1:{s.server_port}"
SEN = []; get = lambda **k: M.Pobieracz(requests.Session(), odstep=0.0, spij=SEN.append, **k); ses = requests.Session(); ses.trust_env = False
def pob(**k): g = get(**k); g.s = ses; return g
# książka 24 strony z gęstym szumem (żeby plik był duży), DjVu i PDF
im = []
for i in range(24):
    a = Image.frombytes("1", (1200, 1600), rr.randbytes(150 * 1600)); ImageDraw.Draw(a).rectangle((100, 100, 900, 300 + 20 * i), fill=1); ImageDraw.Draw(a).text((120, 120), f"strona {i + 1}", fill=0); a.save(f"{T}/{i:02d}.pbm"); im.append(a.convert("L"))
    subprocess.run(["cjb2", f"{T}/{i:02d}.pbm", f"{T}/{i:02d}.djvu"], check=True)
subprocess.run(["djvm", "-c", f"{T}/k.djvu"] + [f"{T}/{i:02d}.djvu" for i in range(24)], check=True); im[0].save(f"{T}/k.pdf", save_all=True, append_images=im[1:], quality=90)
def obraz(plik, n):
    o = plik + ".tif"; subprocess.run(["ddjvu", "-format=tiff", f"-page={n}", plik, o] if plik.endswith("djvu") else ["pdftoppm", "-f", str(n), "-l", str(n), "-r", "100", "-tiff", "-singlefile", plik, plik], check=True, capture_output=True); return hashlib.md5(Image.open(o).tobytes()).hexdigest()
for k in ("djvu", "pdf"):
    R = os.path.getsize(f"{T}/k.{k}"); assert R > M.CALY, (k, R); g = pob(); D = M.pobierz_strony(g, f"{U}/k.{k}", R, [3, 4, 20], f"{T}/cz.{k}")
    assert not any("całość" in x for x in g.stat), g.stat
    for n in (3, 4, 20): assert obraz(f"{T}/cz.{k}", D[n]) == obraz(f"{T}/k.{k}", n), (k, n)
    assert g.stat["bajtów"] < R * 0.35, (k, g.stat, R); print(k, "ok: pobrane", g.stat["bajtów"], "z", R, "w", g.stat["żądań"], "żądaniach")
    TRYB["zakres"] = False; g = pob(); D = M.pobierz_strony(g, f"{U}/k.{k}", R, [20], f"{T}/c2.{k}"); TRYB["zakres"] = True       # serwer bez zakresów: całość bez drugiego pobierania
    assert obraz(f"{T}/c2.{k}", D[20]) == obraz(f"{T}/k.{k}", 20) and g.stat["żądań"] == 1, g.stat
open(f"{T}/zly.djvu", "wb").write(b"x" * (M.CALY + 5)); g = pob(); M.pobierz_strony(g, U + "/zly.djvu", M.CALY + 5, [1], f"{T}/z.djvu"); assert g.stat["całość: ValueError"] == 1     # nieczytelny częściami: cały plik
# tempo
SEN.clear(); TRYB["odmowy"] = 2; g = pob(); g.odstep = g.naj = 1.0; assert g(U + "/00.pbm")[1] is False and SEN == [9 + 2, 9 + 4, 4.0], SEN; assert g.stat["429"] == 2
for _ in range(10): g(U + "/00.pbm")
assert g.odstep < 4
t = [0]; TRYB["odmowy"] = 999; g = pob(cierpliwosc=100, zegar=lambda: t[0]); g.spij = lambda x: t.__setitem__(0, t[0] + x)
try: g(U + "/00.pbm"); raise SystemExit("brak przerwy")
except M.Przerwa: TRYB["odmowy"] = 0
try: pob()(U + "/nie-ma"); raise SystemExit("brak błędu")
except M.BladSerwera: pass
# rejestr
J = f"{T}/rej"; os.makedirs(J); dz = datetime.date(2027, 1, 1); r = M.Rejestr(J, "ciag", dz); w = J + "/werdykty_1.jsonl"
for i, p in (("a", "za mało stron po korekcie"), ("b", "licencja: brak licencji"), ("c", "zestaw oceny (W6)"), ("d", "bez obrazu"), ("e", None)): r.werdykt(w, i, p)
assert set(M.Rejestr(J, "ciag", dz).odrz) == {"a", "b"} and set(M.Rejestr(J, "pary8", dz).odrz) == {"b"} and not M.Rejestr(J, "ciag", datetime.date(2027, 8, 1)).odrz and not M.Rejestr("").odrz
Z = f"{T}/z.jsonl"; open(Z, "w").write("".join(json.dumps(dict(dok=x, id=x, jezyk="en", podzial="test")) + "\n" for x in ("A_en", "B_en")))
def ind(t, rola=""): return subprocess.run([sys.executable, M.__file__, "indeks", "x.tar.enc", rola, J + "/indeks_x.jsonl", Z], input=t, text=True, capture_output=True)
assert ind("A_en\nB_enp1\n").returncode == 0 and set(M.Rejestr(J).dok) == {"A_en", "B_enp1"} and M.Rejestr(J).dok["A_en"]["rola"] == "test"
assert ind("C_en\n").returncode == 1 and ind("").returncode == 1 and ind("A_en\nC_en\n", "rozstrz").returncode == 1
open(Z, "a").write("".join(json.dumps(dict(dok=f"D{i}_en", id=f"D{i}", jezyk="en", podzial="trening")) + "\n" for i in range(20))); DD = "".join(f"D{i}_en\n" for i in range(20))
assert ind(DD + "C_en\n").returncode == 0 and M.Rejestr(J).dok["C_en"]["rola"] == "bez wpisu" and ind(DD + "C_en\n", "rozstrz").returncode == 1
print("magazyn: OK")
