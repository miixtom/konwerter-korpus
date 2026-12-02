#!/usr/bin/env python3
"""1.41: augmentacja „sąsiednich wierszy”. W skanach ramka wiersza często zahacza o wiersz wyżej/niżej
(ogonki, nawiasy, krótki wiersz „go (1),” pod przeniesieniem). Model uczony na ciasnych wycinkach gubił wtedy
dywiz końca wiersza i pewność (Astra: „odłącza” 35% zamiast „odłącza-” 92%). Tu: kopie części linii z doklejonym
u góry/dołu pasem innej linii (15–45% jej wysokości, na części szerokości, z przesunięciem), tekst wzorca bez zmian.
Użycie: sasiad.py KATALOG UDZIAŁ [PREFIKS]  — linie z dywizem na końcu wzorca biorą udział ×2.
"""
import os, sys, random
from PIL import Image, ImageChops

D, P = sys.argv[1], float(sys.argv[2]); PRE = sys.argv[3] if len(sys.argv) > 3 else ""
rr = random.Random(41)
names = sorted(n[:-4] for n in os.listdir(D) if n.endswith(".jpg") and (not PRE or n.startswith(PRE)))
def gt(n):
    try: return open(f"{D}/{n}.gt.txt", encoding="utf-8").readline().strip()
    except Exception: return ""
made = 0
for n in names:
    t = gt(n)
    if not t: continue
    p = P * (2 if t[-1:] in "-‐" else 1)
    if rr.random() >= p: continue
    try: im = Image.open(f"{D}/{n}.jpg").convert("L")
    except Exception: continue
    w, h = im.size
    edge = sorted(list(im.crop((0, 0, w, 2)).getdata()) + list(im.crop((0, h - 2, w, h)).getdata()))
    bg = edge[len(edge) * 3 // 4] if edge else 255          # tło skanu (jasny kwartyl brzegów), nie biel
    parts = []
    for side in rr.choice([("t",), ("b",), ("b",), ("t", "b")]):
        o = rr.choice(names)
        try: oi = Image.open(f"{D}/{o}.jpg").convert("L")
        except Exception: continue
        oi = oi.resize((max(1, oi.width * h // max(1, oi.height)), h))
        f = rr.uniform(0.15, 0.45); sh = max(2, int(h * f))
        sl = oi.crop((0, oi.height - sh, oi.width, oi.height)) if side == "t" else oi.crop((0, 0, oi.width, sh))
        x0 = int(w * rr.uniform(0, 0.6)) if rr.random() < 0.6 else 0          # fragment tylko nad/pod częścią wiersza
        x1 = w if rr.random() < 0.7 else int(x0 + (w - x0) * rr.uniform(0.3, 1))
        parts.append((side, sl, x0, x1))
    if not parts: continue
    top = max([p[1].height for p in parts if p[0] == "t"], default=0); bot = max([p[1].height for p in parts if p[0] == "b"], default=0)
    gap = lambda: rr.randint(0, max(1, h // 12))
    gt_, gb = gap(), gap()
    H = h + (top + gt_ if top else 0) + (bot + gb if bot else 0)
    out = Image.new("L", (w, H), bg)
    y = top + gt_ if top else 0
    out.paste(im, (0, y))
    for side, sl, x0, x1 in parts:
        dx = rr.randint(-w // 4, w // 4)
        l_ = min(max(0, x0 + dx), sl.width - 1); r_ = max(l_ + 1, min(sl.width, x1 + dx))
        if x1 - x0 < 2: continue
        seg = sl.crop((l_, 0, r_, sl.height))
        yy = 0 if side == "t" else y + h + gb
        box = Image.new("L", (x1 - x0, sl.height), 255); box.paste(seg, (0, 0))
        reg = out.crop((x0, yy, x1, yy + sl.height))
        out.paste(ImageChops.darker(reg, box), (x0, yy))
    if out.height > 64: out = out.resize((max(1, out.width * 64 // out.height), 64), Image.LANCZOS)
    a = ("a_" + n[len(PRE):]) if PRE else ("a" + n)   # test: grupa „a_…”
    out.save(f"{D}/{a}.jpg", quality=88)
    open(f"{D}/{a}.gt.txt", "w", encoding="utf-8").write(t + "\n")
    made += 1
print(f"sąsiad: {D} +{made} linii", flush=True)
