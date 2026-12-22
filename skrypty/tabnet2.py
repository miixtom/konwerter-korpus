#!/usr/bin/env python3
"""Trening i ocena modelu struktury tabeli na danych tabdane.py. Wejście i wyjście ONNX jak w tabstrukt.py
(obraz B,1,H,W: papier = 1 → logity separatorów wierszy H/4 i kolumn W/4), więc aplikacja nie zmienia kodu poza MAXS.

  tabnet2.py trening <dane> <wyjście> <minuty>    zmienne: SIEC=stara|kontekst|nowa  KANALY  BLOKI  MAXS  START  LR  ZRODLA="bn,ptn,…"
  tabnet2.py ocena   <dane> <model.onnx> [maxs]   miary na części test

Miary: F1 granic wierszy i kolumn oraz odsetek tabel, w których wszystkie wiersze / kolumny / oba są bezbłędne.
Wybór najlepszego kroku na „val”; „test” liczony raz na końcu. Dokument jest zawsze tylko w jednej części.
"""
import glob, json, math, os, random, sys, time
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tabstrukt as ts
R = 4
MAXS = int(os.environ.get("MAXS", "640"))
WAGI = {"bn": .32, "stare": .13, "ptn": .22, "fin": .13, "synt": .20}


def spis(src):
    o = []
    for f in sorted(glob.glob(f"{src}/**/*.json", recursive=True)):
        try: j = json.load(open(f))
        except Exception: continue
        if j.get("r") and j.get("c") and "zr" in j: j["f"] = f[:-5] + ".jpg"; o.append(j)
    return o


def cel(p, n, n4):
    """pasy (ułamki) → profil 1/4 rozdz.: pole w ≥ 40% w pasie, a każdy pas daje co najmniej jedno pole"""
    z = np.zeros(n4 // R, np.float32)
    for a, b in p:
        a, b = a * n / R, b * n / R
        for q in range(int(a), min(len(z), math.ceil(b))):
            if min(b, q + 1) - max(a, q) >= .4: z[q] = 1
        z[min(len(z) - 1, int((a + b) / 2))] = 1
    # sąsiednie pasy nie mogą się zlać — inaczej wzorzec uczy jednego separatora zamiast dwóch
    return z


def obraz(j, rnd=None):
    im = Image.open(j["f"]).convert("L"); s = min(1, MAXS / max(im.size)); kx = ky = s
    if rnd:
        u = rnd.uniform(.62, 1.0) if rnd.random() < .7 else 1.0; e = rnd.uniform(.88, 1.12)
        kx, ky = s * u * e, s * u / e; q = MAXS / max(im.width * kx, im.height * ky)
        if q < 1: kx *= q; ky *= q
    w, h = max(16, int(im.width * kx)), max(16, int(im.height * ky)); x = np.asarray(im.resize((w, h), Image.BILINEAR), np.float32) / 255
    r, c = j["r"], j["c"]
    if rnd:
        x = np.clip(x * rnd.uniform(.82, 1.1) + rnd.uniform(-.08, .06), 0, 1)
        if rnd.random() < .15: x = 1 - (1 - x) ** rnd.uniform(.6, 1.5)
        if rnd.random() < .12: x = x[:, ::-1]; c = [[1 - b, 1 - a] for a, b in c[::-1]]
    w4, h4 = (w + 3) // 4 * 4, (h + 3) // 4 * 4; X = np.ones((h4, w4), np.float32); X[:h, :w] = x
    return X, cel(r, h, h4), cel(c, w, w4), math.ceil(h / R), math.ceil(w / R)


def pary(prof, n, pasy, dl):
    """trafienia (jeden do jednego), liczba przewidzianych, liczba wzorcowych; tolerancja 1 pole"""
    p = ts.separatory(prof[:n]); b = [(a * dl, e * dl) for a, e in pasy]; uz = set(); t = 0
    for x in p:
        for k, (a, e) in enumerate(b):
            if k not in uz and a - R <= x <= e + R: uz.add(k); t += 1; break
    return t, len(p), len(b)


def miary(wyn):
    o = {}
    for zr in sorted({w[0] for w in wyn}) + ["razem"]:
        g = [w for w in wyn if zr in (w[0], "razem")]; a = np.array([w[1] for w in g]); f = lambda k: 2 * a[:, k].sum() / max(1, a[:, k + 1].sum() + a[:, k + 2].sum())
        rr, cc = (a[:, 0] == a[:, 1]) & (a[:, 0] == a[:, 2]), (a[:, 3] == a[:, 4]) & (a[:, 3] == a[:, 5])
        o[zr] = dict(n=len(g), F1_w=round(f(0), 4), F1_k=round(f(3), 4), wiersze=round(rr.mean(), 4), kolumny=round(cc.mean(), 4), siatka=round((rr & cc).mean(), 4))
    # źródła ważone jednakowo: duże PubTables nie może przykryć polskich publikacji
    z = [v for k, v in o.items() if k not in ("razem", "synt")] or [o["razem"]]
    o["prawdziwe"] = {k: round(float(np.mean([v[k] for v in z])), 4) for k in ("F1_w", "F1_k", "wiersze", "kolumny", "siatka")}
    return o


def pokaz(t, o):
    print(t)
    for k, v in o.items(): print(f"  {k:10s}" + " ".join(f"{a} {b}" for a, b in v.items()), flush=True)


def ocena_fun(f, js):
    w = []
    for j in js:
        X, _, _, nh, nw = obraz(j); r, c = f(X); H, W = nh * R, nw * R
        im = Image.open(j["f"]).size; s = min(1, MAXS / max(im))
        w.append((j["zr"], pary(r, nh, j["r"], max(16, int(im[1] * s))) + pary(c, nw, j["c"], max(16, int(im[0] * s)))))
    return miary(w)


def sesja(model):
    import onnxruntime as ort
    s = ort.InferenceSession(model, providers=["CPUExecutionProvider"]); n = s.get_inputs()[0].name
    def f(X):
        a, b = s.run(None, {n: X[None, None]}); g = lambda v: 1 / (1 + np.exp(-v)); return g(a[0]), g(b[0])
    return f


def siec():
    import torch, torch.nn as nn
    if os.environ.get("SIEC", "nowa") == "stara": return ts.siec()
    if os.environ.get("SIEC") == "kontekst":
        # obecna sieć + dopływ średniej i maksimum całego wiersza i kolumny po trzech warstwach; dopływ startuje od zera,
        # więc z wagami START sieć na początku działa dokładnie jak obecna
        baza = ts.siec(); K = baza.b[-1][0].out_channels

        class Dop(nn.Module):
            def __init__(s):
                super().__init__(); s.w = nn.Conv2d(2 * K, K, (5, 1), padding=(2, 0)); s.k = nn.Conv2d(2 * K, K, (1, 5), padding=(0, 2))
                s.o = nn.Conv2d(2 * K, K, 1); nn.init.zeros_(s.o.weight); nn.init.zeros_(s.o.bias)
            def forward(s, x):
                w = torch.relu(s.w(torch.cat([x.mean(3, keepdim=True), x.amax(3, keepdim=True)], 1))); k = torch.relu(s.k(torch.cat([x.mean(2, keepdim=True), x.amax(2, keepdim=True)], 1)))
                return x + s.o(torch.cat([w.expand(-1, -1, -1, x.shape[3]), k.expand(-1, -1, x.shape[2], -1)], 1))

        class Kont(nn.Module):
            def __init__(s):
                super().__init__(); s.b, s.rh, s.cv, s.gr, s.gc = baza.b, baza.rh, baza.cv, baza.gr, baza.gc
                s.dop = nn.ModuleDict({str(i): Dop() for i in (3, 4, 5, 6)})
            def forward(s, x):
                f = 1.0 - x
                for i, m in enumerate(s.b):
                    f = m(f)
                    if str(i) in s.dop: f = s.dop[str(i)](f)
                r = s.rh(f); c = s.cv(f)
                return s.gr(torch.cat([r.mean(3), r.amax(3)], 1)), s.gc(torch.cat([c.mean(2), c.amax(2)], 1))
        return Kont()
    K = int(os.environ.get("KANALY", "64")); N = int(os.environ.get("BLOKI", "8"))

    class Blok(nn.Module):
        """splot rozdzielny + średnia i maksimum całego wiersza i kolumny: pusty pas widać od brzegu do brzegu"""
        def __init__(s, d):
            super().__init__()
            s.dw = nn.Conv2d(K, K, 5, padding=2 * d, dilation=d, groups=K, bias=False); s.n1 = nn.BatchNorm2d(K)
            s.p1 = nn.Conv2d(K, 2 * K, 1); s.p2 = nn.Conv2d(2 * K, K, 1, bias=False); s.n2 = nn.BatchNorm2d(K)
            s.w = nn.Conv2d(2 * K, K, (3, 1), padding=(1, 0)); s.k = nn.Conv2d(2 * K, K, (1, 3), padding=(0, 1)); s.a = nn.ReLU(inplace=True)
        def forward(s, x):
            w = s.w(torch.cat([x.mean(3, keepdim=True), x.amax(3, keepdim=True)], 1)); k = s.k(torch.cat([x.mean(2, keepdim=True), x.amax(2, keepdim=True)], 1))
            return s.a(x + s.n2(s.p2(s.a(s.p1(s.n1(s.dw(x)) + w + k)))))

    class Glowa(nn.Module):
        def __init__(s):
            super().__init__(); L = [nn.Conv1d(2 * K, 96, 5, padding=2), nn.ReLU(inplace=True)]
            for d in (1, 2, 4, 8, 1): L += [nn.Conv1d(96, 96, 5, padding=2 * d, dilation=d), nn.ReLU(inplace=True)]
            s.n = nn.Sequential(*L, nn.Conv1d(96, 1, 1))
        def forward(s, f): return s.n(f).squeeze(1)

    class Net(nn.Module):
        def __init__(s):
            super().__init__()
            cb = lambda i, o, st: nn.Sequential(nn.Conv2d(i, o, 3, st, 1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True))
            s.pocz = nn.Sequential(cb(1, 16, 2), cb(16, K, 2)); s.bl = nn.Sequential(*[Blok(1 + i % 3) for i in range(N)]); s.gr = Glowa(); s.gc = Glowa()
        def forward(s, x):
            f = s.bl(s.pocz(1.0 - x))
            return s.gr(torch.cat([f.mean(3), f.amax(3)], 1)), s.gc(torch.cat([f.mean(2), f.amax(2)], 1))
    return Net()


def trening(src, out, minuty):
    import copy, torch, torch.nn.functional as F
    from concurrent.futures import ThreadPoolExecutor
    torch.manual_seed(5); torch.set_num_threads(os.cpu_count() or 4); os.makedirs(out, exist_ok=True); t0 = time.time(); T = float(minuty) * 60
    js = spis(src); chce = os.environ.get("ZRODLA"); rnd = random.Random(11)
    tr = {}
    for j in js:
        if j["cz"] == "tr" and (not chce or j["zr"] in chce.split(",")): tr.setdefault(j["zr"], []).append(j)
    def prob(cz, n):
        o = []
        for zr in WAGI:
            g = [j for j in js if j["cz"] == cz and j["zr"] == zr]; random.Random(3).shuffle(g); o += g[:n]
        return o
    va, te = prob("val", 120), prob("test", 600)
    print("trening", {k: len(v) for k, v in tr.items()}, "val", len(va), "test", len(te), "| MAXS", MAXS, flush=True)
    net = siec(); st = os.environ.get("START")
    if st and os.path.exists(st): print("start z", st, "| nowe warstwy:", len(net.load_state_dict(torch.load(st, map_location="cpu"), strict=False).missing_keys))
    print("parametrów", sum(p.numel() for p in net.parameters())); ts.eksport(net, f"{out}/proba.onnx"); os.remove(f"{out}/proba.onnx")
    net = net.to(memory_format=torch.channels_last); ema = copy.deepcopy(net).eval()
    lr = float(os.environ.get("LR", "2e-3")); opt = torch.optim.AdamW(net.parameters(), lr, weight_decay=2e-4)
    zr = list(tr); w = [WAGI[z] * min(1, len(tr[z]) / 400) for z in zr]; BS = int(os.environ.get("BS", "8"))
    def paczka(z):
        r = random.Random(z); g = [r.choice(tr[r.choices(zr, w)[0]]) for _ in range(BS * 4)]
        x = [obraz(j, r) for j in g]; x.sort(key=lambda q: q[0].shape[1] / q[0].shape[0]); o = []      # podobne kształty razem — mniej dopełniania
        for i in range(0, len(x), BS):
            b = x[i:i + BS]; H, W = max(q[0].shape[0] for q in b), max(q[0].shape[1] for q in b)
            X = np.ones((len(b), 1, H, W), np.float32); Y, MY, C, MC = (np.zeros((len(b), n // R), np.float32) for n in (H, H, W, W))
            for k, (a, y, c, nh, nw) in enumerate(b):
                X[k, 0, :a.shape[0], :a.shape[1]] = a; Y[k, :len(y)] = y; MY[k, :nh] = 1; C[k, :len(c)] = c; MC[k, :nw] = 1
            o.append([torch.from_numpy(q) for q in (X, Y, MY, C, MC)])
        r.shuffle(o); return o
    def strata(l, t, m):
        p = torch.sigmoid(l); b = (F.binary_cross_entropy_with_logits(l, t, reduction="none") * (1 + t) * m).sum(1) / m.sum(1).clamp(min=1)
        d = 1 - (2 * (p * t * m).sum(1) + 1) / ((p * m).sum(1) + (t * m).sum(1) + 1); return (b + .5 * d).mean()
    def f_ema(X):
        with torch.no_grad(): a, b = ema(torch.from_numpy(X)[None, None]); return torch.sigmoid(a)[0].numpy(), torch.sigmoid(b)[0].numpy()
    it = 0; best = -1; ts0 = time.time(); kr = T * .90; ost = time.time(); kol = []; z = 0; suma = 0.0; co = max(240, T / 14)
    with ThreadPoolExecutor(3) as ex:
        while time.time() - t0 < kr:
            while len(kol) < 3: z += 1; kol.append(ex.submit(paczka, z * 7919 + int(os.environ.get("ZIARNO", "0"))))
            for X, Y, MY, C, MC in kol.pop(0).result():
                u = (time.time() - t0) / kr
                for g in opt.param_groups: g["lr"] = lr * min(1, (it + 1) / 300) * (.02 + .98 * .5 * (1 + math.cos(math.pi * min(1, u))))
                a, b = net(X.contiguous(memory_format=torch.channels_last)); L = strata(a, Y, MY) + strata(b, C, MC)
                if not torch.isfinite(L): opt.zero_grad(); continue
                opt.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 2.0); opt.step(); it += 1; suma += L.item()
                e = min(.998, it / (it + 20))
                with torch.no_grad():
                    for p, q in zip(ema.state_dict().values(), net.state_dict().values()):
                        p.mul_(e).add_(q, alpha=1 - e) if p.dtype.is_floating_point else p.copy_(q)
                if it % 200 == 0: print(f"krok {it} strata {suma / 200:.4f} {(time.time() - ts0) / it:.2f} s/krok {time.time() - t0:.0f} s", flush=True); suma = 0
            if time.time() - ost > co or time.time() - t0 >= kr:
                o = ocena_fun(f_ema, va); v = o["prawdziwe"]; s = v["F1_w"] + v["F1_k"] + v["siatka"]; pokaz(f"— krok {it} val {s:.4f}", {"prawdziwe": v}); ost = time.time()
                if s > best: best = s; torch.save(ema.state_dict(), f"{out}/najlepszy.pt")
    ema.load_state_dict(torch.load(f"{out}/najlepszy.pt")); ts.eksport(ema.to(memory_format=torch.contiguous_format), f"{out}/model.onnx")
    o = ocena_fun(sesja(f"{out}/model.onnx"), te); pokaz(f"KONIEC krok {it} test", o)
    json.dump(dict(kroki=it, maxs=MAXS, test=o, dane={k: len(v) for k, v in tr.items()}), open(f"{out}/ocena.json", "w"), indent=1)


if __name__ == "__main__":
    if sys.argv[1] == "trening": trening(*sys.argv[2:5])
    else:
        if len(sys.argv) > 4: MAXS = int(sys.argv[4])
        js = spis(sys.argv[2]); te = []
        for z in WAGI:
            g = [j for j in js if j["cz"] == "test" and j["zr"] == z]; random.Random(3).shuffle(g); te += g[:600]
        t = time.time(); o = ocena_fun(sesja(sys.argv[3]), te); pokaz(f"test {sys.argv[3]} ({(time.time() - t) / max(1, len(te)) * 1000:.0f} ms/tabela)", o)
