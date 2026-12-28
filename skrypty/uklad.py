#!/usr/bin/env python3
"""Modele układu strony (KonwerterPDF #299). uklad.py sonda — pliki, licencje, wejścia i wyjścia modeli."""
import sys, os, glob, json

MODELE = {"v4": "aloudreader/PP-DocLayoutV4-int8", "s": "stefanj0/PP-DocLayout-S-ONNX"}


def sonda():
    from huggingface_hub import HfApi, snapshot_download
    import onnxruntime as ort
    for k, r in MODELE.items():
        i = HfApi().model_info(r); print("##", k, r, "licencja:", getattr(i.card_data, "license", None), "aut:", i.author, flush=True)
        d = snapshot_download(r)
        for f in sorted(glob.glob(d + "/**/*", recursive=True)):
            if os.path.isfile(f): print("  ", os.path.relpath(f, d), os.path.getsize(f))
        for f in glob.glob(d + "/**/*.onnx", recursive=True):
            s = ort.InferenceSession(f, providers=["CPUExecutionProvider"])
            print("  ONNX", os.path.basename(f), "we", [(x.name, x.shape, x.type) for x in s.get_inputs()], "wy", [(x.name, x.shape, x.type) for x in s.get_outputs()], "meta", dict(list(s.get_modelmeta().custom_metadata_map.items())[:6]))
        for f in glob.glob(d + "/*.json") + glob.glob(d + "/*.yml") + glob.glob(d + "/*.yaml") + glob.glob(d + "/README.md"):
            print("-----", os.path.basename(f)); print(open(f, encoding="utf8", errors="replace").read()[:3500])
    a = HfApi().list_repo_files("docling-project/DocLayNet-v1.2", repo_type="dataset"); print([x for x in a if "val" in x or "test" in x][:12])


CDLA = "https://github.com/RapidAI/RapidLayout/releases/download/v0.0.0/layout_cdla.onnx"   # ten sam model co w APK, przed zmianą zapisu h-swish
GR = ("tekst", "tytuł", "rysunek", "tabela", "podpis", "brzeg")
DLN = {1: "podpis", 2: "tekst", 3: "tekst", 4: "tekst", 5: "brzeg", 6: "brzeg", 7: "rysunek", 8: "tytuł", 9: "tabela", 10: "tekst", 11: "tytuł"}
NA = {"text": "tekst", "title": "tytuł", "figure": "rysunek", "figure_caption": "podpis", "table": "tabela", "table_caption": "podpis", "header": "brzeg", "footer": "brzeg",
      "reference": "tekst", "equation": "tekst", "abstract": "tekst", "algorithm": "tekst", "aside_text": "tekst", "chart": "rysunek", "content": "tekst", "display_formula": "tekst",
      "doc_title": "tytuł", "figure_title": "podpis", "chart_title": "podpis", "table_title": "podpis", "footer_image": "brzeg", "header_image": "brzeg", "footnote": "tekst",
      "formula_number": "tekst", "image": "rysunek", "inline_formula": None, "number": "brzeg", "paragraph_title": "tytuł", "reference_content": "tekst", "seal": "rysunek",
      "vertical_text": "tekst", "vision_footnote": "podpis", "formula": "tekst"}
KL_S = "paragraph_title image text number abstract content figure_title formula table table_title reference doc_title footnote header algorithm footer seal chart_title chart formula_number header_image footer_image aside_text".split()
KL_V4 = "abstract algorithm aside_text chart content display_formula doc_title figure_title footer footer_image footnote formula_number header header_image image inline_formula number paragraph_title reference reference_content seal table text vertical_text vision_footnote".split()


def ramki_v4(rows, h, w):
    """v4_layout.py (omnidocai/PP-DocLayoutV4), model_boxes. Kolejności czytania nie oceniamy."""
    import numpy as np
    if rows.ndim != 2 or rows.shape[1] != 10:
        raise ValueError(f"V4: oczekiwano klasy, wyniku i czterech punktów, jest {rows.shape}")
    boxes = []
    for row in sorted(rows[rows[:, 1] > .5], key=lambda r: -r[1]):
        cls = int(row[0])
        quad = row[2:].reshape(4, 2) + np.array([w, h], np.float32) / 1600
        x, y = quad.min(0)
        u, v = quad.max(0)
        area = (u - x) * (v - y)
        if area <= 0:
            continue
        for a, b, c, d, k, _ in boxes:
            inter = max(0, min(c, u) - max(x, a)) * max(0, min(d, v) - max(y, b))
            if inter > (.6 if cls == k else .98) * (area + (c - a) * (d - b) - inter):
                break
        else:
            boxes.append((x, y, u, v, cls, float(row[1])))
    limit = (.82 if w > h else .93) * w * h
    small = [b for b in boxes if b[4] != 14 or (b[2]-b[0]) * (b[3]-b[1]) <= limit]
    return [(max(0, round(x)), max(0, round(y)), min(w, round(u)), min(h, round(v)), NA[KL_V4[k]], score)
            for x, y, u, v, k, score in small or boxes if NA[KL_V4[k]]]


def test_v4():
    import numpy as np
    # Strona 1600 × 3200: przesunięcie (1, 2), pochylony tekst oraz rysunek.
    rows = np.array([[22, .9, 20, 10, 300, 12, 295, 64, 18, 60],
                     [14, .8, 10, 100, 240, 100, 240, 500, 10, 500],
                     [14, .7, 0, 0, 1600, 0, 1600, 3200, 0, 3200]], np.float32)
    assert [b[:5] for b in ramki_v4(rows, 3200, 1600)] == [
        (19, 12, 301, 66, "tekst"), (11, 102, 241, 502, "rysunek")]


def wariant(im, war):
    import cv2
    blur = cv2.GaussianBlur(im, (0, 0), float(war.rstrip("+")))
    if war.endswith("+"):
        return cv2.addWeighted(blur, 3, cv2.GaussianBlur(blur, (0, 0), 1.), -2, 0)
    return blur


def rozkladowka(left, right):
    import numpy as np
    a, ga = left
    b, gb = right
    w = a.shape[1]
    return np.hstack((a, b)), ga + [(x+w, y, u+w, v, k) for x, y, u, v, k in gb]


def modele(ktore):
    """Nazwa → funkcja obraz RGB → [(x0, y0, x1, y1, grupa, pewność)]. Jeden wątek, jak w aplikacji."""
    import numpy as np, cv2, onnxruntime as ort, urllib.request
    from huggingface_hub import snapshot_download
    def sesja(f):
        print("MODEL", os.path.basename(f), os.path.getsize(f), "B Apache-2.0")
        o = ort.SessionOptions(); o.intra_op_num_threads = 1; o.inter_op_num_threads = 1; o.log_severity_level = 3
        return ort.InferenceSession(f, o, providers=["CPUExecutionProvider"])
    M = np.array([.485, .456, .406], np.float32); S = np.array([.229, .224, .225], np.float32)
    def nms(b, prog=.5):
        """W obrębie grupy: duplikat to ramka, której większość pokrywa pewniejsza."""
        out = []
        for x in sorted(b, key=lambda x: -x[5]):
            a = (x[2] - x[0]) * (x[3] - x[1])
            if a > 0 and not any(x[4] == y[4] and max(0, min(x[2], y[2]) - max(x[0], y[0])) * max(0, min(x[3], y[3]) - max(x[1], y[1])) > prog * a for y in out): out.append(x)
        return out
    R = {}
    if "cdla" in ktore:
        urllib.request.urlretrieve(CDLA, "/tmp/cdla.onnx"); s = sesja("/tmp/cdla.onnx"); we = s.get_inputs()[0].name
        kl = (s.get_modelmeta().custom_metadata_map.get("character") or "text\ntitle\nfigure\nfigure_caption\ntable\ntable_caption\nheader\nfooter\nreference\nequation").split("\n")
        def cdla(im):
            h, w = im.shape[:2]; x = ((cv2.resize(im, (608, 800)) / 255. - M) / S).astype(np.float32).transpose(2, 0, 1)[None]
            wy = [y[0] for y in s.run(None, {we: x})]; sc = sorted((y for y in wy if y.shape[-1] == len(kl)), key=lambda y: -len(y)); ds = sorted((y for y in wy if y.shape[-1] != len(kl)), key=lambda y: -len(y)); b = []
            for st, p, d in zip((8, 16, 32, 64), sc, ds):
                fw = -(-608 // st); i = np.where(p.max(1) > .5)[0]
                if not len(i): continue
                cx = (i % fw + .5) * st; cy = (i // fw + .5) * st; q = d[i].reshape(len(i), 4, -1); e = np.exp(q - q.max(2, keepdims=True)); dd = (e * np.arange(q.shape[2])).sum(2) / e.sum(2) * st
                for k in range(len(i)):
                    for c in np.where(p[i[k]] > .5)[0]: b.append(((cx[k] - dd[k, 0]) * w / 608, (cy[k] - dd[k, 1]) * h / 800, (cx[k] + dd[k, 2]) * w / 608, (cy[k] + dd[k, 3]) * h / 800, NA[kl[c]], float(p[i[k], c])))
            return nms(b)
        R["cdla"] = cdla
    if "s" in ktore:
        d = snapshot_download(MODELE["s"]); s2 = sesja(d + "/pp_doclayout_s.onnx")
        def small(im):
            h, w = im.shape[:2]; x = ((cv2.resize(im, (480, 480)) / 255. - M) / S).astype(np.float32).transpose(2, 0, 1)[None]
            y, n = s2.run(None, {"image": x, "scale_factor": np.array([[480 / h, 480 / w]], np.float32)})
            return nms([(*map(float, r[2:6]), NA[KL_S[int(r[0])]], float(r[1])) for r in y[:int(np.ravel(n)[0])] if r[1] > .5 and NA[KL_S[int(r[0])]]])
        R["s"] = small
    if "v4" in ktore:
        d = snapshot_download(MODELE["v4"]); s4 = sesja(d + "/PP-DocLayoutV4-int8.onnx")
        def v4(im):
            h, w = im.shape[:2]; x = (cv2.resize(im, (800, 800), interpolation=cv2.INTER_CUBIC) / 255.).astype(np.float32).transpose(2, 0, 1)[None]
            y = s4.run(None, {"image": x, "im_shape": np.array([[800, 800]], np.float32), "scale_factor": np.array([[800 / h, 800 / w]], np.float32)})[0]
            return ramki_v4(y, h, w)
        R["v4"] = v4
    return R


def skan(im, r):
    """Strona jak ze skanera: szarość, lekkie rozmycie, przekos do 0,4°, cień przy brzegu, szum, JPEG."""
    import numpy as np, cv2
    h, w = im.shape[:2]; g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), (0, 0), r.uniform(.6, 1.1))
    g = cv2.warpAffine(g, cv2.getRotationMatrix2D((w / 2, h / 2), r.uniform(-.4, .4), 1), (w, h), borderValue=255).astype(np.float32)
    c = np.linspace(0, 1, w) if r.random() < .5 else np.linspace(1, 0, w); g = g * (1 - .45 * np.clip((c - .88) / .12, 0, 1) ** 2) * r.uniform(.88, 1) + r.normal(0, 7, g.shape)
    ok, b = cv2.imencode(".jpg", np.clip(g, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 70]); return cv2.cvtColor(cv2.imdecode(b, 0), cv2.COLOR_GRAY2RGB)


def porownaj(stron="400", ktore="cdla,s,v4", war="czysta"):
    """DocLayNet v1.2, część „val” (ręczne ramki). Miary: F1 pola na grupę (nie zależy od tego, czy model łączy akapity), F1 ramek rysunków i tabel przy
    IoU ≥ 0,5 oraz sklejone łamy: ramka tekstu modelu, która w co najmniej połowie obejmuje dwie ramki tekstu stojące obok siebie."""
    import numpy as np, cv2, io, time, pyarrow.parquet as pq
    from collections import defaultdict
    from huggingface_hub import hf_hub_download, HfApi
    from PIL import Image
    cv2.setNumThreads(1); F = modele(ktore.split(",")); n = int(stron); r = np.random.default_rng(293)
    pl = sorted(x for x in HfApi().list_repo_files("docling-project/DocLayNet-v1.2", repo_type="dataset") if x.endswith(".parquet") and "/train" not in x)
    pl = [x for x in pl if "/val" in x]; print("pliki:", pl); assert pl
    St = defaultdict(lambda: np.zeros(3)); Ra = defaultdict(lambda: np.zeros(3)); Sk = defaultdict(int); Cz = defaultdict(list); ile = defaultdict(int); par = 0; na = -(-n // len(pl))
    pending = None
    for f in pl:
        t = pq.ParquetFile(hf_hub_download("docling-project/DocLayNet-v1.2", f, repo_type="dataset")); wz = 0
        rg = list(range(t.num_row_groups)); r.shuffle(rg)
        for g in rg:
            if wz >= na: break
            for row in t.read_row_group(g, columns=["image", "bboxes", "category_id", "metadata"]).to_pylist():
                if wz >= na or r.random() < .5: continue
                wz += 1; im = np.array(Image.open(io.BytesIO(row["image"]["bytes"])).convert("RGB")); h, w = im.shape[:2]; kat = row["metadata"]["doc_category"]; ile[kat] += 1
                gt = [(x * w / 1025, y * h / 1025, (x + a) * w / 1025, (y + b) * h / 1025, DLN[c]) for (x, y, a, b), c in zip(row["bboxes"], row["category_id"])]
                # Zachowaj też zużycie RNG z 52095073744, inaczej zmieni się próba.
                scan = skan(im, r)
                if war == "cała":
                    if pending is None:
                        pending = im, gt
                        continue
                    im, gt = rozkladowka(pending, (im, gt))
                    pending = None
                    h, w = im.shape[:2]
                # Cięcie dokładnie na styku odtwarza oryginalne strony (wariant czysta).
                obr = im if war in ("czysta", "cała") else scan if war == "skan" else wariant(im, war)
                te = [b for b in gt if b[4] == "tekst"]
                obok = [(a, b) for i, a in enumerate(te) for b in te[i + 1:] if (a[2] <= b[0] or b[2] <= a[0]) and min(a[3], b[3]) - max(a[1], b[1]) > .5 * min(a[3] - a[1], b[3] - b[1])]; par += len(obok)
                for m, fn in F.items():
                    t0 = time.perf_counter(); P = fn(obr); Cz[m].append(time.perf_counter() - t0)
                    for gr in GR:
                        A = np.zeros((h // 4 + 1, w // 4 + 1), bool); B = A.copy()
                        for x in gt:
                            if x[4] == gr: A[int(x[1] / 4):int(x[3] / 4) + 1, int(x[0] / 4):int(x[2] / 4) + 1] = 1
                        for x in P:
                            if x[4] == gr: B[max(0, int(x[1] / 4)):max(0, int(x[3] / 4)) + 1, max(0, int(x[0] / 4)):max(0, int(x[2] / 4)) + 1] = 1
                        v = np.array([(A & B).sum(), B.sum(), A.sum()], float); St[war, m, gr] += v; St[war, m, gr, kat] += v
                    for gr in ("rysunek", "tabela"):
                        a = [x for x in gt if x[4] == gr]; b = [x for x in P if x[4] == gr]; uz = set(); tr = 0
                        for x in sorted(b, key=lambda x: -x[5]):
                            k = [(max(0, min(x[2], y[2]) - max(x[0], y[0])) * max(0, min(x[3], y[3]) - max(x[1], y[1])), j) for j, y in enumerate(a) if j not in uz]
                            if not k: continue
                            c, j = max(k); y = a[j]
                            if c / ((x[2] - x[0]) * (x[3] - x[1]) + (y[2] - y[0]) * (y[3] - y[1]) - c + 1e-6) >= .5: tr += 1; uz.add(j)
                        Ra[war, m, gr] += (tr, len(b), len(a))
                    cz = lambda p, b: max(0, min(p[2], b[2]) - max(p[0], b[0])) * max(0, min(p[3], b[3]) - max(p[1], b[1])) / max(1, (b[2] - b[0]) * (b[3] - b[1]))
                    Sk[war, m] += sum(any(cz(p, a) >= .5 and cz(p, b) >= .5 for p in P if p[4] == "tekst") for a, b in obok)
    assert pending is None, "nieparzysta liczba stron"
    f1 = lambda v: 2 * v[0] / max(1, v[1] + v[2])
    print("WYNIK strony:", sum(ile.values()), dict(ile), "par łamów obok siebie:", par)
    for m in F:
        print("WYNIK", war, m, "pole F1:", {g: round(float(f1(St[war, m, g])), 3) for g in GR}, "ramki F1 (P, R):", {g: tuple(round(float(x), 3) for x in (f1(v), v[0] / max(1, v[1]), v[0] / max(1, v[2]))) for g in ("rysunek", "tabela") for v in [Ra[war, m, g]]},
              "sklejone łamy na 100 par:", round(100 * Sk[war, m] / max(1, par), 1))
    for m in F: print("WYNIK czas s/str. 1 wątek", m, "mediana", round(float(np.median(Cz[m]) / (2 if war == "cała" else 1)), 3))


if __name__ == "__main__":
    {"test": test_v4, "sonda": sonda, "porownaj": porownaj}[sys.argv[1]](*sys.argv[2:])
