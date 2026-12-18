"""Po gh run download RUN -D wynik podaj katalog wynik. Sprawdza próbę i porównuje miary v2."""
import json
from pathlib import Path
from statistics import mean
import sys


def raport(root):
    ids = list(root.rglob("B*.id"))
    expected = Path(__file__).resolve().parents[2] / "dane/ocena_bn.txt"
    if len(ids) != 80 or {p.read_text().strip() for p in ids} != set(expected.read_text().splitlines()):
        raise ValueError(f"Niezgodny zestaw BN ({len(ids)} plików)")
    wyniki = {}
    for p in sorted(ids):
        pair = []
        for v in ("before", "after"):
            data = json.loads(p.with_suffix(f".{v}.json").read_text())
            for line in p.with_suffix(f".{v}.tsv").read_text().splitlines():
                key, val = line.split("\t")
                data["stat_" + key] = int(val)
            if data["stat_bledy"] or not data["stron"]:
                raise ValueError(f"{p.stem} {v}: błąd konwersji")
            pair.append(data)
        wyniki[p.stem] = pair
    if len(wyniki) != 80:
        raise ValueError("Powtórzone identyfikatory")
    print("| Miara | Przed | Po | Liczba par | Zmiany |")
    print("|---|---:|---:|---:|---|")
    for key in ("nag_F1", "poziom", "poziom_wzgl", "nav_link", "druk_link", "paginy", "paginy2",
                "listy_F1", "podpisy_F1", "kolejnosc", "bow_F1", "stat_toc_link", "stat_tab", "slowa_wyj"):
        pairs = [(a[key], b[key]) for a, b in wyniki.values()
                 if a.get(key) is not None and b.get(key) is not None]
        if not pairs:
            raise ValueError(f"Brak par dla {key}")
        diff = [f"{i} {a.get(key)}→{b.get(key)}" for i, (a, b) in wyniki.items() if a.get(key) != b.get(key)]
        agg = sum if key.startswith("stat_") or key == "slowa_wyj" else mean
        x, y = map(agg, zip(*pairs))
        print(f"| {key} | {x:.6f} | {y:.6f} | {len(pairs)} | {', '.join(diff) or '—'} |")


if __name__ == "__main__":
    raport(Path(sys.argv[1]))
