#!/usr/bin/env python3
"""CER na liniach testowych dla modelu: ocena_linii.py <katalog_test> <tessdata_dir> <język> [max_linii]
Wypisuje CER całościowy, odsetek linii bezbłędnych i 15 najczęstszych pomyłek znakowych."""
import sys, os, glob, subprocess, random, collections
from concurrent.futures import ThreadPoolExecutor
import difflib
try:
    from rapidfuzz.distance import Levenshtein
    dist = Levenshtein.distance
except ImportError:                                   # lokalnie: szybka odległość z biblioteki C korpusu
    sys.path.insert(0, "/home/claude/korpus/lib"); import fastlev; dist = fastlev.lev

D, TD, LG = sys.argv[1], sys.argv[2], sys.argv[3]; MX = int(sys.argv[4]) if len(sys.argv) > 4 else 100000
fs = sorted(glob.glob(f"{D}/*.jpg")); random.Random(3).shuffle(fs); fs = fs[:MX]


FOLD = os.environ.get("FOLD") == "1"      # wzorzec sprowadzony do znaków modelu (–→-, ’→', é→e…): część błędu, której model może się nauczyć
FM = {'–': '-', '’': "'", '‘': "'", '“': '"', '”': '"', '…': '...', '·': '.', '•': '', '−': '-', '′': "'", '″': '"', '«': '"', '»': '"'}
import unicodedata
def fold(t):
    t = "".join(FM.get(c, c) for c in t)
    return "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c) or c in "\u0328\u0301\u0307") \
        if False else unicodedata.normalize("NFC", "".join(x for x in unicodedata.normalize("NFD", t) if not (unicodedata.combining(x) and x not in "\u0328\u0301\u0307")))


def one(f):
    gt = open(f[:-4] + ".gt.txt", encoding="utf-8").read().strip()
    if FOLD: gt = fold(gt)
    r = subprocess.run(["tesseract", f, "-", "--psm", "7", "--tessdata-dir", TD, "-l", LG], capture_output=True, text=True,
                       env=dict(os.environ, OMP_THREAD_LIMIT="1"))
    return gt, r.stdout.strip()


E = 0; N = 0; ok = 0; conf = collections.Counter()
with ThreadPoolExecutor(2) as ex:
    for gt, o in ex.map(one, fs):
        d = dist(gt, o); E += d; N += len(gt); ok += d == 0
        for tag, a, b, c, e in difflib.SequenceMatcher(None, gt, o, autojunk=False).get_opcodes():
            if tag == "replace": conf[(gt[a:b], o[c:e])] += 1
            elif tag == "delete": conf[(gt[a:b], "∅")] += 1
            elif tag == "insert": conf[("∅", o[c:e])] += 1
print(f"{LG}@{TD}: linii {len(fs)}, CER {100 * E / max(1, N):.2f}%, bezbłędnych {100 * ok / max(1, len(fs)):.1f}%")
print("  pomyłki:", ", ".join(f"{a}→{b}×{n}" for (a, b), n in conf.most_common(15)))
