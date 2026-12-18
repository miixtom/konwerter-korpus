"""Porównanie kolejności i treści tokenów, łącznie z liczbami i interpunkcją."""
from collections import Counter
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile

from ocena_struktury import epub_blocks


def tokens(folder, ext):
    path = folder / ("wynik." + ext)
    if ext == "epub":
        blocks, _ = epub_blocks(str(path))
        return " ".join(b["t"] for b in blocks).split()
    with zipfile.ZipFile(path) as z:
        doc = ET.fromstring(z.read("word/document.xml"))
    return " ".join(t.text or "" for t in doc.iterfind(".//{*}t")).split()


def compare(before, after):
    missing = Counter(before) - Counter(after)
    added = Counter(after) - Counter(before)
    # Czy po pominięciu ubytków kolejność całej reszty jest identyczna?
    stream = iter(before)
    in_order = all(any(t == a for t in stream) for a in after)
    return dict(identical=before == after, in_order=in_order, removed=missing.most_common(30),
                added=added.most_common(30), removed_n=sum(missing.values()), added_n=sum(added.values()))


if __name__ == "__main__":
    print(json.dumps({ext: compare(*(tokens(Path(p), ext) for p in sys.argv[1:3]))
                      for ext in ("epub", "docx")}, ensure_ascii=False))
