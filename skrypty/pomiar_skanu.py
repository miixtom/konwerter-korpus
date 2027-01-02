#!/usr/bin/env python3
"""Czy sztucznie pogorszone wiersze przypominają prawdziwe skany: pomiar_skanu.py <katalog> <ile wierszy>. Podkatalogi = zbiory; „stare…” to prawdziwe skany, „nowe…” sztuczne. Jawne są tylko liczby.
Cechy liczone z samego obrazu wiersza: jasność papieru i tuszu, szum, ostrość krawędzi, grubość kreski, udział szarości, pochylenie i wygięcie, nierówność druku, resztki sąsiednich wierszy."""
import glob, os, random, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image


def cechy(f): return cechy_tab(np.asarray(Image.open(f).convert("L")).astype(np.float32))


def cechy_tab(a):
    h, w = a.shape
    if h < 20 or w < 8 * h: return None
    pap = float(np.percentile(a, 80)); tusz = float(np.percentile(a, 2)); k = pap - tusz
    if k < 15: return None
    t = np.clip((pap - a) / k, 0, 1); m = t > 0.5; tlo = a[t < 0.15]; dx = np.abs(np.diff(a, axis=1)); brzeg = np.abs(np.diff(m.astype(np.int8), axis=1)).sum() + np.abs(np.diff(m.astype(np.int8), axis=0)).sum()
    if m.sum() < 50 or brzeg == 0: return None
    # środek tuszu w oknach szerokości 3 wysokości → linia i parabola; okna bez tuszu pominięte
    X, Y, S = [], [], []; o = 3 * h; y = np.arange(h)
    for x in range(0, w - o + 1, o // 2):
        b = t[:, x:x + o] * m[:, x:x + o]; s = b.sum()
        if s > 0.03 * h * o: X.append(x + o / 2); Y.append(float((b.sum(1) * y).sum() / s)); S.append(float(np.percentile(a[:, x:x + o], 2)))
    poch = wyg = np.nan
    if len(X) >= 6:
        x = np.array(X); p = np.polyfit(x, Y, 1); poch = abs(np.degrees(np.arctan(p[0]))); q = np.polyfit((x - x.mean()) / (np.ptp(x) / 2), Y, 2); wyg = abs(q[0]) / h * 100
    bl = a[:h // 8 * 8, :w // 8 * 8].reshape(h // 8, 8, -1, 8); jas = np.percentile(bl, 75, axis=(1, 3))
    return dict(papier=pap, tusz=tusz, kontrast=k, szum=float(tlo.std()) if len(tlo) > 50 else np.nan, krawedz_px=k / max(1.0, float(np.percentile(dx, 99.5))), kreska=200 * float(m.sum()) / brzeg / h, szarosc=100 * float(((t > 0.2) & (t < 0.8)).mean() / max(1e-3, (t > 0.2).mean())),
                pochylenie=poch, wygiecie=wyg, nierowny_tusz=float(np.std(S)) / k * 100 if len(S) >= 4 else np.nan, cien=float(np.percentile(jas, 90) - np.percentile(jas, 10)), resztki=100 * float(m[:max(2, h // 14)].mean() + m[-max(2, h // 14):].mean()) / 2)


if __name__ == "__main__":
    D, N = sys.argv[1], int(sys.argv[2]); W = {}
    for z in sorted(os.listdir(D)):
        F = sorted(f for f in glob.glob(f"{D}/{z}/**/trening/*.jpg", recursive=True) if not f[:-4].endswith(("zs", "zw"))); random.Random(1).shuffle(F)
        with ProcessPoolExecutor(os.cpu_count()) as ex: W[z] = [c for c in ex.map(cechy, F[:N], chunksize=64) if c]
        print(z, "wierszy", len(W[z]), "z", len(F))
    K = list(next(iter(W.values()))[0]); q = lambda z, k: np.nanpercentile([c[k] for c in W[z]], (5, 50, 95)); P = [z for z in W if z.startswith("stare")]
    print("cecha | " + " | ".join(W) + "   (5%, połowa, 95%)")
    for k in K: print(k, "|", " | ".join("{:.1f} {:.1f} {:.1f}".format(*q(z, k)) for z in W))
    def poza(z, k, lo, hi): x = np.array([c[k] for c in W[z]]); x = x[~np.isnan(x)]; return f"{z}: {100 * np.mean(x < lo):.0f}% / {100 * np.mean(x > hi):.0f}%"
    M = lambda Z: np.nan_to_num(np.array([[c[k] for k in K] for z in Z for c in W[z]]), nan=0.0)
    def rozroznij(P, S, opis):
        """Prosta reguła na cechach; 50% = nie do odróżnienia, 100% = zupełnie inne."""
        A, B = M(P), M(S); n = min(len(A), len(B)); g = np.random.default_rng(1); A, B = g.permutation(A)[:n], g.permutation(B)[:n]; X = np.vstack([A, B]); X = (X - X.mean(0)) / (X.std(0) + 1e-6); d = X.shape[1]; X = np.hstack([X, X ** 2, np.ones((2 * n, 1))]); y = np.r_[np.ones(n), -np.ones(n)]; i = g.permutation(2 * n); tr, te = i[:n], i[n:]
        def traf(kol): Z = X[:, kol]; w = np.linalg.solve(Z[tr].T @ Z[tr] + np.eye(Z.shape[1]), Z[tr].T @ y[tr]); return 100 * np.mean(np.sign(Z[te] @ w) == y[te])
        print(f"rozróżnialność {opis}: {traf(list(range(2 * d + 1))):.0f}%; sama cecha: " + ", ".join(f"{k} {traf([j, j + d, 2 * d]):.0f}" for j, k in enumerate(K)))
    # każdy rodzaj sztucznych osobno: „nowe-…” dotychczasowe, „nowedop-…” dopasowane do prawdziwych
    for r in sorted({z.split("-")[0] for z in W if z.startswith("nowe")}):
        S = [z for z in W if z.split("-")[0] == r]; print(f"{r}: ile prawdziwych wierszy leży poza 95% sztucznych (pod dolną / nad górną granicą, po 2,5%):")
        for k in K: lo, hi = np.nanpercentile([c[k] for z in S for c in W[z]], (2.5, 97.5)); print(k, "|", " | ".join(poza(z, k, lo, hi) for z in P))
        rozroznij(P, S, f"prawdziwe / {r}")
    if len(P) > 1: rozroznij(P[:1], P[1:2], f"{P[0]} / {P[1]} (oba prawdziwe, punkt odniesienia)")
