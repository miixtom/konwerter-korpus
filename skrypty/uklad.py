#!/usr/bin/env python3
"""Modele układu strony (KonwerterPDF #299). uklad.py sonda — pliki, licencje, wejścia i wyjścia modeli."""
import sys, os, glob, json
from huggingface_hub import HfApi, snapshot_download
MODELE = {"v4": "aloudreader/PP-DocLayoutV4-int8", "s": "stefanj0/PP-DocLayout-S-ONNX"}


def sonda():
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


if __name__ == "__main__":
    {"sonda": sonda}[sys.argv[1]]()
