"""Skan całych stron tabel publicznego dev. Na wejściu numery PDF od 1."""
import hashlib
from pathlib import Path
import subprocess
import tempfile

import img2pdf
import numpy as np
from PIL import Image


def skany(pdf, dokument, strony, dst, blady):
    with tempfile.TemporaryDirectory() as d:
        files = []
        for p in strony:
            base = str(Path(d)/str(p))
            subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-singlefile",
                            "-gray", "-r", "300", pdf, base], check=True)
            seed = hashlib.sha256(f"{dokument}:{p}".encode()).digest()[:8]
            rng = np.random.default_rng(int.from_bytes(seed, "big"))
            with Image.open(base+".pgm") as src:
                rotated = src.rotate(rng.uniform(-1, 1), Image.Resampling.BICUBIC, fillcolor=255)
            pix = np.asarray(rotated, dtype=np.float32)
            if blady:
                pix = 155 + pix*(100/255)
            pix += rng.standard_normal(pix.shape, dtype=np.float32)*3
            files.append(base+".png")
            Image.fromarray(pix.clip(0, 255).astype("uint8")).save(files[-1], dpi=(300, 300))
        with open(dst, "wb") as f:
            img2pdf.convert(*files, outputstream=f)


if __name__ == "__main__":
    import argparse
    import csv

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id")
    parser.add_argument("oryginal", type=Path)
    parser.add_argument("wynik", type=Path)
    parser.add_argument("--wariant", choices=("scan", "pale"), required=True)
    args = parser.parse_args()
    with Path(__file__).with_name("tabele-dev.tsv").open(encoding="utf-8") as f:
        selection = [(int(r["strona_skanu"]), int(r["strona_pdf"]))
                     for r in csv.DictReader(f, delimiter="\t")
                     if r["id"] == args.id and r["wariant"] == args.wariant]
    if not selection or [i for i, p in selection] != list(range(1, len(selection)+1)):
        parser.error("Brak stron lub błędna kolejność w TSV")
    skany(args.oryginal, args.id, [p for i, p in selection], args.wynik, args.wariant == "pale")
