# ramki.py A.bin B.bin — ramki układu z dwóch wariantów (jak LayoutNet.decode, obraz 1000×1300): identyczne, przesunięte albo różne
import sys, math, numpy as np
ST = (8, 16, 32, 64); NC = 10; R = 8; N = [math.ceil(608 / s) * math.ceil(800 / s) for s in ST]; L = sum(n * (NC + 4 * R) for n in N)
def ramki(z):
    p = 0; sc = []; ds = []
    for n in N: sc.append(z[p:p + n * NC].reshape(n, NC)); p += n * NC
    for n in N: ds.append(z[p:p + n * 4 * R].reshape(n, 4, R)); p += n * 4 * R
    B = []; S = []
    for s, a, d in zip(ST, sc, ds):
        fw = math.ceil(608 / s)
        for i in np.nonzero(a.max(1) > .5)[0]:
            e = np.exp(d[i] - d[i].max(1, keepdims=True)); q = (e * np.arange(R)).sum(1) / e.sum(1) * s; cx, cy = (i % fw + .5) * s, (i // fw + .5) * s
            B.append((cx - q[0], cy - q[1], cx + q[2], cy + q[3])); S.append(a[i])
    o = []
    def iou(a, b): x = min(a[2], b[2]) - max(a[0], b[0]); y = min(a[3], b[3]) - max(a[1], b[1]); i = max(x, 0) * max(y, 0); return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i + 1e-9)
    for c in range(NC):
        k = sorted([i for i in range(len(B)) if S[i][c] > .5], key=lambda i: -S[i][c])
        while k: a = k.pop(0); o.append((c,) + tuple(int(v * f) for v, f in zip(B[a], (1000 / 608, 1300 / 800) * 2))); k = [j for j in k if iou(B[a], B[j]) <= .5]
    return o
a, b = (np.fromfile(f, np.float32).reshape(-1, L) for f in sys.argv[1:3]); te = prz = inne = n = 0
for x, y in zip(a, b):
    p, q = ramki(x), ramki(y); n += len(p)
    if p == q: te += 1
    elif len(p) == len(q) and all(u[0] == v[0] and max(abs(i - j) for i, j in zip(u[1:], v[1:])) <= 1 for u, v in zip(p, q)): prz += 1
    else: inne += 1
print(f'{len(a)} stron, {n} ramek: identyczne {te}, przesunięte o 1 px {prz}, inne {inne}')
