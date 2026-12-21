"""Obie orientacje po OCR, bez książek. Porównanie i odwrócona kontrola ujemna."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from linki_spisu import policz
from ocena_struktury import sim
from probka_spisu import WARIANTY, REDAKCJA, TYTULY, DRUGI


def main(gen, tools, stdlib):
    titles = [f"{t} {DRUGI}" for t in TYTULY]
    for i in WARIANTY:
        for v in ("base", "candidate"):
            h = tools / ("spis-" + v)
            d = Path("run", v, i)
            d.mkdir(parents=True, exist_ok=True)
            subprocess.run(["java", "-cp", f"{h}/test.jar:{h}:{stdlib}", "SpisSkanKt",
                            gen / (i+".tsv"), gen / "tytuly.txt", d / "wynik"], check=True)
            wynik = policz(d, titles, sim, REDAKCJA)
            for ext in ("epub", "docx"):
                n = wynik["spis_skan"][ext]
                print(i, v, ext, n, "/", len(titles), "redakcja", wynik["redakcja_"+ext], flush=True)
                if n != (0 if v == "base" else len(titles)) or not wynik["redakcja_"+ext]:
                    raise ValueError("Niezgodne linki lub tokeny")
            wynik["pdf"] = sha256((gen / (i+".pdf")).read_bytes()).hexdigest()
            Path("wynik", f"{i}.{v}.json").write_text(json.dumps(wynik))
    Path("ids").write_text("\n".join(WARIANTY))
    cmd = [sys.executable, str(Path(__file__).with_name("linki_spisu.py"))]
    subprocess.run(cmd, check=True)
    for i in WARIANTY:
        a, b = [Path("wynik", f"{i}.{v}.json") for v in ("base", "candidate")]
        x, y = a.read_bytes(), b.read_bytes()
        a.write_bytes(y)
        b.write_bytes(x)
    r = subprocess.run(cmd, capture_output=True, text=True)
    print("Odwrócone porównanie", r.stdout, flush=True)
    if r.returncode != 1 or r.stdout.count("BŁĄD") != 4:
        raise ValueError("Blokada nie wykryła wszystkich spadków")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
