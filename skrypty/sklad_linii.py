#!/usr/bin/env python3
"""Skład linii treningowych pod kątem liczb: sklad_linii.py <katalog x> — same liczby, bez treści."""
import collections, glob, os, re, sys
G = collections.defaultdict(collections.Counter)
for f in glob.glob(sys.argv[1] + "/**/trening/*.gt.txt", recursive=True):
    b = os.path.basename(f); g = "sztuczne" if b.startswith("SZ-") else ("stare-" if b.startswith("WS-") else "nowe-") + b[:-7].rsplit("_", 2)[0].rstrip("abc")[-2:]
    t = open(f, encoding="utf-8").read().strip(); c = G[g]; w = t.split(); c["linii"] += 1; c["znaków"] += len(t); c["cyfr"] += sum(x.isdigit() for x in t); c["z cyfrą"] += bool(re.search(r"\d", t))
    c["cyfra na początku"] += t[:1].isdigit(); c["samotne 1"] += "1" in w; c["cyfra na końcu"] += bool(re.search(r"\d\W*$", t)); c["z &"] += "&" in t; c["do 15 znaków"] += len(t) <= 15; c["puste"] += not t
    c["rok rozcięty"] += bool(re.search(r"(?<!\d)(?:20[012] \d|20 [012]\d|2 0[012]\d|1[89]\d \d|1[89] \d\d|1 [89]\d\d)(?!\d)", t)); c["rok cały"] += bool(re.search(r"(?<!\d)(?:20[012]\d|1[89]\d\d)(?!\d)", t)); c["odnośnik po wyrazie"] += bool(re.search(r"[^\W\d_]{3,}[.,”\")]?\d{1,3}(?!\w)", t))
for g, c in sorted(G.items()): n = c["linii"]; print(f"{g}: linii {n}, cyfr na 1000 znaków {1000 * c['cyfr'] / c['znaków']:.1f}; % linii: " + ", ".join(f"{k} {100 * c[k] / n:.3f}" for k in ("z cyfrą", "cyfra na początku", "cyfra na końcu", "samotne 1", "z &", "do 15 znaków", "puste", "rok rozcięty", "rok cały", "odnośnik po wyrazie")))
