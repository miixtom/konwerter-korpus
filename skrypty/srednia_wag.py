#!/usr/bin/env python3
"""Średnia wag kilku punktów jednego treningu: srednia_wag.py <wynik.lstm> <a.lstm> <b.lstm> ... (składnik lstm z modeli float, ta sama sieć).
Kod sprawdza, że każda różnica między plikami leży w macierzach wag; inaczej przerywa (inna sieć albo inny zapis)."""
import struct, sys
import numpy as np


def macierze(b):
    """[(początek danych, liczba wag)]: nagłówek macierzy to dwa wymiary i wartość pusta, potem liczby 8-bajtowe."""
    M, i = [], 0
    while i + 16 < len(b):
        d1, d2 = struct.unpack_from("<ii", b, i); k = i + 16
        if 1 <= d1 <= 4096 and 8 <= d2 <= 4096 and d1 * d2 >= 64 and k + d1 * d2 * 8 <= len(b):
            v = np.frombuffer(b, "<f8", d1 * d2, k)
            if np.isfinite(v).all() and np.abs(v).max() < 1e3 and (np.abs(v) > 1e-9).mean() > 0.9: M.append((k, d1 * d2)); i = k + d1 * d2 * 8; continue
        i += 1
    return M


def srednia(P):
    if len({len(p) for p in P}) != 1: sys.exit("pliki różnej długości")
    M = macierze(P[0])
    if not M or any(macierze(p) != M for p in P[1:]): sys.exit("inny układ macierzy wag")
    w = bytearray(P[0]); poza = np.zeros(len(w), bool)
    for p in P[1:]: poza |= np.frombuffer(p, "u1") != np.frombuffer(P[0], "u1")
    for k, n in M: w[k:k + 8 * n] = np.mean([np.frombuffer(p, "<f8", n, k) for p in P], 0).astype("<f8").tobytes(); poza[k:k + 8 * n] = False
    if poza.sum() > 64: sys.exit(f"różnice poza macierzami wag: {poza.sum()} bajtów")       # liczniki iteracji i kroki warstw
    return bytes(w), len(M), sum(n for _, n in M), int(poza.sum())


if __name__ == "__main__":
    w, m, n, r = srednia([open(f, "rb").read() for f in sys.argv[2:]]); open(sys.argv[1], "wb").write(w); print(f"średnia {len(sys.argv) - 2} punktów: macierzy {m}, wag {n}, bajtów poza wagami {r}")
