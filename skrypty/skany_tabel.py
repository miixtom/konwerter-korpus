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
