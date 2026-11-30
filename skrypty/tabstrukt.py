#!/usr/bin/env python3
"""Model struktury tabeli: z obrazu wycinka tabeli przewiduje, gdzie biegną granice wierszy i kolumn
(profil 1D: prawdopodobieństwo separatora dla każdej linii pikseli w pionie i poziomie, w 1/4 rozdzielczości).
Aplikacja zamienia profile na listę separatorów i czyta tekst komórka po komórce.

Wzorzec: z JSON-ów bazy tabel (tabele_wyciag.py — prawdziwe skany, tabele_synt.py — syntetyczne).
Separator = pas pustego miejsca (bez farby; linie tabeli nie liczą się jako farba) między sąsiednimi
wierszami/kolumnami, wyznaczany na obrazie tylko z komórek, które granicy nie przekraczają (scalenia).

Użycie:
  tabstrukt.py trening <katalog tabel> <wyjście> <minuty>     (PyTorch; ONNX + dziennik + ocena)
  tabstrukt.py ocena <model.onnx> <katalog tabel>             (onnxruntime; F1 wierszy i kolumn)
  tabstrukt.py cele <katalog tabel> <podgląd.png>              (kontrola wzorca, bez PyTorch)
"""
import os, sys, json, glob, random, time, math
import numpy as np
from PIL import Image

MAXS = int(os.environ.get("MAXS", "640"))   # dłuższy bok wejścia
R = 4                                          # podział rozdzielczości profili


def wczytaj(jp):
    js = json.load(open(jp, encoding="utf-8"))
    if not js.get("rows") or not js.get("cols") or any(c is None for c in js["cols"]): return None
    if len(js["rows"]) < 2 or len(js["cols"]) < 2: return None
    return js


def _pasy(prof, bounds, centers, n, thr):
    """prof: farba na linię (1D); bounds[i]: granica między elementem i a i+1; centers: środki elementów.
    Zwraca maskę separatorów (0/1) długości n."""
    t = np.zeros(n, np.float32)
    for i, b in enumerate(bounds):
        lo, hi = int(max(0, centers[i])), int(min(n - 1, centers[i + 1]))
        if hi <= lo: continue
        b = int(min(max(b, lo), hi))
        seg = prof[lo:hi + 1] <= thr
        if not seg[b - lo]:
            # najbliższa pusta linia w zasięgu 1/3 odległości środków
            k = None
            for d in range(1, max(2, (hi - lo) // 3)):
                for q in (b - d, b + d):
                    if lo <= q <= hi and seg[q - lo]: k = q; break
                if k is not None: break
            if k is None:
                t[max(0, b - 1):b + 2] = 1; continue
            b = k
        a = b
        while a - 1 >= lo and seg[a - 1 - lo]: a -= 1
        e = b
        while e + 1 <= hi and seg[e + 1 - lo]: e += 1
        t[a:e + 1] = 1
    return t


def cele(js, g):
    """g: obraz 0..1 (1 = papier). Zwraca (row_t[H], col_t[W])."""
    H, W = g.shape
    med = float(np.median(g)); dark = float(np.percentile(g, 0.5))
    ink = g < min(med - 0.08, (med + dark) / 2)   # próg względem papieru i najciemniejszej farby
    # linie tabeli: długie poziome/pionowe przebiegi farby nie są „treścią”
    rowfrac = ink.mean(1); colfrac = ink.mean(0)
    ink2 = ink.copy()
    ink2[rowfrac > 0.45, :] = False
    ink2[:, colfrac > 0.45] = False
    rows, cols, cells = js["rows"], js["cols"], js["cells"]
    nr, nc = len(rows), len(cols)
    # wiersze: profil po x z pominięciem komórek scalonych pionowo przez daną granicę — liczone osobno dla granic
    rc = [(a + b) / 2 for a, b in rows]
    rt = np.zeros(H, np.float32)
    for i in range(nr - 1):
        m = np.ones(W, bool)
        for c in cells:
            if c["r"] <= i < c["r"] + c["rs"] - 1:
                x0, _, x1, _ = c["box"]; m[max(0, int(x0)):max(0, int(x1))] = False
        if m.sum() < 4: continue
        prof = ink2[:, m].sum(1)
        b = (rows[i][1] + rows[i + 1][0]) / 2
        rt = np.maximum(rt, _pasy(prof, [b], [rc[i], rc[i + 1]], H, max(0, m.sum() * 0.002)))
    cc = [(a + b) / 2 for a, b in cols]
    ct = np.zeros(W, np.float32)
    for i in range(nc - 1):
        m = np.ones(H, bool)
        for c in cells:
            if c["c"] <= i < c["c"] + c["cs"] - 1:
                _, y0, _, y1 = c["box"]; m[max(0, int(y0)):max(0, int(y1))] = False
        if m.sum() < 4: continue
        prof = ink2[m, :].sum(0)
        b = (cols[i][1] + cols[i + 1][0]) / 2
        ct = np.maximum(ct, _pasy(prof, [b], [cc[i], cc[i + 1]], W, max(0, m.sum() * 0.002)))
    return rt, ct


def cele_pliku(jp):
    """(H, W, pasy wierszy, pasy kolumn) w pełnej rozdzielczości albo None — do pamięci podręcznej."""
    try:
        js = wczytaj(jp)
        if js is None: return None
        im = Image.open(jp[:-5] + ".jpg").convert("L")
        rt, ct = cele(js, np.asarray(im, np.float32) / 255.0)
        return im.height, im.width, _runs(rt), _runs(ct)
    except Exception:
        return None


def _z_pasow(n, runs):
    t = np.zeros(n, np.float32)
    for a, b in runs: t[a:b + 1] = 1
    return t


def przygotuj(jp, skala=1.0, cache=None):
    if cache is not None:
        c = cache.get(jp)
        if c is None: return None
        js = None; im = Image.open(jp[:-5] + ".jpg").convert("L")
        rt, ct = _z_pasow(c[0], c[2]), _z_pasow(c[1], c[3])
    else:
        js = wczytaj(jp)
        if js is None: return None
        im = Image.open(jp[:-5] + ".jpg").convert("L")
        rt, ct = cele(js, np.asarray(im, np.float32) / 255.0)
    s = min(1.0, MAXS / max(im.size)) * skala
    w, h = max(16, int(im.width * s)), max(16, int(im.height * s))
    w4, h4 = (w + R - 1) // R * R, (h + R - 1) // R * R
    x = np.ones((h4, w4), np.float32)
    x[:h, :w] = np.asarray(im.resize((w, h), Image.BILINEAR), np.float32) / 255.0
    def down(t, n, n4):   # pasy wzorca przeskalowane do 1/4 rozdzielczości; każdy pas daje ≥ 1 pole profilu
        k = n / len(t); z = np.zeros(n4 // R, np.float32)
        for a, b in _runs(t):
            a2, b2 = a * k / R, (b + 1) * k / R
            lo, hi = int(math.floor(a2)), int(math.ceil(b2)) - 1
            for q in range(lo, hi + 1):
                if min(b2, q + 1) - max(a2, q) >= 0.4: z[q] = 1
            z[min(len(z) - 1, int((a2 + b2) / 2))] = 1
        m = np.zeros(n4 // R, np.float32); m[:int(math.ceil(n / R))] = 1
        return z, m
    ry, my = down(rt, h, h4); cx, mx = down(ct, w, w4)
    return x, ry, my, cx, mx, js


def separatory(p, thr=0.5, minlen=1):
    """profil (1/4 rozdz.) → środki pasów separatorów w pikselach wejścia."""
    out, i, n = [], 0, len(p)
    while i < n:
        if p[i] >= thr:
            j = i
            while j + 1 < n and p[j + 1] >= thr: j += 1
            if j - i + 1 >= minlen: out.append(((i + j + 1) / 2) * R)
            i = j + 1
        else:
            i += 1
    return out


def f1(pred, gt_mask_full, tol):
    """pred: pozycje separatorów; gt_mask_full: maska separatorów (1/4 rozdz.). Trafienie = w pasie wzorca ± tol."""
    bands = [(a * R, (b + 1) * R) for a, b in [(s, e) for s, e in _runs(gt_mask_full)]]
    hit = set(); tp = 0
    for p in pred:
        for k, (a, b) in enumerate(bands):
            if k not in hit and a - tol <= p <= b + tol:
                hit.add(k); tp += 1; break
    return tp, len(pred), len(bands)


def _runs(m):
    r, i, n = [], 0, len(m)
    while i < n:
        if m[i] > 0.5:
            j = i
            while j + 1 < n and m[j + 1] > 0.5: j += 1
            r.append((i, j)); i = j + 1
        else:
            i += 1
    return r


# ───────────────────────── model (PyTorch) ─────────────────────────
def siec(K=None):
    import torch, torch.nn as nn
    K = K or int(os.environ.get("KANALY", "48"))

    def cb(i, o, s=1, d=1):
        return nn.Sequential(nn.Conv2d(i, o, 3, s, d, dilation=d, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True))

    class Glowa(nn.Module):
        def __init__(s, c):
            super().__init__()
            s.n = nn.Sequential(nn.Conv1d(2 * c, 64, 7, padding=3), nn.ReLU(inplace=True),
                                nn.Conv1d(64, 64, 7, padding=6, dilation=2), nn.ReLU(inplace=True),
                                nn.Conv1d(64, 64, 5, padding=8, dilation=4), nn.ReLU(inplace=True),
                                nn.Conv1d(64, 1, 1))
        def forward(s, f):   # f: B,C,L (po zsumowaniu w drugim wymiarze)
            return s.n(f).squeeze(1)

    class Net(nn.Module):
        def __init__(s):
            super().__init__()
            s.b = nn.Sequential(cb(1, 16, 2), cb(16, 32), cb(32, K, 2), cb(K, K), cb(K, K, 1, 2),
                                cb(K, K, 1, 4), cb(K, K, 1, 8))
            # gałęzie kierunkowe: długie jądra wzdłuż wiersza / kolumny (pusty pas widać na całej szerokości)
            s.rh = nn.Sequential(nn.Conv2d(K, K, (1, 9), padding=(0, 4)), nn.ReLU(inplace=True),
                                 nn.Conv2d(K, K, (1, 9), padding=(0, 8), dilation=(1, 2)), nn.ReLU(inplace=True))
            s.cv = nn.Sequential(nn.Conv2d(K, K, (9, 1), padding=(4, 0)), nn.ReLU(inplace=True),
                                 nn.Conv2d(K, K, (9, 1), padding=(8, 0), dilation=(2, 1)), nn.ReLU(inplace=True))
            s.gr = Glowa(K); s.gc = Glowa(K)
        def forward(s, x):   # x: B,1,H,W (0..1, papier = 1) → logity wierszy B,H/4 i kolumn B,W/4
            f = s.b(1.0 - x)
            r = s.rh(f); c = s.cv(f)
            rp = torch.cat([r.mean(3), r.amax(3)], 1)
            cp = torch.cat([c.mean(2), c.amax(2)], 1)
            return s.gr(rp), s.gc(cp)
    return Net()


def eksport(net, path):
    import torch
    net.eval()
    torch.onnx.export(net, torch.ones(1, 1, 256, 384), path, input_names=["obraz"], output_names=["wiersze", "kolumny"],
                      opset_version=17, dynamo=False,
                      dynamic_axes={"obraz": {2: "H", 3: "W"}, "wiersze": {1: "h"}, "kolumny": {1: "w"}})
    net.train()


def trening(src, out, minuty):
    import torch, torch.nn.functional as F
    torch.set_num_threads(os.cpu_count() or 4)
    os.makedirs(out, exist_ok=True)
    fs = sorted(glob.glob(f"{src}/**/*.json", recursive=True))
    rnd = random.Random(5)
    # ocena: prawdziwe tabele z dokumentów kontrolnych + 3% syntetycznych
    real = [f for f in fs if "/synt/" not in f]
    te = [f for f in real if json.load(open(f, encoding="utf-8")).get("podzial") == "kontrola"]
    syn = [f for f in fs if "/synt/" in f]; rnd.shuffle(syn)
    te_s = syn[:min(len(syn) // 5, max(50, len(syn) // 33))]
    tr = [f for f in fs if f not in set(te) and f not in set(te_s)]
    # prawdziwe tabele ważniejsze: powtórzone 3×
    tr_w = tr + [f for f in tr if "/synt/" not in f] * 2
    print(f"tabele: trening {len(tr)} (prawdziwych {len(real) - len(te)}, syntetycznych {len(syn) - len(te_s)}), ocena prawdziwe {len(te)}, synt {len(te_s)}", flush=True)
    from multiprocessing import Pool
    t0 = time.time()
    with Pool(os.cpu_count() or 4) as pool:
        cache = dict(zip(fs, pool.map(cele_pliku, fs, chunksize=16)))
    print(f"wzorce separatorów: {sum(v is not None for v in cache.values())}/{len(fs)} w {time.time() - t0:.0f} s", flush=True)
    net = siec()
    init = os.environ.get("START")
    if init and os.path.exists(init):   # dalszy trening od modelu z poprzedniego przebiegu
        import torch as _t
        net.load_state_dict(_t.load(init)); print(f"start z {init}", flush=True)
    eksport(net, f"{out}/proba.onnx"); os.remove(f"{out}/proba.onnx")   # błąd eksportu wychodzi od razu
    opt = torch.optim.AdamW(net.parameters(), float(os.environ.get("LR", "2e-3")), weight_decay=1e-4)
    t_end = time.time() + minuty * 60 * 0.85
    it, best, bs = 0, -1, 8
    log = open(f"{out}/trening.log", "w")
    def batch(files, aug):
        xs = []
        for f in files:
            try:
                p = przygotuj(f, rnd.uniform(0.6, 1.0) if aug else 1.0, cache)
            except Exception:
                p = None
            if p: xs.append(p)
        if not xs: return None
        H = max(p[0].shape[0] for p in xs); W = max(p[0].shape[1] for p in xs)
        X = np.ones((len(xs), 1, H, W), np.float32); Y = np.zeros((len(xs), H // R), np.float32); MY = np.zeros_like(Y)
        C = np.zeros((len(xs), W // R), np.float32); MC = np.zeros_like(C)
        for k, (x, ry, my, cx, mx, _) in enumerate(xs):
            if aug:
                x = np.clip(x * rnd.uniform(0.85, 1.1) + rnd.uniform(-0.08, 0.05), 0, 1)
            X[k, 0, :x.shape[0], :x.shape[1]] = x
            Y[k, :len(ry)] = ry; MY[k, :len(my)] = my; C[k, :len(cx)] = cx; MC[k, :len(mx)] = mx
        return [torch.from_numpy(a) for a in (X, Y, MY, C, MC)]
    def loss(lg, t, m):
        w = 1 + 2 * t   # separatory rzadsze niż tło
        return (F.binary_cross_entropy_with_logits(lg, t, reduction="none") * w * m).sum() / m.sum().clamp(min=1)
    def ocena(files):
        net.eval(); s = np.zeros(6)
        with torch.no_grad():
            for f in files:
                p = przygotuj(f, 1.0, cache)
                if not p: continue
                x, ry, my, cx, mx, _ = p
                lr, lc = net(torch.from_numpy(x)[None, None])
                pr = separatory(torch.sigmoid(lr)[0].numpy()); pc = separatory(torch.sigmoid(lc)[0].numpy())
                a = f1(pr, ry, 2 * R); b = f1(pc, cx, 2 * R)
                s += np.array(a + b)
        net.train()
        def F1(tp, np_, ng): return 2 * tp / max(1, np_ + ng)
        return F1(*s[:3]), F1(*s[3:])
    ep = 0; t0 = time.time()
    while time.time() < t_end:
        rnd.shuffle(tr_w); ep += 1
        # sortowanie w kubełkach po proporcjach — mniej dopełniania
        for i in range(0, len(tr_w), bs):
            if time.time() >= t_end: break
            b = batch(tr_w[i:i + bs], True)
            if b is None: continue
            X, Y, MY, C, MC = b
            lr, lc = net(X)
            L = loss(lr, Y, MY) + loss(lc, C, MC)
            opt.zero_grad(); L.backward(); opt.step(); it += 1
            if it % 50 == 0: print(f"ep {ep} it {it} strata {L.item():.4f}", file=log, flush=True)
            if it % 200 == 0: print(f"ep {ep} it {it} strata {L.item():.4f} ({(time.time() - t0) / it:.2f} s/krok)", flush=True)
            if it % 1000 == 0:
                fr, fc = ocena(te[:300]); fsr, fsc = ocena(te_s[:150])
                msg = f"it {it}: prawdziwe F1 wiersze {fr:.3f} kolumny {fc:.3f} | synt {fsr:.3f} {fsc:.3f}"
                print(msg, flush=True); print(msg, file=log, flush=True)
                sc = (fr + fc) if te else (fsr + fsc)
                if sc > best:
                    best = sc; torch.save(net.state_dict(), f"{out}/najlepszy.pt")
        for g in opt.param_groups: g["lr"] *= 0.7
    torch.save(net.state_dict(), f"{out}/ostatni.pt")
    if best >= 0:
        fr, fc = ocena(te[:300]); fsr, fsc = ocena(te_s[:150])
        if ((fr + fc) if te else (fsr + fsc)) <= best: net.load_state_dict(torch.load(f"{out}/najlepszy.pt"))
    eksport(net, f"{out}/tabstrukt.onnx")
    fr, fc = ocena(te); fsr, fsc = ocena(te_s)
    msg = f"KONIEC it {it} ep {ep}: prawdziwe ({len(te)}) F1 wiersze {fr:.3f} kolumny {fc:.3f} | synt ({len(te_s)}) {fsr:.3f} {fsc:.3f}"
    print(msg); print(msg, file=log)
    open(f"{out}/ocena.txt", "w").write(msg + "\n")


def ocena_onnx(model, src):
    import onnxruntime as ort
    s = ort.InferenceSession(model, providers=["CPUExecutionProvider"])
    fs = sorted(glob.glob(f"{src}/**/*.json", recursive=True)); acc = np.zeros(6); n = 0; t0 = time.time()
    for f in fs:
        p = przygotuj(f)
        if not p: continue
        x, ry, my, cx, mx, _ = p
        lr, lc = s.run(None, {"obraz": x[None, None]})
        sg = lambda v: 1 / (1 + np.exp(-v))
        acc += np.array(f1(separatory(sg(lr[0])), ry, 2 * R) + f1(separatory(sg(lc[0])), cx, 2 * R)); n += 1
    F1 = lambda tp, a, b: 2 * tp / max(1, a + b)
    print(f"tabel {n}: F1 wiersze {F1(*acc[:3]):.3f} kolumny {F1(*acc[3:]):.3f}  ({(time.time() - t0) / max(1, n) * 1000:.0f} ms/tabela)")


def podglad(src, png, n=6):
    from PIL import ImageDraw
    fs = sorted(glob.glob(f"{src}/**/*.json", recursive=True))
    random.Random(1).shuffle(fs); ims = []
    for f in fs:
        p = przygotuj(f)
        if not p: continue
        x, ry, my, cx, mx, _ = p
        im = Image.fromarray((x * 255).astype(np.uint8)).convert("RGB"); d = ImageDraw.Draw(im, "RGBA")
        for a, b in _runs(ry): d.rectangle([0, a * R, im.width, (b + 1) * R], fill=(255, 0, 0, 70))
        for a, b in _runs(cx): d.rectangle([a * R, 0, (b + 1) * R, im.height], fill=(0, 0, 255, 70))
        ims.append(im)
        if len(ims) >= n: break
    W = max(i.width for i in ims); H = sum(i.height for i in ims)
    o = Image.new("RGB", (W, H), "white"); y = 0
    for i in ims: o.paste(i, (0, y)); y += i.height
    o.save(png)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "trening": trening(sys.argv[2], sys.argv[3], float(sys.argv[4]))
    elif cmd == "ocena": ocena_onnx(sys.argv[2], sys.argv[3])
    elif cmd == "cele": podglad(sys.argv[2], sys.argv[3])
