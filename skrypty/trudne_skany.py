#!/usr/bin/env python3
"""Ćwiartka dokumentów „dobor” z najsłabszym skanem: trudne_skany.py <katalog docs>. Wybór z samego obrazu (kontrast i ostrość krawędzi), przed oceną modeli. Jawne: identyfikatory publicznych dokumentów."""
import glob, os, sys
import fitz, numpy as np
from concurrent.futures import ProcessPoolExecutor


def doc(d):
    i = os.path.basename(d.rstrip("/")); f = f"{d}/{i}.pdf"
    if not os.path.exists(f): return None
    p = fitz.open(f); K, O = [], []
    for n in range(min(4, p.page_count)):
        x = p[n].get_pixmap(dpi=200, colorspace=fitz.csGRAY); a = np.frombuffer(x.samples, np.uint8).reshape(x.h, x.stride)[:, :x.w].astype(np.float32); k = float(np.percentile(a, 80) - np.percentile(a, 1))
        if k >= 15: K.append(k); O.append(float(np.percentile(np.abs(np.diff(a, axis=1)), 99)) / k)
    return (i, float(np.median(K)), float(np.median(O))) if K else None


if __name__ == "__main__":
    D = sorted(glob.glob(sys.argv[1] + "/*/"))
    with ProcessPoolExecutor(os.cpu_count()) as ex: R = [r for r in ex.map(doc, D) if r]
    if len(R) < 0.95 * len(D): sys.exit(f"zmierzone {len(R)} z {len(D)}")
    m = lambda j: {r[0]: n for n, r in enumerate(sorted(R, key=lambda r: (r[j], r[0])))}; a, b = m(1), m(2); L = sorted(R, key=lambda r: (a[r[0]] + b[r[0]], r[0]))[:len(R) // 4]
    print(f"dokumentów {len(R)}, trudnych {len(L)}; kontrast trudnych {np.median([r[1] for r in L]):.0f} przy {np.median([r[1] for r in R]):.0f}, ostrość {np.median([r[2] for r in L]):.2f} przy {np.median([r[2] for r in R]):.2f}")
    for r in sorted(L): print("TRUDNY", r[0])
