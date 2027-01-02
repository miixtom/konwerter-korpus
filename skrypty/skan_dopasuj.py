#!/usr/bin/env python3
"""Sztuczne skany dopasowane do prawdziwych: każdy współczesny wiersz przejmuje wady jednego losowego prawdziwego skanu.
  python3 skan_dopasuj.py <współczesne wiersze> <prawdziwe skany (wzorce wad)> <katalog wynikowy> [ile]
Z obu stron tylko część „trening”. Ze skanu pochodzą liczby (papier, kontrast, ostrość, pochylenie, szum) i skrawki sąsiednich wierszy z brzegu, nigdy czytelny tekst.
Kolejność jak w rzeczywistości: druk (grubość, nierówny tusz) → kartka krzywo i wygięta → sąsiednie wiersze → ostrość → papier i szum → zamiana na czarno-biały → JPEG.
Wzorzec tekstu kopiowany bajt w bajt. Czytelność sprawdza osobno czytelne_linie.py."""
import glob, io, os, random, shutil, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
SK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SK)
from pomiar_skanu import cechy_tab
from czytelne_linie import sklejony

MIN_KONTRAST = 28


def rozmyj(x, s):
    """Rozmycie Gaussa tablicy float; s < 0,15 px nic nie zmienia."""
    if s < 0.15: return x
    r = max(1, int(3 * s + 0.5)); k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); k = (k / k.sum()).astype(np.float32)
    for os_ in (0, 1): x = np.apply_along_axis(np.convolve, os_, np.pad(x, [(r, r) if i == os_ else (0, 0) for i in (0, 1)], "edge"), k, "valid")
    return x.astype(np.float32)


def profil(a, q, okno):
    """Percentyl q w kolejnych oknach wzdłuż wiersza."""
    w = a.shape[1]; n = max(2, w // okno); g = np.linspace(0, w, n + 1).astype(int)
    return np.array([np.percentile(a[:, g[i]:g[i + 1]], q) for i in range(n)], np.float32)


def rozciagnij(p, w): return np.interp(np.linspace(0, len(p) - 1, w), np.arange(len(p)), p).astype(np.float32)


def z_dala(t, o=3):
    """Papier co najmniej o pikseli od tuszu."""
    m = t > 0.3
    for _ in range(o): n = m.copy(); n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]; m = n
    return ~m


def wzor(f):
    """Wady prawdziwego wiersza. None, gdy wiersz za krótki albo bez tuszu."""
    a = np.asarray(Image.open(f).convert("L")).astype(np.float32); c = cechy_tab(a)
    if not c or c["kontrast"] < MIN_KONTRAST: return None
    h, w = a.shape; p = profil(a, 80, h); P = rozciagnij(p, w); t = np.clip((P[None] - a) / c["kontrast"], 0, 1); tlo = z_dala(t); r = np.where(tlo, a - P[None], 0)
    s = float(r[tlo].std()) if tlo.sum() > 50 else 2.0; o = tlo[:, 1:] & tlo[:, :-1]; r0 = r - (r[tlo].mean() if tlo.any() else 0)
    kor = float((r0[:, 1:] * r0[:, :-1])[o].mean() / max(1e-3, s * s)) if o.sum() > 50 else 0.0
    n = max(2, h // 14); tusz = profil(a, 2, 3 * h); moc = np.clip((rozciagnij(p, len(tusz)) - tusz) / c["kontrast"], 0.3, 1.15)
    return dict(c, h=h, prof=p, moc=moc, sz=s, kor=min(0.95, max(0.0, kor)), gora=t[:n].copy(), dol=t[-n:].copy(), oknem=h)


def przesun(t, d):
    """Kolumna x przesunięta w dół o d[x] pikseli (ułamkowo); wysokość rośnie o zapas, a potem wraca do poprzedniej, o ile nie ścina tuszu."""
    h, w = t.shape; z = int(np.ceil(np.abs(d).max())) + 1; b = np.pad(t, ((z, z), (0, 0))); H = h + 2 * z; y = np.arange(H)[:, None] - d[None]; i = np.floor(y).astype(int); u = (y - i).astype(np.float32); X = np.arange(w)[None]
    v = b[np.clip(i, 0, H - 1), X] * (1 - u) + b[np.clip(i + 1, 0, H - 1), X] * u; W = np.flatnonzero((v > 0.3).sum(1) > 0)
    return v[min(z, W[0]):max(H - z, W[-1] + 1)] if len(W) else v


def szukaj(f, lo, hi, cel, n=7):
    """Najmniejszy argument, przy którym rosnąca f osiąga cel."""
    for _ in range(n):
        m = (lo + hi) / 2
        if f(m) < cel: lo = m
        else: hi = m
    return (lo + hi) / 2


def zloz(a, z, rr):
    """a: współczesny wiersz (float), z: wady z wzor() → plik JPEG albo None. Grubość kreski i plamistość tuszu poprawiane po zmierzeniu gotowego obrazu: rozmycie i papier też ją zmieniają."""
    ziarno = rr.randrange(1 << 30); cel = z["kreska"]; cs = z["szarosc"]; z = dict(z, plamy=0.0); naj = None
    for _ in range(4):
        b = raz(a, z, random.Random(ziarno)); c = b and cechy_tab(np.asarray(Image.open(io.BytesIO(b))).astype(np.float32))
        if not c: break
        d = cel - c["kreska"]; e = cs - c["szarosc"]; blad = abs(d) / 0.25 + max(0.0, e) / 5
        if naj is None or blad < naj[0]: naj = (blad, b)
        if abs(d) < 0.25 and e < 5: break
        z = dict(z, kreska=z["kreska"] + d, plamy=min(0.6, max(0.0, z["plamy"] + e / 100)))
    return naj and naj[1]


def raz(a, z, rr):
    g = np.random.default_rng(rr.randrange(1 << 30)); c0 = cechy_tab(a)
    if not c0: return None
    s = min(1.6, max(0.55, z["h"] / a.shape[0]))
    if abs(s - 1) > 0.05: a = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((max(8, round(a.shape[1] * s)), max(20, round(a.shape[0] * s))), Image.LANCZOS)).astype(np.float32)
    t = np.clip(((c0["papier"] - a) / c0["kontrast"] - 0.15) / 0.8, 0, 1); h, w = t.shape
    # druk: grubość kreski przez próg na lekko rozmytym tuszu; granice progu pilnują, żeby litery się nie zlały ani nie zniknęły
    b = rozmyj(t, max(0.6, h * 0.022)); st = lambda q: np.clip((b - q) / 0.25 + 0.5, 0, 1)
    def gr(q): m = st(q) > 0.5; e = np.abs(np.diff(m.astype(np.int8), axis=1)).sum() + np.abs(np.diff(m.astype(np.int8), axis=0)).sum(); return 200 * float(m.sum()) / max(1, e) / h
    t = st(-szukaj(lambda x: gr(-x), -0.62, -0.17, z["kreska"]))
    t = t * rozciagnij(z["moc"], w)[None]
    if z["plamy"] > 0.02:                                            # tusz niedobity: plamki wielkości ułamka kreski, tylko jaśniej
        n = rozmyj(g.normal(0, 1, (h, w)).astype(np.float32), max(0.7, h * 0.025)); t = t * (1 - z["plamy"] * np.clip(0.5 + 0.5 * n / max(1e-3, n.std()), 0, 1.4))
    x = np.linspace(-1, 1, w); d = np.zeros(w)
    if np.isfinite(z["pochylenie"]): d = np.tan(np.radians(min(1.2, z["pochylenie"]))) * (w / 2) * x * rr.choice((-1, 1)); d = np.clip(d, -0.45 * h, 0.45 * h)
    if np.isfinite(z["wygiecie"]): d = d + min(12.0, z["wygiecie"]) / 100 * h * (x * x - 1 / 3) * rr.choice((-1, 1))
    if np.abs(d).max() > 0.3: t = przesun(t, d.astype(np.float32)); h = t.shape[0]
    for pas, gora in ((z["gora"], True), (z["dol"], False)):          # skrawek sąsiada tylko tam, gdzie nie dotyka liter
        n = pas.shape[0]; q = np.tile(pas, (1, w // pas.shape[1] + 1))[:, :w]; cel = slice(0, n) if gora else slice(h - n, h); ob = t[:2 * n] if gora else t[-2 * n:]
        t[cel] = np.maximum(t[cel], q * (ob.max(0) < 0.25)[None])
    pap = rozciagnij(z["prof"], w); k = z["kontrast"]
    szum = g.normal(0, 1, (h, w)).astype(np.float32)
    if z["kor"] > 0.1: szum = rozmyj(szum, 0.45 + 0.9 * z["kor"]); szum /= max(1e-3, szum.std())
    czb = z["krawedz_px"] < 1.25 or z["szarosc"] < 8
    if czb: o = np.where(t + 0.06 * szum > 0.5, 1.0, 0.0).astype(np.float32)
    else:
        kr = lambda q: float(1 / max(1e-3, np.percentile(np.abs(np.diff(rozmyj(t, q), axis=1)), 99.5)))
        o = rozmyj(t, szukaj(kr, 0.0, h * 0.06, z["krawedz_px"]))
    o = pap[None] - o * (pap - (z["papier"] - k))[None] + szum * z["sz"] * (1 if not czb else 0.5) * (1 - 0.5 * o)
    f = io.BytesIO(); Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)).save(f, "JPEG", quality=rr.randint(70, 92)); return f.getvalue()


def jeden(x):
    f, W, O = x; rr = random.Random("skan2:" + os.path.basename(f)); a = np.asarray(Image.open(f).convert("L")).astype(np.float32)
    if sklejony(open(f[:-4] + ".gt.txt", encoding="utf-8").read()): return "wzorzec bez odstępów"
    for _ in range(4):
        z = wzor(rr.choice(W))
        if z: break
    else: return "brak wzorca"
    b = zloz(a, z, rr)
    if b is None: return "wiersz bez cech"
    p = f"{O}/" + os.path.basename(f)[:-4] + "zd"; open(p + ".jpg", "wb").write(b); shutil.copyfile(f[:-4] + ".gt.txt", p + ".gt.txt"); return "gotowe"


def zbierz(k): return sorted(f for f in glob.glob(f"{k}/**/trening/*.jpg", recursive=True) if not f[:-4].endswith(("zs", "zw", "zd", "tj")))


if __name__ == "__main__":
    import collections
    A, B, O = sys.argv[1:4]; F = zbierz(A); random.Random(2).shuffle(F); F = F[:int((sys.argv + ["999999999"])[4])]; O += "/trening"; os.makedirs(O, exist_ok=True)
    D = collections.defaultdict(list)
    for f in zbierz(B): D[os.path.basename(f).rsplit("_", 2)[0]].append(f)
    W = [f for d in sorted(D) for f in random.Random(d).sample(D[d], min(40, len(D[d])))]      # najwyżej 40 wzorców z książki, żeby jedna nie dominowała
    with ProcessPoolExecutor(os.cpu_count()) as ex: R = collections.Counter(ex.map(jeden, ((f, W, O) for f in F), chunksize=32))
    print("sztuczne skany:", dict(R), "wzorców", len(W), "z książek", len(D))
